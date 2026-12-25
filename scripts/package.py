#!/usr/bin/env python3
"""skills/<platform>/<name> から dist/<name>-<platform>.zip を作成する。"""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("chatgpt", "claude"))
    parser.add_argument("name", help="skills/ 内のスキルフォルダ名")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    if not args.name or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in args.name):
        parser.error("スキル名には英小文字・数字・ハイフンを使ってください")
    source = root / "skills" / args.platform / args.name
    if not (source / "SKILL.md").is_file():
        parser.error("SKILL.md が見つかりません")
    target = root / "dist" / f"{args.name}-{args.platform}.zip"
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            rel = path.relative_to(source)
            if not path.is_file() or any(p.startswith(".") or p == "__pycache__" for p in rel.parts) or path.suffix == ".pyc":
                continue
            if path.is_symlink():
                parser.error(f"シンボリックリンクは含められません: {rel}")
            info = ZipInfo(f"{args.name}/{rel.as_posix()}", date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())
    print(target)


if __name__ == "__main__":
    main()
