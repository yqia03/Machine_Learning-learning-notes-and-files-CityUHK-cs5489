"""Import the authored, local multi-page textbooks supplied for lectures 6–12."""
import argparse
import json
import re
import shutil
from pathlib import Path
from urllib.parse import unquote, urlsplit
from lxml import etree, html

REPO = Path(__file__).resolve().parents[1]
TOPICS = {
    6: ('卷积神经网络与正则化', 'Convolutional Neural Networks', '怎样把同一个滤波器用于图像的每个位置，并让分类器在新图上也能工作？'),
    7: ('训练深层网络与迁移学习', 'Deep Learning', '跟踪一次梯度更新，比较深层网络架构，再把预训练特征用于蛋糕分类。'),
    8: ('降维与流形学习', 'Dimensionality Reduction', '将样本压缩成少数坐标时，方差、类别分离和邻居关系各自保住了什么？'),
    9: ('聚类与图像分割', 'Clustering', '同一组像素按中心、密度峰或图的连通性分组，为什么会得到不同的区域？'),
    10: ('自编码器与深度生成模型', 'Deep Generative Models', '从重建一个数字开始，比较 VAE、GAN 和扩散模型生成新图像的过程。'),
    11: ('大语言模型的训练与推理', 'Large Language Models', '跟随一个词元经过预训练、偏好学习和解码，弄清何时更新参数、何时使用缓存。'),
    12: ('视觉语言模型与图文对齐', 'Vision Language Models', '用图文检索与十个视觉问答案例，检验模型如何配对、定位和使用图中证据。'),
}

def write_week(course, number):
    ident = f'{number:02d}'
    root = course / f'Lecture{number}'
    textbook = root / 'textbook'
    pages = json.loads((textbook / 'textbook-index.json').read_text())['pages']
    if number == 6:
        pages = [p for p in pages if p['path'] != 'index.html' or len(pages) == 4]
    dest = REPO / 'docs/assets/notes' / ident
    dest.mkdir(parents=True, exist_ok=True)
    pieces = []
    for pg in pages:
        source = textbook / pg['path']
        tree = html.parse(source)
        article = tree.xpath('//article')[0]
        for item in article.xpath('.//img[@src]|.//audio[@src]|.//source[@src]'):
            original = (source.parent / unquote(item.get('src'))).resolve()
            if not original.is_relative_to((textbook / 'assets').resolve()):
                raise ValueError(f'Unexpected illustration outside textbook assets: {original.name}')
            shutil.copyfile(original, dest / original.name)
            item.set('src', f'../../assets/notes/{ident}/{original.name}')
        for link in article.xpath('.//a[@href]'):
            url = urlsplit(link.get('href'))
            if url.scheme or url.netloc or not url.path:
                continue
            f = (source.parent / unquote(url.path)).resolve()
            if f.is_relative_to(textbook.resolve()) and f.suffix == '.html':
                link.set('href', '#' + (unquote(url.fragment) or 'page-title'))
            else:
                link.set('href', f'../../materials/#lecture-{number}')
                local = f.relative_to(root.resolve()).as_posix() if f.is_relative_to(root.resolve()) else ''
                personal = re.search(r'(?:/\.study-work/|/submit/|completed|_completed)', local, re.I)
                if personal:
                    link.drop_tag() if not link.text else None
                    if link.getparent() is not None and link.tag == 'a':
                        link.tag = 'span'
                        link.attrib.clear()
                        link.text = '配套练习的既有运行记录'
                elif local:
                    link.set('data-original', f'Lecture{number}/{local}')
                    if url.fragment:
                        link.set('data-locator', unquote(url.fragment))
        pieces.extend(etree.tostring(e, method='html', encoding='unicode') for e in article)
    path = REPO / 'content/weeks'
    (path / f'{ident}.html').write_text('\n'.join(pieces))
    title, english, summary = TOPICS[number]
    (path / f'{ident}.json').write_text(json.dumps(dict(title=title, english=english, summary=summary), ensure_ascii=False, indent=2)+'\n')

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('course', type=Path, help='Directory containing the LectureN source directories')
    folder=ap.parse_args().course.resolve()
    for n in TOPICS:
        write_week(folder,n)
