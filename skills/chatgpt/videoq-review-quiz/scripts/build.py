#!/usr/bin/env python3
"""復習問題のデータを点検し、学生用の画面と先生用の確認表を作る。

使い方: python3 build.py 作業フォルダ
入力:   config.json, quiz-data/<講座ID>-<動画ID>.json, teacher/<講座ID>-<動画ID>.md
出力:   review-quiz.html(学生用、解答なし), teacher/check-list.html(先生用)
問題があれば一覧を表示し、何も書き出さずに終了する。標準ライブラリだけで動く。
"""
import json
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TIME = r"\d+:\d\d(?::\d\d)?"
COLON = "[:\uff1a]"
Q_KEYS = {"level", "text", "items", "itemStyle", "hint", "videos"}
D_KEYS = {"courseId", "videoId", "title", "lastSubtitleSeconds", "questions"}
LEAK = re.compile(r"</?[a-zA-Z]+[^>]*>|\$|\\|\*\*|要確認|補足】|解答" + COLON)
errs = []


def sec(t):
    if not re.fullmatch(TIME, t):
        raise ValueError(f"時刻の形式が違う: {t}")
    return sum(int(x) * 60**i for i, x in enumerate(reversed(t.split(":"))))


def check_quiz(p):
    def e(m):
        errs.append(f"{p.name}: {m}")

    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        if set(d) != D_KEYS:
            e(f"項目が違う(必要: {sorted(D_KEYS)})")
            return None
        if p.stem != f"{d['courseId']}-{d['videoId']}":
            e("ファイル名が <講座ID>-<動画ID> と一致しない")
        if not d["questions"]:
            e("問題がない")
        for i, q in enumerate(d["questions"], 1):
            if set(q) != Q_KEYS:
                e(f"問{i} 項目が違う(必要: {sorted(Q_KEYS)})")
                continue
            if q["level"] not in (1, 2, 3):
                e(f"問{i} level は 1〜3")
            if q["itemStyle"] not in ("number", "plain"):
                e(f"問{i} itemStyle は number か plain")
            if not q["text"].strip() or not q["hint"].strip():
                e(f"問{i} 問題文かヒントが空")
            if not 1 <= len(q["videos"]) <= 2:
                e(f"問{i} ヒント動画は1〜2区間")
            for a, b in q["videos"]:
                if not sec(a) < sec(b) <= d["lastSubtitleSeconds"] + 1:
                    e(f"問{i} 時刻が範囲外か逆順: {a}〜{b}")
            for t in [q["text"], q["hint"], *q["items"]]:
                if LEAK.search(t):
                    e(f"問{i} 使えない記法か、先生用の内容が混ざっている: {t[:40]}")
        return {**d, "key": p.stem}
    except Exception as x:
        e(f"読めない({type(x).__name__}: {x})")
        return None


def squeeze(t):
    return re.sub(r"\s|\*\*", "", t)


def check_teacher(p, d):
    def e(m):
        errs.append(f"teacher/{p.name}: {m}")

    if not p.exists():
        e("ファイルがない")
        return []
    text = p.read_text(encoding="utf-8")
    for i, q in enumerate(d["questions"], 1):
        s = re.search(rf"(?ms)^## 問{i}(?!\d)(.*?)(?=^## |\Z)", text)
        if not s:
            e(f"「## 問{i}」がない")
            continue
        flat = squeeze(s[1])
        for t in [*q["text"].splitlines(), *q["items"]]:
            if squeeze(t) not in flat:
                e(f"問{i} 学生用と問題文が違う: {t[:40]}")
    n = len(re.findall(r"\*\*解答" + COLON + r"\*\*", text))
    if n < len(d["questions"]):
        e(f"「**解答:**」が{n}個しかない")
    parts = re.split(r"(?m)^#+.*先生の確認が必要.*$", text)
    if len(parts) != 2:
        e("「## 先生の確認が必要な箇所」が1つ必要")
        return []
    rows = []
    for l in filter(str.strip, parts[1].splitlines()):
        if l.strip() == "なし":
            continue
        m = re.match(r"(\d+)\. \[([ABC])\] \*\*(.+?)" + COLON + r"\*\* ?(.+)$", l)
        if not m:
            e(f"確認箇所の書式が違う: {l[:50]}")
            continue
        # 見出しの末尾のかっこに、時刻と問番号が入っている
        g = re.match("(.*)[(\uff08]([^()\uff08\uff09]*(?:\\d:\\d\\d|問\\d)[^()\uff08\uff09]*)[)\uff09]$", m[3])
        title, ref = (g[1], g[2]) if g else (m[3], "")
        times = []
        for t in re.findall(rf"{TIME}(?:〜{TIME})?", ref):
            if sec(t.split("〜")[-1]) > d["lastSubtitleSeconds"] + 1:
                e(f"確認箇所{m[1]} 時刻が範囲外: {t}")
            times.append([t, max(0, sec(t.split("〜")[0]) - 5)])
        q = re.search(r"問[\d・]+", ref)
        rows.append({
            "id": f"{d['key']}-{m[1]}", "c": d["courseId"], "v": d["videoId"], "lec": d["title"],
            "level": m[2], "title": title, "body": m[4].replace("**", ""),
            "times": times, "q": q[0] if q else "",
        })
    return rows


def fill(name, config, data):
    def enc(o):
        return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    html = (ASSETS / name).read_text(encoding="utf-8")
    return html.replace("/*CONFIG*/{}", enc(config)).replace("/*DATA*/[]", enc(data))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = Path(sys.argv[1]).expanduser().resolve()
    try:
        config = json.loads((root / "config.json").read_text(encoding="utf-8"))
        ok = set(config) == {"subject", "playbackBase"} and config["subject"].strip() \
            and re.fullmatch(r"https://[^\s?#]+/", config["playbackBase"])
    except (OSError, ValueError):
        ok = False
    if not ok:
        sys.exit("config.json を確認してください(subject と、https:// で始まり / で終わる playbackBase が必要)")
    files = list((root / "quiz-data").glob("*.json"))
    if not files:
        sys.exit("quiz-data に問題ファイルがありません")
    data = [d for d in map(check_quiz, sorted(files)) if d]
    data.sort(key=lambda d: d["title"])
    rows = [r for d in data for r in check_teacher(root / "teacher" / f"{d['key']}.md", d)]
    if errs:
        sys.exit("直してから再実行してください:\n" + "\n".join(errs))
    rows.sort(key=lambda r: "ABC".index(r["level"]))
    quiz, check = root / "review-quiz.html", root / "teacher" / "check-list.html"
    quiz.write_text(fill("quiz-template.html", config, data), encoding="utf-8")
    check.write_text(fill("checklist-template.html", config, rows), encoding="utf-8")
    first = sum(r["level"] == "A" for r in rows)
    print(f"学生用: {quiz}({len(data)}講義 {sum(len(d['questions']) for d in data)}問)")
    print(f"先生用: {check}(要確認 {len(rows)}件、うち先に確認 {first}件)")


main()
