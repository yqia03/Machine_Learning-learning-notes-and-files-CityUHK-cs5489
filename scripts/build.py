"""Build the twelve-lecture reading site from the editable content directory."""
import json
import re
from collections import defaultdict
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit
from lxml import etree, html
from resource_layout import LINKED_PREVIEWS, pages_file_path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
CONTENT = ROOT / 'content'
OWNER = 'yqia03'
SLUG = 'Machine_Learning-learning-notes-and-files-CityUHK-cs5489'
BASE = f'/{SLUG}/'
REPO = f'https://github.com/{OWNER}/{SLUG}'
ORIGIN = f'https://{OWNER}.github.io'
TITLE = 'CS5489 机器学习手册'
WEEKS = [f'{i:02d}' for i in range(1, 13)]
metrics = {}
metadata = {}
search_records = []
aliases = {}
resources = defaultdict(list)
intro = {
    'tutorials': 'Tutorials · 课堂练习', 'assignments': 'Assignment · 个人作业',
    'project': 'Project · 小组项目', 'exams': '考试与复习',
}

def read_json(path):
    return json.loads(path.read_text())

def write(route, page):
    target = DOCS / route
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(page)

def text(s):
    return ' '.join(''.join(s.itertext()).split())

def inner(s):
    return (escape(s.text) if s.text else '') + ''.join(etree.tostring(i, encoding='unicode',method='html') for i in s)

def fragment(payload):
    return html.fragment_fromstring(payload,create_parent='div')

def active(route, current):
    return ' aria-current="page"' if route == current else ''

def week_list(current):
    return '<ol class="site-week-list">'+''.join(f'<li><a href="{BASE}weeks/{w}/"{active(w,current)}><span class="site-week-number">{w}</span><span>{escape(metadata[w]["title"])}</span></a></li>' for w in WEEKS)+'</ol>'

def nav_dialog(week, toc):
    chapter_tab = '<button type="button" data-nav-tab="chapter" aria-controls="site-nav-chapter" aria-pressed="true">本讲目录</button>' if week else ''
    chapter_nav = f'<nav id="site-nav-chapter" aria-label="本讲目录">{toc}</nav>' if week else ''
    return f'''<dialog id="site-navigation" aria-labelledby="site-navigation-title"><div class="site-navigation-head"><h2 id="site-navigation-title">阅读目录</h2><button id="site-nav-close" aria-label="关闭目录">关闭 <kbd>Esc</kbd></button></div><div class="site-navigation-tabs"><button type="button" data-nav-tab="course" aria-pressed="{'false' if week else 'true'}" aria-controls="site-nav-course">课程目录</button>{chapter_tab}</div>
<nav id="site-nav-course" aria-label="十二讲课程"{' hidden' if week else ''}>{week_list(week)}<p><a href="{BASE}assignments/">作业与项目</a> · <a href="{BASE}materials/">课堂资料</a></p></nav>{chapter_nav}</dialog>'''

def shell(title, route, body, week='', toc='', desc=''):
    absolute = ORIGIN + BASE + route
    extra = f'<link rel="stylesheet" href="{BASE}assets/notes/{week}/notes.css">' if week and (DOCS/f'assets/notes/{week}/notes.css').exists() else ''
    main_class = 'site-main' if week else 'site-page'
    lead = escape(desc or 'CityUHK CS5489 Machine Learning 十二讲的中文学习笔记、课程作业、项目说明与配套资料。',quote=True)
    actions = f'<a class="nav-extra" href="{BASE}assignments/"{active(route,"assignments/")}>作业与项目</a><a class="nav-extra" href="{BASE}materials/"{active(route,"materials/")}>课堂资料</a>'
    tools = (f'<div class="site-reading-tools"><a href="{BASE}">课程首页</a><span>第 {week} / 12 讲</span><button id="site-print" type="button">打印本讲</button></div>'
             f'<div class="site-progress-row"><span id="site-progress-label">阅读位置 0%</span><progress id="site-progress" max="100" value="0" aria-label="阅读位置"></progress><button type="button" id="site-resume" hidden>继续上次阅读</button></div>'
             f'<noscript><details class="site-fallback-nav"><summary>阅读目录</summary>{week_list(week)}{toc}</details></noscript>') if week else ''
    return f'''<!doctype html><html lang="zh-CN" data-base="{BASE}" data-week="{week}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><title>{escape(title)} · {TITLE}</title><meta name="description" content="{lead}"><link rel="canonical" href="{absolute}"><link rel="icon" href="{BASE}assets/favicon.svg"><script src="{BASE}assets/theme.js"></script><link rel="stylesheet" href="{BASE}assets/textbook.css"><link rel="stylesheet" href="{BASE}assets/site.css">{extra}<link rel="stylesheet" href="{BASE}assets/course.css"><script type="module" src="{BASE}assets/app.js"></script></head><body>
<a class="site-skip" href="#site-main">跳至正文</a><header class="site-header"><a class="site-brand" href="{BASE}" aria-label="{TITLE}首页"><span class="site-brand-mark" aria-hidden="true">CS</span><span><strong>5489</strong><span class="site-brand-label">机器学习手册</span></span></a><nav class="site-header-actions" aria-label="主导航"><button id="site-nav-open" aria-haspopup="dialog" aria-controls="site-navigation">目录</button>{actions}<button id="site-search-open" aria-haspopup="dialog"><span aria-hidden="true">⌕</span> 搜索 <span class="site-key" aria-hidden="true">/</span></button><button id="site-theme" aria-label="切换主题">主题</button></nav></header>
{('<div class="site-reading-layout">' if week else '')}<main id="site-main" tabindex="-1" class="{main_class}">{tools}{body}</main>{('</div>' if week else '')}{nav_dialog(week,toc)}
<footer class="site-footer"><p><strong>{TITLE}</strong><br>City University of Hong Kong · Machine Learning</p><nav aria-label="页脚"><a href="{BASE}assignments/">作业与项目</a><a href="{BASE}materials/">资料索引</a><a href="{REPO}">GitHub 仓库</a></nav></footer>
<dialog id="site-search" aria-labelledby="site-search-title"><div class="site-search-top"><h2 id="site-search-title">搜索学习手册</h2><button id="site-search-close" aria-label="关闭搜索">关闭 <kbd>Esc</kbd></button></div><form id="site-search-form" role="search"><label for="site-search-input">术语、讲次或作业</label><input id="site-search-input" type="search" placeholder="例如 PCA、梯度下降、Lecture 8、Assignment 2" autocomplete="off"><button type="submit">搜索</button></form><p id="site-search-status" role="status" aria-live="polite">输入关键词开始搜索</p><ol id="site-search-results"></ol></dialog></body></html>'''

def material_group(record):
    group=record['group']
    return f'lecture-{int(group[8:])}' if group.startswith('lecture-') else group

def material_id(record):
    path = record.get('path')
    key = ('materials/' + pages_file_path(path)) if path else record['group']+'/'+record['title']
    return 'file-'+sha256(key.encode()).hexdigest()[:12]

def material_url(item):
    path=item.get('path')
    if not path:
        return item.get('url','')
    suffix=Path(path).suffix.lower()
    if suffix in LINKED_PREVIEWS:
        return BASE+'files/'+quote(pages_file_path(path))
    return REPO+'/blob/main/'+quote(path)

def configure_resources():
    for record in read_json(ROOT/'materials/catalog.json'):
        resources[material_group(record)].append(record)
        for key in record.get('keys',[]):
            aliases[key]=record

def normalise_article(node, w):
    ids=set(node.xpath('.//@id')); sequence=0
    for h in node.xpath('.//h2|.//h3|.//h4|.//details'):
        if not h.get('id') and h.tag=='h2' and h.getparent().get('id'):
            parent=h.getparent()
            h.set('id',parent.attrib.pop('id'))
        if not h.get('id'):
            sequence+=1; ident=f'w{w}-part-{sequence}'
            while ident in ids:
                sequence+=1; ident=f'w{w}-part-{sequence}'
            h.set('id',ident); ids.add(ident)
    for a in node.xpath('.//a[@data-original]'):
        key=sha256(a.attrib.pop('data-original').encode()).hexdigest()
        ref=a.attrib.pop('data-locator',None)
        record=aliases.get(key)
        if record and record.get('path'):
            url=material_url(record)
            if ref and record['path'].lower().endswith(('.html','.htm','.pdf')):
                url+='#'+quote(ref,safe='=')
            a.set('href',url)
    return node

def index_passages(node, week, title, route, kind='week', label=''):
    active_entry=None; current_heading=''
    def add(e,title_text):
        nonlocal active_entry,current_heading
        if not e.get('id'):return None
        e_id=e.get('id')
        alias_text=e.get('data-aliases','')
        active_entry=dict(week=week,weekTitle=title,kind=kind,label=label,title=title_text,breadcrumb=current_heading,aliases=alias_text.split('|') if alias_text else [],href=BASE+route+'#'+quote(e_id),text='')
        search_records.append(active_entry)
        return active_entry
    def walk(e):
        nonlocal active_entry,current_heading
        if not isinstance(e.tag,str) or e.tag in ('script','style','annotation','noscript','svg'):return
        if e.tag in ('h2','h3','h4'):
            if e.tag=='h2':current_heading=text(e)
            add(e,text(e));return
        if e.tag=='details':
            summ=e.find('summary')
            if summ is not None and active_entry is not None:
                prior=active_entry; head=text(summ)
                current=add(e,head+' · '+prior['title'] if len(head)<12 else head)
                if current:current['text']=text(e)
                active_entry=prior;return
        if active_entry and e.text:active_entry['text']+=' '+e.text
        for child in e:
            walk(child)
            if active_entry and child.tail:active_entry['text']+=' '+child.tail
    walk(node)

def build_week(w):
    d=metadata[w];a=normalise_article(fragment((CONTENT/f'weeks/{w}.html').read_text()),w)
    heads=a.xpath('.//h2|.//h3|.//h4');route=f'weeks/{w}/'
    metrics[w]=(len(a.xpath('.//h2')),len(a.xpath('.//details')))
    index_passages(a,w,d['title'],route)
    toc='<ol class="site-chapter-list">'+''.join(f'<li class="site-toc-level-{h.tag[1]}"><a href="#{escape(h.get("id"))}">{escape(text(h))}</a></li>' for h in heads if h.tag!='h4' or not h.xpath('ancestor::details'))+'</ol>'
    nxt=''
    for j,label in [(int(w)-1,'上一讲'),(int(w)+1,'下一讲')]:
        if 1<=j<=12:
            other=f'{j:02d}';nxt+=f'<a href="{BASE}weeks/{other}/"><span>{label} · Lecture {other}</span><strong>{escape(metadata[other]["title"])}</strong></a>'
    article=f'''<div class="lesson-content"><header class="book-header"><p class="site-eyebrow">LECTURE {w} · {escape(d["english"])}</p><h1 id="page-title">{escape(d["title"])}</h1><p class="book-subtitle">{escape(d["summary"])}</p><a class="chapter-materials" href="{BASE}materials/#lecture-{int(w)}">查看本讲课件与配套资料</a></header><article class="textbook-body note-body">{inner(a)}</article></div><nav class="site-adjacent" aria-label="前后讲次">{nxt}</nav>'''
    write(route+'index.html',shell(d['title'],route,article,w,toc,d['summary']))

def build_home():
    cards=[]
    for w in WEEKS:
        d=metadata[w]
        cards.append(f'''<li><a class="site-week-card" href="{BASE}weeks/{w}/"><div class="site-card-top">LECTURE {w}</div><h3>{escape(d['title'])}</h3><p>{escape(d['summary'])}</p><div class="site-card-bottom"><span>{metrics[w][0]} 个章节</span><span class="site-card-progress" data-progress-week="{w}">开始阅读</span></div></a></li>''')
    body=f'''<section class="site-hero course-hero"><div><p class="site-eyebrow">CS5489 · MACHINE LEARNING</p><h1>机器学习<br><span>学习手册</span></h1><p class="site-hero-description">先学怎样划分数据和评价模型，再手算分类、回归和神经网络，最后读懂生成模型与图文模型。十二讲按这个顺序展开。</p><p id="final-cheatsheet"><strong>Final Cheat Sheet · 期末速查</strong><br><a href="{BASE}files/exams/finals/CS5489-final-cheatsheet-en.pdf">英文彩色版 PDF</a> · <a href="{BASE}files/exams/finals/CS5489-final-cheatsheet-en.tex" download>英文 LaTeX 源文件</a> · <a href="{BASE}files/exams/finals/CS5489-final-cheatsheet-handwritten.pdf">手写扫描版 PDF</a></p><div class="site-hero-actions"><a class="site-primary" href="{BASE}weeks/01/">从第 01 讲开始</a><a class="site-secondary" href="{BASE}materials/">课堂资料</a><a class="site-secondary" id="site-continue" hidden href="{BASE}">继续阅读</a></div></div>
<a class="hero-figure" href="{BASE}weeks/08/#pca"><img src="{BASE}assets/projection.svg" width="520" height="245" alt="样本投影到第一主轴，虚线连接原位置和压缩后的坐标"><span>图解 · 主成分投影 <b>Lecture 08</b></span></a></section>
<section class="site-curriculum"><div class="site-section-heading"><h2>课程目录</h2><p><a href="{BASE}assignments/">作业与项目</a>　<a href="{BASE}references/">参考资料</a>　<a href="{REPO}">GitHub 仓库</a></p></div><ol class="site-card-grid">{''.join(cards)}</ol></section>'''
    # Use the recorded PCA knowledge block across different imports.
    match=next(x for x in search_records if x['week']=='08' and 'Principal Component Analysis' in x['title'])
    write('index.html',shell('课程首页','',body.replace(BASE+'weeks/08/#pca',match['href'])))

def build_materials():
    order=[f'lecture-{i}' for i in range(1,13)]+['tutorials','assignments','project','exams']
    sections=[]; targets=[]
    for group in order:
        w=group.split('-')[-1].zfill(2)
        name=(f'Lecture {w} · '+metadata[w]['title']) if group.startswith('lecture-') else intro[group]
        targets.append(f'<a href="#{group}">{("L"+w) if group.startswith("lecture-") else name}</a>')
        entries=[]
        for item in resources[group]:
            title=escape(item['title']);note=escape(item.get('note',''))
            url=escape(material_url(item),quote=True)
            ext=Path(item.get('path','')).suffix.upper().lstrip('.')
            file_link=f'<a href="{url}">{title}</a>' if url else f'<strong>{title}</strong>'
            if item.get('path'):
                raw=REPO+'/blob/main/'+quote(item['path'])
                aside=f'<a class="repo-file" href="{raw}">仓库文件</a>' if url!=raw else ''
            else:aside=''
            entries.append(f'<li id="{material_id(item)}"><div class="resource-line">{file_link}<small>{escape(ext)}</small>{aside}</div>{("<p>"+note+"</p>") if note else ""}</li>')
        backlink=f'<a href="{BASE}weeks/{w}/">阅读本讲笔记</a>' if group.startswith('lecture-') else ''
        sections.append(f'<section class="resource-group"><div class="resource-head"><h2 id="{group}">{escape(name)}</h2>{backlink}</div><ul class="resource-list">{"".join(entries)}</ul></section>')
    body='<div class="site-document resources"><h1>课堂资料</h1><p class="site-lead">按讲次查阅课件、转录与课堂演示。Tutorials、Assignment、Project 和历年试卷各自独立归档。</p><nav class="group-jumps" aria-label="资料分类">'+''.join(targets)+'</nav>'+''.join(sections)+'</div>'
    tree=fragment(body)
    for heading in tree.xpath('.//h2'):
        group=heading.get('id')
        name=text(heading)
        search_records.append(dict(kind='materials',label='课堂资料',week='materials',weekTitle='课堂资料',title=name,breadcrumb='资料索引',href=BASE+'materials/#'+group,aliases=[],text=' '.join(x['title'] for x in resources[group])))
    write('materials/index.html',shell('课堂资料','materials/',body))

def build_assessments():
    a=normalise_article(fragment((CONTENT/'assessments.html').read_text()),'tasks')
    for link in a.xpath('.//a[@href]'):
        p=link.get('href')
        if p.startswith('../materials/') and not p.startswith('../materials/#'):
            target='materials/'+p[len('../materials/'):]; obj=next((it for g in resources.values() for it in g if it.get('path')==target),None)
            if obj:link.set('href',material_url(obj))
    # Preserve explicit task headings so assignment-scoped searches reach the correct section.
    index_passages(a,'assignments','作业与项目','assignments/','assignment','课程考核')
    current=''
    for hit in search_records:
        if hit['kind']!='assignment':continue
        phrase=hit['title']+' '+hit['breadcrumb']
        m=re.search(r'(?:assignment|作业)\s*([12一二])',phrase,re.I)
        if m:current='assignment-'+{'一':'1','二':'2'}.get(m[1],m[1])
        elif re.search(r'project|小组项目|课程项目',phrase,re.I):current='project'
        hit['week']=current or 'assignments'
        hit['label']='课程项目' if current=='project' else '课程作业'
    write('assignments/index.html',shell('作业与项目','assignments/','<div class="site-document assessment lesson-content"><h1>作业与项目</h1>'+inner(a)+'</div>'))

def build_references():
    route='references/'
    a=normalise_article(fragment((CONTENT/'references.html').read_text()),'references')
    toc='<nav class="group-jumps" aria-label="按讲次浏览">'+''.join(
        f'<a href="#lecture-{w}">Lecture {w}</a>' for w in WEEKS)+'</nav>'
    index_passages(a,'references','参考资料',route,'materials','参考资料')
    write(route+'index.html',shell('参考资料',route,
        '<div class="site-document lesson-content"><h1>References（参考资料）</h1>'+toc+inner(a)+'</div>'))

def main():
    for w in WEEKS:metadata[w]=read_json(CONTENT/f'weeks/{w}.json')
    configure_resources()
    for w in WEEKS:build_week(w)
    build_home();build_materials();build_assessments();build_references()
    for item in search_records:item['text']=' '.join(item['text'].split())
    write('search-index.json',json.dumps(search_records,ensure_ascii=False,separators=(',',':')))
    write('404.html',shell('找不到页面','404.html',f'<div class="site-document"><h1>找不到这个页面</h1><a class="site-primary" href="{BASE}">返回课程首页</a></div>'))
    write('.nojekyll','')
    print(f'{len(WEEKS)} lectures and {len(search_records)} searchable passages')

if __name__=='__main__':
    main()
