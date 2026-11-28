"""Prepare one GitHub Pages artifact with the site and the browser-readable archival files."""
from pathlib import Path
import argparse
import shutil
from resource_layout import RESOURCE_DIRS, is_preview, pages_file_path

ROOT = Path(__file__).resolve().parents[1]
def stage(target):
    target = target.resolve()
    if target.exists() and any(target.iterdir()):
        raise ValueError("Choose an empty output directory")
    target.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / 'docs', target, dirs_exist_ok=True)
    for name in RESOURCE_DIRS:
        for file in (ROOT / name).rglob('*'):
            relative = file.relative_to(ROOT).as_posix()
            if not file.is_file() or not is_preview(relative):
                continue
            out = target / 'files' / pages_file_path(relative)
            if out.exists():
                raise ValueError(f'Duplicate Pages file: {out.relative_to(target)}')
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, out)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    stage(parser.parse_args().output)
