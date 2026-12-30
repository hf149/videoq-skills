#!/usr/bin/env python3
"""質問と講義の場面のデータを点検し、縦型の視聴ページにまとめる。

使い方: python3 build.py 作業フォルダ [--check]
入力:   shorts.json
出力:   question-shorts.html(学生用)
        teacher-check.md(先生用。根拠の質問IDと、作らなかった質問)
--check は点検だけ行い、何も書き出さない。
動画はVideoQのサーバーから再生する。動画ファイルは作らない。標準ライブラリだけで動く。
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "shorts.html"
MIN_LEN, MAX_LEN = 10, 120
MAX_QUESTION, MAX_POINT = 60, 100
TOP_KEYS = {"subject", "playbackBase", "lectures", "shorts", "skipped"}
LECTURE_KEYS = {"title", "lastSubtitleSeconds"}
SHORT_KEYS = {"question", "point", "lecture", "start", "end", "questionIds", "reason"}
SKIP_KEYS = {"question", "questionIds", "reason"}


def sec(t):
    m = re.fullmatch(r"(?:(\d+):)?(\d+):([0-5]\d(?:\.\d+)?)", t) if isinstance(t, str) else None
    if not m or (m[1] and int(m[2]) > 59):
        raise ValueError(f"時刻は 分:秒 か 時:分:秒 で書く: {t}")
    return round(int(m[1] or 0) * 3600 + int(m[2]) * 60 + float(m[3]), 3)


def mmss(x):
    return f"{int(x) // 60}:{int(x) % 60:02d}"


def is_text(x):
    return isinstance(x, str) and bool(x.strip())


def is_ids(x):
    return isinstance(x, list) and bool(x) and all(map(is_text, x)) and len(set(x)) == len(x)


def load(root):
    """読み込んで点検する。(データ, 誤りの一覧) を返す。"""
    errs = []
    try:
        d = json.loads((root / "shorts.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as x:
        sys.exit(f"shorts.json を読めません({x})")
    if not isinstance(d, dict) or set(d) != TOP_KEYS or not is_text(d["subject"]) \
            or not isinstance(d["lectures"], dict) or not all(isinstance(d[k], list) for k in ("shorts", "skipped")):
        sys.exit(f"shorts.json の項目が違います(必要: {sorted(TOP_KEYS)})")
    if not is_text(d["playbackBase"]) or not re.fullmatch(r"https://[^\s?#\"'<>]+/", d["playbackBase"]):
        errs.append("playbackBase は https:// で始まり / で終わるアドレスにする")
    if not d["shorts"]:
        errs.append("shorts がない")
    for key, lec in d["lectures"].items():
        if not re.fullmatch(r"[1-9]\d*-[1-9]\d*", key) or not isinstance(lec, dict) or set(lec) != LECTURE_KEYS \
                or not is_text(lec["title"]) or type(lec["lastSubtitleSeconds"]) not in (int, float):
            errs.append(f"lectures {key}: キーは <講座ID>-<動画ID>、項目は {sorted(LECTURE_KEYS)}")
            d["lectures"][key] = None
    used = {}
    for n, s in enumerate(d["shorts"], 1):
        if not isinstance(s, dict) or set(s) != SHORT_KEYS or not is_ids(s["questionIds"]) \
                or not all(is_text(s[k]) for k in ("question", "point", "reason")):
            errs.append(f"{n}本目: 項目が違うか、空の項目がある(必要: {sorted(SHORT_KEYS)})")
            continue
        for q in s["questionIds"]:
            if q in used:
                errs.append(f"{n}本目: 質問 {q} は{used[q]}本目でも使っている")
            used.setdefault(q, n)
        if len(s["question"]) > MAX_QUESTION or len(s["point"]) > MAX_POINT:
            errs.append(f"{n}本目: 長すぎて画面に入らない。質問は{MAX_QUESTION}字、要点は{MAX_POINT}字までにする")
        lec = d["lectures"].get(s["lecture"])
        if not lec:
            errs.append(f"{n}本目: 講義 {s['lecture']} が lectures に正しく書かれていない")
            continue
        try:
            s["a"], s["b"] = sec(s["start"]), sec(s["end"])
        except ValueError as x:
            errs.append(f"{n}本目: {x}")
            continue
        if not MIN_LEN <= s["b"] - s["a"] <= MAX_LEN:
            errs.append(f"{n}本目: 長さは{MIN_LEN}〜{MAX_LEN}秒にする({s['start']}〜{s['end']})")
        if s["b"] > lec["lastSubtitleSeconds"] + 1:
            errs.append(f"{n}本目: 終わりの時刻が、講義の字幕の終わりを超えている")
    for s in d["skipped"]:
        if not isinstance(s, dict) or set(s) != SKIP_KEYS or not is_ids(s["questionIds"]) \
                or not is_text(s["question"]) or not is_text(s["reason"]):
            errs.append(f"skipped の項目が違う(必要: {sorted(SKIP_KEYS)})")
            continue
        for q in s["questionIds"]:
            if q in used:
                errs.append(f"質問 {q} が、作る方と作らない方の両方にある")
    return d, errs


def cell(x):
    return html.escape(str(x), quote=False).replace("|", "\\|").replace("\n", " ")


def report(d):
    out = [f"# {d['subject']} 質問ショート動画の確認表(先生用)", "",
           "質問の件数は、質問した人数や理解度を表しません。学生には配らないでください。", "",
           "| 番号 | 質問 | 講義と時刻 | 件数 | 質問ID | この場面を選んだ理由 |", "|---|---|---|---|---|---|"]
    out += [f"| {n} | {cell(s['question'])} | {cell(d['lectures'][s['lecture']]['title'])} {s['start']}〜{s['end']} | "
            f"{len(s['questionIds'])} | {cell('、'.join(s['questionIds']))} | {cell(s['reason'])} |"
            for n, s in enumerate(d["shorts"], 1)]
    out += ["", "## ショート動画にしなかった質問", ""]
    out += [f"- {cell(s['question'])}({cell('、'.join(s['questionIds']))}): {cell(s['reason'])}" for s in d["skipped"]] or ["なし"]
    return "\n".join(out) + "\n"


def page(d):
    data = [{"q": s["question"], "p": s["point"], "n": len(s["questionIds"]), "v": s["lecture"].replace("-", "/"),
             "a": s["a"], "b": s["b"], "l": d["lectures"][s["lecture"]]["title"], "t": f"{mmss(s['a'])}〜{mmss(s['b'])}"}
            for s in d["shorts"]]

    def enc(o):
        return json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")

    parts = {"<!--SUBJECT-->": html.escape(d["subject"]), "/*DATA*/[]": enc(data), "/*BASE*/''": enc(d["playbackBase"])}
    return re.sub("|".join(map(re.escape, parts)), lambda m: parts[m[0]], TEMPLATE.read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--check", action="store_true")
    if len(sys.argv) == 1:
        ap.print_help()
        return
    args = ap.parse_args()
    root = args.folder.expanduser().resolve()
    d, errs = load(root)
    if errs:
        sys.exit("直してから再実行してください:\n" + "\n".join(errs))
    print(f"{len(d['shorts'])}本 合計{mmss(sum(s['b'] - s['a'] for s in d['shorts']))}、作らない質問{len(d['skipped'])}種類")
    if args.check:
        return
    (root / "question-shorts.html").write_text(page(d), encoding="utf-8")
    (root / "teacher-check.md").write_text(report(d), encoding="utf-8")
    print(f"学生用: {root / 'question-shorts.html'}\n先生用: {root / 'teacher-check.md'}")


if __name__ == "__main__":
    main()
