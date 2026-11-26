#!/usr/bin/env python3
"""Import weeks 1–5 from the local lecture notes. Requires lxml and Pillow.

Run this before building the site, with --source pointing to the folder
containing Lecture1, Lecture2, etc. The staged articles go to
SOURCE/.website-work/lectures and content/weeks. Figures go to docs/assets/notes.
"""
from argparse import ArgumentParser
from base64 import b64decode
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from lxml import etree, html
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
BOOKS = (
    ("Week1_学习笔记.html", "机器学习、Python 与概率基础", "Machine Learning Foundations",
     "从手写数字识别出发，学会定义任务、划分数据，并用 Python、NumPy 和概率描述模型。"),
    ("Week2_学习笔记.html", "贝叶斯分类与文本分类", "Bayesian Classification",
     "从鸢尾花测量值和邮件词频估计类条件分布，再用后验概率做出分类决策。"),
    ("Week3_学习笔记.html", "逻辑回归、支持向量机与特征工程", "Discriminative Classification",
     "比较逻辑回归和最大间隔分类器，理解核函数、特征尺度和类别权重怎样改变决策边界。"),
    ("learning_notes/index.html", "回归、正则化与集成学习", "Regression and Ensemble Learning",
     "从房价拟合到共享单车需求预测，比较回归模型，并分析跨年测试误差。"),
    ("Week5-学习教材.html", "神经网络与反向传播", "Neural Networks and Backpropagation",
     "手算感知机与多层网络的更新，再把图像块分类器用于滑窗人脸检测。"),
)


def extract_article(source, week):
    main = html.fromstring(source.read_text()).xpath("//main")[0]
    if week == 5:
        main = main.find("article")
    if week == 3:
        # The reading goals and provenance are inside the old title banner.
        main.find("header").drop_tag()
    excluded = {"eyebrow", "pills", "hero-pills", "quicknav", "mini-toc", "back",
                "back-top", "toplink", "footer", "part-no"}
    for tag in list(main.iterdescendants()):
        if tag.tag in {"h1", "footer", "script", "style", "nav"} or excluded.intersection(tag.classes):
            tag.drop_tree()
    if week == 1:
        for tag in main.xpath('.//*[@id="course-contact"]/p'):
            if "@" in tag.text_content():
                tag.text = tag.text_content().split("。", 1)[1]
        for tag in main.xpath('.//*[@id="course-contact"]//td'):
            if "Prof." in tag.text_content():
                tag.text = tag.text.split("，")[0]
    if week == 2:
        for tag in main.xpath('.//p[starts-with(text(),"来源链接用于回看材料")]'):
            tag.text = "下表保留课件页码和转录行号，可结合本周资料目录核对。"
    if week == 3:
        for tag in main.xpath('.//p[@class="meta"][starts-with(text(),"本笔记以本次 Week3")]'):
            tag.drop_tree()
        # The legacy page promises revealable answers but stored them as paragraphs.
        for answer in main.xpath('.//div[@class="check"]/p'):
            if answer.text_content().startswith("答案"):
                details = html.Element("details")
                etree.SubElement(details, "summary").text = "查看答案与理由"
                answer.addprevious(details)
                details.append(answer)
    return main



def match_reading_styles(article):
    for rating in article.xpath('.//p[@class="rating"]'):
        label, reason = rating.text.split("｜", 1)
        rating.tag, rating.text = "div", None
        rating.set("class", "importance")
        etree.SubElement(rating, "span", {"class": "rating"}).text = label
        etree.SubElement(rating, "span").text = reason
    aliases = {"equation": "math-display", "scope": "learning-goals",
               "example": "worked-example", "note": "callout", "check": "checkpoint"}
    for el in article.iter():
        for key in aliases.keys() & set(el.classes):
            if el.tag not in {"span", "code"}:
                el.classes.add(aliases[key])
    for route in article.xpath('.//div[@class="route"] | .//div[@class="flow"]'):
        for step in route:
            step.tag = "p"
            for label in step.xpath('./span | ./b | ./strong'):
                label.tail = " " + (label.tail or "")

def heading_ids(article, week):
    """Keep hand-authored links while making headings directly addressable."""
    reserved = set(article.xpath(".//@id"))
    for i, heading in enumerate(article.xpath(".//h2 | .//h3"), start=1):
        if heading.get("id"):
            continue
        parent = heading.getparent()
        if parent.get("id") and parent.xpath("./h2 | ./h3")[0] is heading:
            heading.set("id", parent.attrib.pop("id"))
        else:
            name = f"week-{week}-topic-{i}"
            if name in reserved:
                raise ValueError(f"Duplicate heading anchor {name}")
            heading.set("id", name)
            reserved.add(name)


def write_image(content, destination):
    if destination.suffix == ".svg":
        root = etree.fromstring(content, etree.XMLParser(remove_comments=True, resolve_entities=False))
        for metadata in root.xpath('//*[local-name()="metadata"]'):
            metadata.getparent().remove(metadata)
        for node in root.iter():
            if etree.QName(node).localname in {"script", "foreignObject"}:
                raise ValueError(f"Unexpected embedded content in {destination.name}")
            for key, val in node.attrib.items():
                if key.lower().startswith("on") or (etree.QName(key).localname == "href" and not val.startswith("#")):
                    raise ValueError(f"Unexpected active SVG attribute in {destination.name}")
        destination.write_bytes(etree.tostring(root, encoding="utf-8"))
    else:
        # Re-encode only the pixels and the palette's transparency information.
        with Image.open(BytesIO(content)) as src:
            transparency = src.info.get("transparency")
            src.info.clear()
            if transparency is not None:
                src.info["transparency"] = transparency
            src.save(destination, format="PNG", optimize=True)


def publish_images(article, source, public, week):
    prefix = f"../../assets/notes/{week:02d}/"
    for pos, img in enumerate(article.xpath(".//img"), 1):
        src = img.get("src")
        if src.startswith("data:"):
            header, data = src.split(",", 1)
            extension = {"data:image/png;base64": "png", "data:image/svg+xml;base64": "svg"}[header]
            content = b64decode(data, validate=True)
        else:
            original = source.parent / src
            content, extension = original.read_bytes(), original.suffix[1:]
        basename = f"figure-{pos:02d}.{extension}"
        write_image(content, public / basename)
        url = prefix + basename
        img.set("src", url)
        img.set("loading", "lazy")
        img.set("decoding", "async")
        a = img.getparent()
        if a.tag != "a":
            a = html.Element("a")
            a.tail, img.tail = img.tail, None
            img.addprevious(a)
            a.append(img)
        a.set("href", url)
        a.set("title", "查看原尺寸配图")


def original_reference(week, href):
    """Map the private notes' auxiliary indexes onto the published course files."""
    url = urlsplit(unquote(href))
    path, marker = url.path, url.fragment
    if week == 2 and path.startswith("notes_work/"):
        return Path(path).name.replace("_numbered", ""), ""
    if week == 3 and path == "Week3_资料索引.html":
        cell = re.fullmatch(r"(Lecture3[abc])-C(\d{3})", marker)
        if cell:
            return cell[1] + ".html", "cs5489-cell-" + cell[2]
        if re.fullmatch(r"T\d{3}", marker):
            return "Week3_lecture_transcript.txt", ""
        return "", ""
    if week == 4 and path == "source_locator.html":
        cell = re.fullmatch(r"([ab])-c(\d{3})", marker)
        if cell:
            return "Lecture4" + cell[1] + ".html", "cs5489-cell-" + cell[2]
        if re.fullmatch(r"n\d{3}", marker):
            return "tut4/Tutorial4.ipynb", ""
        return "", ""
    return path, marker


def publish_links(article, source, public, week):
    assets = f"../../assets/notes/{week:02d}/"
    for a in article.xpath(".//a[@href]"):
        href = a.get("href")
        if href.startswith(("http://", "https://", "#", assets)):
            continue
        if week == 4 and href in {"tutorial_reference.py", "assets/tutorial_results.json"}:
            path = source.parent / href
            (public / path.name).write_bytes(path.read_bytes())
            a.set("href", assets + path.name)
            continue
        original, locator = original_reference(week, href)
        a.set("href", f"../../materials/#lecture-{week}")
        if original:
            a.set("data-original", f"Lecture{week}/{original}")
            if locator:
                a.set("data-locator", locator)
            a.set("title", original)
        elif a.text_content() in {"资料定位索引", "打开来源定位表"}:
            a.text = "本周资料目录"
        if week == 2 and a.text_content() == "带行号版本":
            a.text = "按原文计行"
            a.attrib.clear()
            a.tag = "span"


def check(article, original, public, week):
    for tag in ["math", "img", "svg", "pre", "table", "figure"]:
        if len(article.findall(".//" + tag)) != len(original.findall(".//" + tag)):
            raise ValueError(f"Week {week} lost or duplicated {tag}")
    ids = Counter(article.xpath(".//@id"))
    if any(v > 1 for v in ids.values()):
        raise ValueError(f"Week {week} has duplicate anchors")
    for link in article.xpath(".//a/@href"):
        if link.startswith("#") and link[1:] not in ids:
            raise ValueError(f"Week {week} has a missing anchor {link}")
        if link.startswith("../../assets/notes/") and not (public / link.split("/")[-1]).is_file():
            raise ValueError(f"Missing asset {link}")
    text = html.tostring(article, encoding="unicode")
    if re.search(r'file://|(?<![\w.])/(?:Users|home)/|[\w.+%-]+@[\w.-]+\.[a-z]{2,}|(?<![\w.])\d{8}(?![.\w])', text, re.I):
        raise ValueError(f"Check public text for possible personal data in week {week}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    for n, (filename, title, english, summary) in enumerate(BOOKS, 1):
        source = args.source / f"Lecture{n}" / filename
        article = extract_article(source, n)
        original = html.fromstring(source.read_text()).xpath("//main")[0]
        public = REPO / "docs" / "assets" / "notes" / f"{n:02d}"
        public.mkdir(parents=True, exist_ok=True)
        match_reading_styles(article)
        heading_ids(article, n)
        publish_images(article, source, public, n)
        publish_links(article, source, public, n)
        check(article, original, public, n)
        target = args.source / ".website-work" / "lectures" / f"{n:02d}"
        target.mkdir(parents=True, exist_ok=True)
        (target / "body.html").write_text("\n".join(html.tostring(el, encoding="unicode") for el in article))
        (target / "meta.json").write_text(json.dumps(
            dict(title=title, english=english, summary=summary), ensure_ascii=False, indent=2) + "\n")
        content = REPO / "content" / "weeks"
        content.mkdir(parents=True, exist_ok=True)
        (content / f"{n:02d}.html").write_bytes((target / "body.html").read_bytes())
        (content / f"{n:02d}.json").write_bytes((target / "meta.json").read_bytes())
        print(f"Week {n}: {len(article.xpath('.//math'))} formulas, {len(article.xpath('.//figure'))} figures")


if __name__ == "__main__":
    main()
