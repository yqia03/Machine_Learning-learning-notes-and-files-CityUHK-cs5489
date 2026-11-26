"""Prepare one GitHub Pages artifact with the site and the browser-readable archival files."""
from pathlib import Path
import argparse
import shutil

ROOT = Path(__file__).resolve().parents[1]
PREVIEW_SUFFIXES = {'.pdf','.html','.htm','.png','.jpg','.jpeg','.gif','.webp','.svg','.txt','.md','.wav','.css','.js','.woff','.woff2'}
def stage(target):
    target=target.resolve()
    if target.exists() and any(target.iterdir()):
        raise ValueError('Choose an empty output directory')
    target.mkdir(parents=True,exist_ok=True)
    shutil.copytree(ROOT/'docs',target,dirs_exist_ok=True)
    materials=ROOT/'materials'
    for file in materials.rglob('*'):
        if not file.is_file() or file.suffix.lower() not in PREVIEW_SUFFIXES:continue
        out=target/'files'/file.relative_to(materials)
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(file,out)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    stage(parser.parse_args().output)
