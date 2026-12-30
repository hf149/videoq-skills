#!/usr/bin/env python3
"""用語さくいん(videoq-term-index)のデータを、学習マップのキーワードの下に付ける。

使い方: python3 attach_terms.py graph.json index-dataフォルダ 出力.json
各用語は、くわしい説明の場面(なければ最初の場面)の時刻が入るキーワードの下に置く。
講義に "termPlaces": {"用語名": "キーワードのID"} があれば、その指定を優先する。
すでに付いている用語は付け直す。標準ライブラリだけで動く。
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit, urlunsplit


def sec(t):
    if not re.fullmatch(r"\d+:[0-5]\d(?::[0-5]\d)?", t):
        raise ValueError(f"時刻の形式が違います: {t}")
    return sum(int(x) * 60**i for i, x in enumerate(reversed(t.split(":"))))


def video_of(url):
    """再生リンクから <講座ID>-<動画ID> を取り出す。"""
    u = urlsplit(url)
    if m := re.search(r"/materials-playback/(\d+)/(\d+)/?$", u.path):
        return f"{m[1]}-{m[2]}"
    m, video = re.search(r"/courses/(\d+)/?$", u.path), parse_qs(u.query).get("video")
    if m and video:
        return f"{m[1]}-{video[0]}"
    raise ValueError(f"再生リンクから講座IDと動画IDを読み取れません: {url}")


def at(url, seconds):
    u = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(u.query) if k != "t"] + [("t", seconds)]
    return urlunsplit(u._replace(query=urlencode(query)))


def attach(lecture, terms, key):
    nodes = lecture["nodes"]
    by_id = {n["id"]: n for n in nodes}
    places = lecture.get("termPlaces", {})
    unknown = set(places) - {t["name"] for t in terms} | set(places.values()) - set(by_id)
    if unknown:
        raise ValueError(f"{lecture['title']}: termPlacesの用語かIDが見つかりません: {'、'.join(sorted(unknown))}")
    for n in nodes:
        n["terms"] = []
        n.pop("words", None)

    def owner(seconds):
        return ([n for n in nodes if int(n["seconds"]) <= seconds] or nodes[:1])[-1]

    for i, t in enumerate(terms, 1):
        words = [w for w in (t["kana"], t["en"], *t["alias"]) if w]
        same = next((n for n in nodes if n["label"] == t["name"]), None)
        if same and t["name"] not in places:
            same["words"] = words  # キーワード自体が用語なので、下には重ねて置かない
            continue
        scenes = sorted(t["scenes"], key=lambda s: (not s[3], sec(s[0])))
        home = by_id.get(places.get(t["name"]))
        inside = [s for s in scenes if home and owner(sec(s[0])) is home]
        seconds = sec((inside or scenes)[0][0])
        home = home or owner(seconds)
        home["terms"].append(dict(id=f"term-{key}-{i}", label=t["name"], summary=t["desc"], words=words,
                                  seconds=seconds, url=at(home["url"], seconds)))
    for n in nodes:
        n["terms"].sort(key=lambda t: t["seconds"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("graph", type=Path)
    parser.add_argument("index", type=Path, help="用語さくいんの index-data フォルダ")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.graph.read_text(encoding="utf-8"))
        index = {}
        for p in sorted(args.index.glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            index[f"{d['courseId']}-{d['videoId']}"] = d["terms"]
        used = set()
        for lecture in data["lectures"]:
            keys = {video_of(n["url"]) for n in lecture["nodes"]}
            if len(keys) != 1:
                raise ValueError(f"{lecture['title']}: 1つの講義に複数の動画があります")
            key = keys.pop()
            if key not in index:
                raise ValueError(f"{lecture['title']}: 用語さくいんのデータ {key} がありません")
            used.add(key)
            attach(lecture, index[key], key)
    except (OSError, ValueError, KeyError, TypeError) as x:
        sys.exit(f"用語を付けられませんでした: {x}")
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for lecture in data["lectures"]:
        print(lecture["title"])
        for n in lecture["nodes"]:
            print(f"  {n['label']}: {'、'.join(t['label'] for t in n['terms']) or '-'}")
    print(f"{sum(len(n['terms']) for l in data['lectures'] for n in l['nodes'])}用語を付けました")
    if set(index) - used:
        print(f"マップにない講義のさくいんは使っていません: {'、'.join(sorted(set(index) - used))}")


if __name__ == "__main__":
    main()
