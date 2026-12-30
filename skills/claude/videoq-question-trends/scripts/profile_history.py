#!/usr/bin/env python3
"""get_chat_historyの結果(JSON)を検査し、質問者と回答を除いた作業用JSONと基礎集計を作る。

--video で講義回の動画を指定すると、その回に関する質問を選び出す。
"""
import argparse
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path


def load_page(path):
    """ツールの応答そのもの、または {"meta":…, "history":[…]} の形を受け付ける。"""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict) and isinstance(data.get("structuredContent"), dict):
        data = data["structuredContent"]
    if not isinstance(data, dict) or not isinstance(data.get("history"), list):
        raise ValueError(f"{path.name}: history の配列がありません")
    meta = data.get("meta")
    total = meta.get("total") if isinstance(meta, dict) else None
    if type(total) is not int or total < 0:
        raise ValueError(f"{path.name}: meta.total がありません。全件を読めたか確かめるために必要です")
    return total, data["history"]


def parse_offset(value):
    match = re.fullmatch(r"([+-])(\d{2}):(\d{2})", value)
    if not match or int(match[2]) > 14 or int(match[3]) > 59:
        raise ValueError("--utc-offset は +09:00 の形で指定してください")
    delta = timedelta(hours=int(match[2]), minutes=int(match[3]))
    return timezone(-delta if match[1] == "-" else delta)


def parse_day(value, zone):
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:  # 時差の記載がなければ推測しない
        return None
    return moment.astimezone(zone).date().isoformat()


def to_record(item, zone, where):
    """必要な項目だけを写す。asked_by と answer は意図的に取り込まない。"""
    if not isinstance(item, dict) or type(item.get("id")) is not int:
        raise ValueError(f"{where}: id が整数ではない項目があります")
    if not isinstance(item.get("question"), str):
        raise ValueError(f"{where}: id {item['id']} に question がありません")
    if type(item.get("course")) is not int:
        raise ValueError(f"{where}: id {item['id']} に course がありません")
    feedback = item.get("feedback")
    if feedback not in ("good", "bad", None):
        raise ValueError(f"{where}: id {item['id']} の feedback が不明な値です")
    raw_date = item.get("created_at") or ""
    return {
        "id": f"Q{item['id']}", "source_record": item["id"],
        "question": item["question"].strip(),
        "date_raw": raw_date, "date": parse_day(raw_date, zone),
        "course": str(item["course"]), "video": "", "scene_time": "",
        "feedback": feedback,
        "cited_scenes": [{k: c.get(k) for k in ("video_id", "title", "start_time", "end_time")}
                         for c in item.get("citations") or [] if isinstance(c, dict)],
    }


def mark_lecture(records, videos):
    """回答が引用した動画で分ける。履歴には、学生が見ていた動画は記録されていない。"""
    for record in records:
        cited = {c["video_id"] for c in record["cited_scenes"]} - {None}
        record["lecture_match"] = "cited" if cited & videos else "other" if cited else "none"


def choose_lecture(records, decisions):
    """引用がある質問は含め、残りは1件ずつの判断に従う。判断のない質問があれば止める。"""
    if not isinstance(decisions, dict):
        raise ValueError('判断のファイルは {"Q12": {"include": true, "reason": "理由"}} の形にしてください')
    unknown = sorted(set(decisions) - {r["id"] for r in records})
    if unknown:
        raise ValueError(f"履歴にない質問IDがあります: {', '.join(unknown)}")
    for key, value in decisions.items():
        if (not isinstance(value, dict) or type(value.get("include")) is not bool
                or not isinstance(value.get("reason"), str) or not value["reason"].strip()):
            raise ValueError(f"{key}: include(true/false)と reason(理由)が必要です")
    missing = [r["id"] for r in records if r["lecture_match"] != "cited" and r["id"] not in decisions]
    if missing:
        raise ValueError(f"講義回に関するか判断していない質問が{len(missing)}件あります: {', '.join(missing)}")
    chosen, excluded = [], []
    for record in records:
        decision = decisions.get(record["id"])
        if decision and not decision["include"]:
            excluded.append(record["id"])
            continue
        record["lecture_basis"] = "citation" if record["lecture_match"] == "cited" else "content"
        record["lecture_reason"] = decision["reason"].strip() if decision else ""
        chosen.append(record)
    return chosen, excluded


def profile(pages, utc_offset="+00:00", videos=None, decisions=None):
    zone = parse_offset(utc_offset)
    totals, found, repeated = {}, {}, 0
    warnings = []
    empty_page_total = None
    for name, total, items in pages:
        records = [to_record(i, zone, name) for i in items]
        courses = {r["course"] for r in records}
        if len(courses) > 1:
            raise ValueError(f"{name}: 1ページに複数の講座が混ざっています。講座ごとに保存してください")
        if not courses:
            empty_page_total = max(total, empty_page_total or 0)
        for course in courses:
            totals.setdefault(course, set()).add(total)
        for record in records:
            old = found.get(record["source_record"])
            if old is None:
                found[record["source_record"]] = record
                continue
            if any(old[k] != record[k] for k in ("question", "course", "date_raw")):
                raise ValueError(f"{name}: id {record['source_record']} の内容がページ間で違います")
            old["feedback"] = record["feedback"]
            repeated += 1
    fetched = Counter(r["course"] for r in found.values())
    incomplete = {c: {"total": max(t), "fetched": fetched[c]}
                  for c, t in totals.items() if fetched[c] != max(t)}
    if empty_page_total and not found:
        incomplete["(不明)"] = {"total": empty_page_total, "fetched": 0}
    if incomplete:
        warnings.append(f"全件を読めていません {incomplete}。続きを取得するか、一部だけの分析と明記してください")
    if any(len(t) > 1 for t in totals.values()):
        warnings.append("取得中に件数が変わりました。新しい質問が増えた可能性があります。先頭のページを取り直してください")
    ordered = [found[k] for k in sorted(found)]
    records = [r for r in ordered if r["question"]]
    course_valid, lecture = len(records), None
    if videos:
        if len(totals) > 1:
            raise ValueError("講義回を指定するときは、1つの講座の履歴だけを渡してください")
        mark_lecture(records, set(videos))
        match = Counter(r["lecture_match"] for r in records)
        lecture = {"video_ids": sorted(set(videos)), "course_valid_questions": course_valid,
                   "cited": match["cited"], "cited_other_only": match["other"], "no_citation": match["none"]}
        if records and not match["cited"]:
            warnings.append("この動画を引用した回答がありません。動画IDが正しいか確かめてください")
        if decisions is None:
            lecture["selected"] = False
            lecture["needs_decision"] = [r["id"] for r in records if r["lecture_match"] != "cited"]
            warnings.append("講義回の質問をまだ選んでいません。以下の件数は講座全体です。needs_decision を読んで判断し、--decisions で渡してください")
        else:
            records, excluded = choose_lecture(records, decisions)
            basis = Counter(r["lecture_basis"] for r in records)
            lecture.update(selected=True, by_citation=basis["citation"], by_content=basis["content"],
                           excluded_ids=excluded)
            if incomplete:
                warnings.append("講座の履歴を全件読めていないため、この講義回の質問をすべて集めたとは言えません")
    duplicates = sum(n - 1 for n in Counter((r["question"], r["course"]) for r in records).values())
    if duplicates:
        warnings.append("完全一致の重複候補を削除せず数えています。別の学生の質問の可能性があります")
    if any(not r["date"] for r in records):
        warnings.append("日付が不明の質問があります。日別集計から除外し、質問総数には含めています")
    if not records:
        warnings.append("有効質問0件：傾向や補足案を作る根拠がありません")
    feedback = Counter(r["feedback"] or "none" for r in records)
    stats = {
        "source": "get_chat_history", "complete": not incomplete, "incomplete_courses": incomplete,
        "input_records": len(found), "repeated_across_pages": repeated,
        "empty_questions": len(ordered) - course_valid, "valid_questions": len(records),
        "exact_duplicate_extra_rows": duplicates,
        "missing_dates": sum(not r["date"] for r in records),
        "by_date": dict(sorted(Counter(r["date"] for r in records if r["date"]).items())),
        "by_course": dict(Counter(r["course"] for r in records).most_common()),
        "by_feedback": {k: feedback[k] for k in ("good", "bad", "none")},
        "date_policy": f"UTC{utc_offset} の暦日。get_chat_analytics の日別件数はUTCの暦日",
        "warnings": warnings,
    }
    if lecture:
        stats["lecture"] = lecture
    return stats, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", type=Path, nargs="+", help="get_chat_historyの各ページを保存したJSON")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--utc-offset", default="+00:00", help="日別集計に使う時差。日本時間なら +09:00")
    parser.add_argument("--video", type=int, action="append", metavar="ID",
                        help="講義回の動画ID。1回が複数の動画に分かれていれば繰り返し指定")
    parser.add_argument("--decisions", type=Path,
                        help='引用のない質問などの判断。{"Q12": {"include": true, "reason": "理由"}}')
    args = parser.parse_args()
    try:
        if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
            raise ValueError("出力先が空ではありません。別のフォルダを指定してください")
        if args.decisions and not args.video:
            raise ValueError("--decisions は --video と一緒に使ってください")
        decisions = json.loads(args.decisions.read_text(encoding="utf-8-sig")) if args.decisions else None
        stats, records = profile([(p.name, *load_page(p)) for p in args.pages], args.utc_offset, args.video, decisions)
        args.out.mkdir(parents=True, exist_ok=True)
        for name, obj in (("profile.json", stats), ("questions.json", records)):
            (args.out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"読み込み失敗: {exc}\n")
    print(f"取得{stats['input_records']}件 / ページ間の重なり{stats['repeated_across_pages']}件 / "
          f"空質問{stats['empty_questions']}件 / 有効質問{stats['valid_questions']}件 / "
          f"全件取得: {'はい' if stats['complete'] else 'いいえ'}")
    lecture = stats.get("lecture")
    if lecture and lecture["selected"]:
        print(f"講義回の質問: {stats['valid_questions']}件（回答の引用から{lecture['by_citation']}件、"
              f"内容の判断から{lecture['by_content']}件）/ 講座全体{lecture['course_valid_questions']}件")
    elif lecture:
        print(f"この動画を引用: {lecture['cited']}件 / 別の動画だけを引用: {lecture['cited_other_only']}件 / "
              f"引用なし: {lecture['no_citation']}件")
    print(f"出力: {args.out / 'profile.json'}, {args.out / 'questions.json'}")
    for message in stats["warnings"]:
        print(f"注意: {message}")


if __name__ == "__main__":
    main()
