"""Render a clickable VideoQ course map as a standalone HTML file."""
import argparse
from collections import defaultdict
from html import escape
import json
from math import isfinite
from pathlib import Path
import re
from urllib.parse import urlsplit, parse_qs


def string(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("空文字のラベル・説明・IDは使用できません")
    return escape(value, quote=True)


def timestamp(seconds):
    whole = int(seconds)
    return f"{whole // 60:02d}:{whole % 60:02d}"


def validate_node(node):
    seconds = node["seconds"]
    if type(seconds) not in (int, float) or not isfinite(seconds) or seconds < 0:
        raise ValueError(f"開始秒が不正です: {seconds}")
    url = urlsplit(node["url"])
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise ValueError("認証情報を含まないHTTPS再生リンクが必要です")
    query = parse_qs(url.query)
    if "t" in query and (len(query["t"]) != 1 or not abs(float(query["t"][0]) - seconds) < 1):
        raise ValueError(f"URLと開始秒が一致しません: {node['id']}")
    for field in ("id", "label", "summary"):
        string(node[field])
    words = node.get("words", [])
    if not isinstance(words, list) or any(not isinstance(w, str) for w in words):
        raise ValueError(f"wordsは文字列の一覧にしてください: {node['id']}")



def project_layers(lectures, edges):
    """Project time-ordered leaf nodes and their evidence onto semantic groups."""
    have_topics = all(lecture.get("topics") for lecture in lectures)
    if not have_topics and any("topics" in lecture for lecture in lectures):
        raise ValueError("主要概念を指定する場合は全講義を対象にしてください")
    levels = ["theme", "topic", "detail"] if have_topics else ["theme", "detail"]
    for level in levels:
        rows, owner = [], {}
        for lecture in lectures:
            leaves = lecture["nodes"]
            ids = [n["id"] for n in leaves]
            theme = lecture.get("theme", lecture["title"])
            string(theme)
            topics = lecture.get("topics", [])
            if have_topics:
                if [m for topic in topics for m in topic["members"]] != ids:
                    raise ValueError("主要概念のmembersはキーワードを説明順に一度ずつ含めてください")
                for topic in topics:
                    string(topic["label"])
                    if not topic["members"]:
                        raise ValueError("空の主要概念です")
            topic_name = {m: topic["label"] for topic in topics for m in topic["members"]}
            if level == "theme":
                groups = [{"label": theme, "members": ids}]
            elif level == "topic":
                groups = topics
            else:
                groups = [{"label": n["label"], "members": [n["id"]]} for n in leaves]
            nodes, offset = [], 0
            for group in groups:
                members = group["members"]
                children = leaves[offset:offset + len(members)]
                first = children[0]
                parent = topic_name.get(first["id"], theme) if level == "detail" else theme
                node = dict(first, label=group["label"], members=members, parent=parent,
                            slot=offset + (len(members) - 1) / 2)
                if level != "detail":
                    node["summary"] = "・".join(n["label"] for n in children)
                nodes.append(node)
                owner.update((member, first["id"]) for member in members)
                offset += len(members)
            rows.append(dict(title=lecture["title"], nodes=nodes))
        reasons = defaultdict(list)
        for edge in edges:
            reasons[owner[edge["from"]], owner[edge["to"]]].append(edge["reason"])
        projected = [{"from": a, "to": b, "reason": " ／ ".join(items), "weight": len(items)}
                     for (a, b), items in reasons.items()]
        yield level, rows, projected


def overview(lectures, edges, level, ncols):
    """Place each lecture on a row and route cross-lecture links in the gutters."""
    row_height, col_width, node_width = 122, 178, 154
    left = 16
    rail = left + ncols * col_width
    width, height = rail + 72, row_height * len(lectures) + 12
    positions = {}
    cells, order, bridges = [], [], []
    for row, lecture in enumerate(lectures):
        top = row * row_height + 34
        cells.append(f'<text class="row-title" x="16" y="{top - 10}">{row + 1:02d}　{string(lecture["title"])}</text>')
        for col, node in enumerate(lecture["nodes"]):
            x = left + node["slot"] * col_width
            positions[node["id"]] = x, top
            if col:
                previous_x = positions[lecture["nodes"][col - 1]["id"]][0]
                order.append(f'<path class="order" d="M{previous_x+node_width} {top+30} H{x-4}" marker-end="url(#{level}-next)"/>')
            label = string(node["label"])
            members = escape(json.dumps(node["members"], ensure_ascii=False), quote=True)
            parent = string(node["parent"])
            hierarchy = "" if level == "theme" else f'<span class="parent-label">{parent}</span>'
            count = "" if level == "detail" else f' · {len(node["members"])}語'
            cells.append(
                f'<a data-members="{members}" data-label="{label}" data-parent="{parent}" href="{string(node["url"])}" target="_blank" rel="noopener noreferrer" '
                f'data-node="{string(node["id"])}" aria-label="{label}、{timestamp(node["seconds"])}から再生">'
                f'<title>{label}｜{string(node["summary"])}（{timestamp(node["seconds"])}）</title>'
                f'<rect x="{x}" y="{top}" width="{node_width}" height="60" rx="6"/>'
                f'<foreignObject x="{x+6}" y="{top+1}" width="{node_width-12}" height="58">'
                f'<div xmlns="http://www.w3.org/1999/xhtml" class="map-label">{hierarchy}{label}'
                f'<small>▶ {timestamp(node["seconds"])}{count}</small></div></foreignObject></a>')
    for i, edge in enumerate(edges):
        start, end = edge["from"], edge["to"]
        x1, y1 = positions[start]
        x2, y2 = positions[end]
        x1 += node_width - 17
        x2 += node_width - 22
        route_x = rail + (i % 9) * 7
        y_exit = y1 + 67 + (i % 4) * 3
        y_enter = y2 - 4 - (i % 3) * 2
        path = f'M{x1} {y1+60} V{y_exit} H{route_x} V{y_enter} H{x2} V{y2-1}'
        bridges.append(f'<path class="across" data-start="{string(start)}" data-end="{string(end)}" '
                       f'd="{path}" marker-end="url(#{level}-related)"><title>{string(edge["reason"])}</title></path>')
    markers = ('<defs><marker id="layer-next" viewBox="0 0 6 6" refX="6" refY="3" markerWidth="6" '
               'markerHeight="6" orient="auto"><path d="M0 0L6 3L0 6" fill="#4e6678"/></marker>'
               '<marker id="layer-related" viewBox="0 0 6 6" refX="6" refY="3" markerWidth="6" '
               'markerHeight="6" orient="auto"><path d="M0 0L6 3L0 6" fill="#6d7d92"/></marker></defs>')
    hidden = "" if level == "detail" else " hidden"
    count = sum(len(row["nodes"]) for row in lectures)
    return (f'<svg data-level="{level}" data-count="{count}" data-relations="{len(edges)}"{hidden} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'style="min-width:{width * .82:.0f}px" aria-label="全講義のキーワードと学習順">'
            + markers.replace("layer-", level + "-") + ''.join(bridges + order + cells) + '</svg>')


def terms_view(lectures, edges, ncols):
    """キーワードの位置を保ったまま、その下に用語を縦に並べる。"""
    col, wide, chip, step, head = 178, 154, 143, 42, 60
    left = 16
    rail = left + ncols * col
    spots, cells, order, bridges, top = {}, [], [], [], 34
    for row, lecture in enumerate(lectures, 1):
        most = max(len(n.get("terms", [])) for n in lecture["nodes"])
        bottom = top + head + 8 + most * step
        cells.append(f'<text class="row-title" x="16" y="{top - 10}">{row:02d}　{string(lecture["title"])}</text>')
        for c, node in enumerate(lecture["nodes"]):
            x = left + c * col
            spots[node["id"]] = x, top, bottom
            if c:
                order.append(f'<path class="order" d="M{x-col+wide} {top+30} H{x-4}" marker-end="url(#term-next)"/>')
            label, time = string(node["label"]), timestamp(node["seconds"])
            members = escape(json.dumps([node["id"]], ensure_ascii=False), quote=True)
            cells.append(
                f'<a class="term-head" data-members="{members}" data-label="{label}" data-same="{label}" data-row="{row}" '
                f'href="{string(node["url"])}" target="_blank" rel="noopener noreferrer" data-node="{string(node["id"])}" '
                f'aria-label="{label}、{time}から再生"><title>{label}｜{string(node["summary"])}（{time}）</title>'
                f'<rect x="{x}" y="{top}" width="{wide}" height="{head}" rx="6"/>'
                f'<foreignObject x="{x+6}" y="{top+1}" width="{wide-12}" height="{head-2}"><div xmlns="http://www.w3.org/1999/xhtml" '
                f'class="map-label">{label}<small>▶ {time}</small></div></foreignObject></a>')
            terms = node.get("terms", [])
            first = top + head + 8
            if terms:
                ticks = "".join(f'M{x+4} {first+i*step+18} h7' for i in range(len(terms)))
                cells.append(f'<path class="spine" d="M{x+4} {top+head} V{first+(len(terms)-1)*step+18} {ticks}"/>')
            for i, term in enumerate(terms):
                y = first + i * step
                name, time = string(term["label"]), timestamp(term["seconds"])
                cells.append(
                    f'<a class="term" data-term="{string(term["id"])}" data-owner="{string(node["id"])}" data-label="{name}" '
                    f'data-same="{name}" data-row="{row}" href="{string(term["url"])}" target="_blank" rel="noopener noreferrer" '
                    f'aria-label="{name}、{time}から再生"><title>{name}｜{string(term["summary"])}（{time}）</title>'
                    f'<rect x="{x+wide-chip}" y="{y}" width="{chip}" height="36" rx="5"/>'
                    f'<foreignObject x="{x+wide-chip+6}" y="{y+1}" width="{chip-10}" height="34"><div xmlns="http://www.w3.org/1999/xhtml" '
                    f'class="term-label"><span>{name}</span><small>{time}</small></div></foreignObject></a>')
        top = bottom + 56
    for i, edge in enumerate(edges):
        x1, y1, b1 = spots[edge["from"]]
        x2, y2, _ = spots[edge["to"]]
        down, route = x1 + wide + 6 + (i % 3) * 4, rail + (i % 9) * 7
        x2 += wide - 22
        path = f'M{x1+wide} {y1+44} H{down} V{b1+(i%4)*3} H{route} V{y2-4-(i%3)*2} H{x2} V{y2-1}'
        bridges.append(f'<path class="across" data-start="{string(edge["from"])}" data-end="{string(edge["to"])}" d="{path}" '
                       f'marker-end="url(#term-related)"><title>{string(edge["reason"])}</title></path>')
    markers = "".join(
        f'<marker id="term-{name}" viewBox="0 0 6 6" refX="6" refY="3" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M0 0L6 3L0 6" fill="{color}"/></marker>' for name, color in (("next", "#4e6678"), ("related", "#6d7d92")))
    count = sum(len(n.get("terms", [])) for lecture in lectures for n in lecture["nodes"])
    width = rail + 72
    return (f'<svg data-level="term" data-count="{count}" data-relations="{len(edges)}" hidden xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {width} {top - 30}" style="min-width:{width * .82:.0f}px" aria-label="キーワードごとの用語">'
            f'<defs>{markers}</defs>' + "".join(bridges + order + cells) + "</svg>")


def render(data):
    lectures = data["lectures"]
    lookup = {}
    incoming = defaultdict(list)
    term_ids = set()
    if not lectures:
        raise ValueError("講義がありません")
    for index, lecture in enumerate(lectures, 1):
        string(lecture["title"])
        if len(lecture["nodes"]) < 2:
            raise ValueError(f"講義 {index} に複数の概念が必要です")
        previous = -1
        for node in lecture["nodes"]:
            validate_node(node)
            if node["id"] in lookup or node["seconds"] < previous:
                raise ValueError(f"IDの重複または時刻の逆転: {node['id']}")
            lookup[node["id"]] = (index, node)
            previous = node["seconds"]
            before = -1
            for term in node.get("terms", []):
                validate_node(term)
                if term["id"] in term_ids or term["seconds"] < before:
                    raise ValueError(f"用語のIDの重複または時刻の逆転: {term['id']}")
                term_ids.add(term["id"])
                before = term["seconds"]
    if term_ids & set(lookup):
        raise ValueError("用語とキーワードでIDが重複しています")

    def words(node):
        return f' data-words="{escape(" ".join(node["words"]), quote=True)}"' if node.get("words") else ""

    def cell(node):
        if not term_ids:
            return node_link(node)
        items = "".join(
            f'<a href="{string(t["url"])}" target="_blank" rel="noopener noreferrer" data-key="{string(t["id"])}" '
            f'data-owner="{string(node["id"])}"{words(t)} title="{string(t["summary"])}">{string(t["label"])}'
            f'<time>{timestamp(t["seconds"])}</time></a>' for t in node.get("terms", []))
        return f'<div class="cell">{node_link(node)}' + (f'<div class="terms">{items}</div>' if items else "") + '</div>'

    def node_link(node, lecture_number=None):
        name = string(node["label"])
        url = string(node["url"])
        time = timestamp(node["seconds"])
        if lecture_number is not None:
            content = f'<small>講義 {lecture_number:02d}</small><b>{name}</b><time>{time} ↗</time>'
            cls = "mini"
        else:
            content = (f'<span class="meta"><span class="play">▶</span><time>{time}</time></span>'
                       f'<b>{name}</b><span class="summary">{string(node["summary"])}</span>')
            cls = "node"
        return (f'<a class="{cls}" href="{url}" target="_blank" rel="noopener noreferrer" '
                f'data-key="{string(node["id"])}"{words(node)} aria-label="{name}（{time}から動画を開く）">{content}</a>')

    edges = set()
    for edge in data["edges"]:
        key = edge["from"], edge["to"]
        source_i, source = lookup[key[0]]
        dest_i, dest = lookup[key[1]]
        if key in edges or source_i >= dest_i:
            raise ValueError(f"重複または講義順に沿わない講義間エッジ: {key}")
        edges.add(key)
        incoming[dest_i].append(
            '<div class="relation"><div class="pair">' + node_link(source, source_i) +
            '<span class="bridge" aria-label="から">→</span>' + node_link(dest, dest_i) +
            '</div><p>' + string(edge["reason"]) + '</p></div>')

    nav, sections = [], []
    for i, lecture in enumerate(lectures, 1):
        title = string(lecture["title"])
        nav.append(f'<a href="#lecture-{i}"><span>{i:02d}</span>{title}</a>')
        nodes = '<span class="step" aria-hidden="true">→</span>'.join(
            cell(node) for node in lecture["nodes"])
        cross = ""
        if incoming[i]:
            cross = (f'<details class="related"><summary>他の講義からのつながり '
                     f'<span>{len(incoming[i])}件</span></summary>' +
                     ''.join(incoming[i]) + '</details>')
        sections.append(f'<section id="lecture-{i}"><h2><span>{i:02d}</span>{title}</h2>'
                        f'<div class="flow">{nodes}</div>{cross}</section>')
    template = (Path(__file__).resolve().parents[1] / "assets/map.html").read_text(encoding="utf-8")
    ncols = max(len(l["nodes"]) for l in lectures)
    layers = [overview(rows, links, level, ncols) for level, rows, links in project_layers(lectures, data["edges"])]
    if term_ids:
        layers.append(terms_view(lectures, data["edges"], ncols))
    values = dict(TITLE=string(data["title"]), INTRO=string(data["intro"]),
                  SOURCE=string(data["source"]), LECTURES=str(len(lectures)), NODES=str(len(lookup)),
                  EDGES=str(len(edges)), OVERVIEW="".join(layers),
                  TERMS=f"<span><strong>{len(term_ids)}</strong>用語</span>" if term_ids else "",
                  NAV="".join(nav), SECTIONS="".join(sections))
    return re.sub(r"@@([A-Z]+)@@", lambda match: values[match[1]], template)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    result = render(json.loads(args.data.read_text(encoding="utf-8")))
    args.html.write_text(result, encoding="utf-8")
