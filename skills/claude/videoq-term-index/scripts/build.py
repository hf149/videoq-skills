#!/usr/bin/env python3
"""用語さくいんのデータを点検し、1つのHTMLにまとめる。

使い方: python3 build.py 作業フォルダ [--check 講座ID-動画ID]
入力:   config.json, index-data/<講座ID>-<動画ID>.json
出力:   term-index.html(学生用)
--check は1講義だけを点検し、何も書き出さない。
問題があれば一覧を表示し、何も書き出さずに終了する。標準ライブラリだけで動く。
"""
import argparse
import html
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "index-template.html"
D_KEYS = {"courseId", "videoId", "title", "lastSubtitleSeconds", "terms"}
T_KEYS = {"name", "kana", "en", "alias", "desc", "scenes", "related"}
MAX_SCENE = 240


def sec(t):
    if not isinstance(t, str) or not re.fullmatch(r"\d+:[0-5]\d(?::[0-5]\d)?", t):
        raise ValueError(f"時刻の形式が違う: {t}")
    return sum(int(x) * 60**i for i, x in enumerate(reversed(t.split(":"))))


def is_id(x):
    return type(x) is int and x > 0


def is_text(x):
    return isinstance(x, str) and bool(x.strip())


def is_texts(x):
    return isinstance(x, list) and all(map(is_text, x))


def check_term(t, last, e):
    if not isinstance(t, dict) or set(t) != T_KEYS:
        e(f"用語の項目が違う(必要: {sorted(T_KEYS)}): {str(t)[:40]}")
        return False
    n = t["name"]
    if not all(is_text(t[k]) for k in ("name", "kana", "desc")) or not isinstance(t["en"], str):
        e(f"{n}: name・kana・desc は空でない文字列、en は文字列にする")
        return False
    if not is_texts(t["alias"]) or not is_texts(t["related"]):
        e(f"{n}: alias と related は文字列の一覧にする")
        return False
    if not re.fullmatch(r"[ぁ-ゖー]+", t["kana"]):
        e(f"{n}: 読みは、ひらがなと「ー」だけにする: {t['kana']}")
    if re.search(r"この(講義|動画|回)", t["desc"]):
        e(f"{n}: 説明に「この講義」などを使わない(複数の講義をまとめるため)")
    if n in t["related"]:
        e(f"{n}: 関連語に自分自身がある")
    if not isinstance(t["scenes"], list) or not t["scenes"]:
        e(f"{n}: 場面がない")
        return False
    good = True
    for s in t["scenes"]:
        try:
            a, b, label, main = s
            if not 0 <= sec(a) < sec(b) <= last + 1:
                e(f"{n}: 時刻が範囲外か逆順 {a}〜{b}")
            if sec(b) - sec(a) > MAX_SCENE:
                e(f"{n}: 場面が{MAX_SCENE // 60}分を超える {a}〜{b}")
            if not is_text(label) or type(main) is not int or main not in (0, 1):
                e(f"{n}: 場面の見出しが空か、印が 0・1 でない")
        except (TypeError, ValueError) as x:
            e(f"{n}: 場面の書式が違う({x})")
            good = False
    return good


def load(p, errs):
    def e(m):
        errs.append(f"{p.name}: {m}")

    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as x:
        e(f"読めない({x})")
        return None
    if not isinstance(d, dict) or set(d) != D_KEYS:
        e(f"項目が違う(必要: {sorted(D_KEYS)})")
        return None
    if not is_id(d["courseId"]) or not is_id(d["videoId"]):
        e("courseId と videoId は正の整数にする")
    elif p.stem != f"{d['courseId']}-{d['videoId']}":
        e("ファイル名が <講座ID>-<動画ID> と一致しない")
    last = d["lastSubtitleSeconds"]
    if not is_text(d["title"]) or type(last) not in (int, float) or not 0 < last < 1e6:
        e("title か lastSubtitleSeconds が正しくない")
        return None
    if not isinstance(d["terms"], list) or not d["terms"]:
        e("用語がない")
        return None
    d["terms"] = [t for t in d["terms"] if check_term(t, last, e)]
    names = [t["name"] for t in d["terms"]]
    for n in sorted({n for n in names if names.count(n) > 1}):
        e(f"{n}: 同じ講義の中で用語が重複している")
    return d


def check_shared(data, errs):
    """同じ用語は1項目にまとまるため、講義どうしで読み・英語・説明をそろえる。"""
    seen = defaultdict(list)
    for d in data:
        for t in d["terms"]:
            seen[t["name"]].append((d, t))
    for n, uses in seen.items():
        for key, word in (("kana", "読み"), ("en", "英語"), ("desc", "説明")):
            if len({t[key] for _, t in uses}) > 1:
                errs.append(f"{n}: {word}が講義によって違う\n" + "\n".join(
                    f"    {d['courseId']}-{d['videoId']}: {t[key]}" for d, t in uses))
    for d in data:
        for t in d["terms"]:
            for r in t["related"]:
                if r not in seen:
                    errs.append(f"{d['courseId']}-{d['videoId']}.json: {t['name']} の関連語がない: {r}")
    return seen


def similar(seen):
    """別の名前で二重に載っていそうな用語の組。誤りとは限らないので知らせるだけ。"""
    info = {n: (uses[0][1]["kana"], {a for _, t in uses for a in t["alias"]}) for n, uses in seen.items()}
    names = sorted(info)
    return [(a, b) for i, a in enumerate(names) for b in names[i + 1:]
            if info[a][0] == info[b][0] or (a in info[b][1] and b in info[a][1])]


def natural(s):
    return [(0, int(x), "") if x.isdecimal() else (1, 0, x) for x in re.split(r"(\d+)", s) if x]


def read_config(root):
    try:
        c = json.loads((root / "config.json").read_text(encoding="utf-8"))
        if set(c) == {"subject", "playbackBase"} and is_text(c["subject"]) \
                and re.fullmatch(r"https://[^\s?#\"'<>]+/", c["playbackBase"]):
            return c
    except (OSError, ValueError, TypeError):
        pass
    sys.exit("config.json を確認してください(subject と、https:// で始まり / で終わる playbackBase が必要)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="作業フォルダ")
    ap.add_argument("--check", metavar="ID", help="1講義だけ点検する(例: 9-9)")
    if len(sys.argv) == 1:
        ap.print_help()
        return
    args = ap.parse_args()
    root = Path(args.folder).expanduser().resolve()
    config = read_config(root)
    files = sorted((root / "index-data").glob("*.json"))
    if args.check:
        files = [p for p in files if p.stem == args.check]
    if not files:
        sys.exit("index-data に対象のファイルがありません")
    errs = []
    data = [d for d in (load(p, errs) for p in files) if d]
    seen = check_shared(data, errs)
    if errs:
        sys.exit("直してから再実行してください:\n" + "\n".join(errs))
    count = f"{len(data)}講義 {len(seen)}語 {sum(len(t['scenes']) for d in data for t in d['terms'])}場面"
    for a, b in similar(seen):
        print(f"確認: 「{a}」と「{b}」は同じ用語かもしれません。同じなら name をそろえてください")
    if args.check:
        print(f"{args.check} OK {count}")
        return
    data.sort(key=lambda d: natural(d["title"]))

    def enc(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    parts = {"<!--SUBJECT-->": html.escape(config["subject"]), "/*CONFIG*/{}": enc(config), "/*DATA*/[]": enc(data)}
    page = re.sub("|".join(map(re.escape, parts)), lambda m: parts[m[0]], TEMPLATE.read_text(encoding="utf-8"))
    out = root / "term-index.html"
    out.write_text(page, encoding="utf-8")
    print(f"学生用: {out}({count})")


if __name__ == "__main__":
    main()
