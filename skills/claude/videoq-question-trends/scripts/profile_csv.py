#!/usr/bin/env python3
"""質問CSVを読み取り、識別列を除いた作業用JSONと基礎集計を作る。"""
import argparse
import csv
import io
import json
import re
import unicodedata
from collections import Counter
from datetime import date, datetime
from pathlib import Path


ALIASES = {
    "question": ("question", "question_text", "query", "質問", "質問文", "質問内容"),
    "date": ("created_at", "timestamp", "datetime", "質問日時", "日時"),
    "course": ("course_id", "course", "講座ID", "講座名", "講義名"),
    "video": ("video_id", "video", "動画ID", "動画名"),
    "scene": ("scene_time", "video_time", "動画時刻", "再生時刻"),
    "role": ("role", "発言者種別"),
}


def normalize(value):
    return re.sub(r"[\s_-]+", "", unicodedata.normalize("NFKC", value)).casefold()


def decode_file(path, encoding):
    raw = path.read_bytes()
    for codec in ([encoding] if encoding else ["utf-8-sig", "cp932"]):
        try:
            text = raw.decode(codec)
        except UnicodeDecodeError:
            continue
        if "\x00" in text:
            raise ValueError("NUL文字があります。--encoding で文字コードを確認してください")
        return text, codec
    raise ValueError("文字コードを判定できません。--encoding で指定してください")


def select_column(headers, kind, requested):
    if requested == "-" and kind != "question":
        return None
    if requested:
        if requested not in headers:
            raise ValueError(f"{kind}: 指定列 {requested!r} がありません")
        return requested
    aliases = {normalize(a) for a in ALIASES[kind]}
    matches = [h for h in headers if normalize(h) in aliases]
    if len(matches) > 1:
        raise ValueError(f"{kind}: 候補が複数あります {matches}。--{kind}-col で指定してください")
    if not matches and kind == "question":
        raise ValueError("質問列が見つかりません。--question-col で指定してください")
    return matches[0] if matches else None


def parse_date(value):
    """年から始まる明確な日付のみ集計し、タイムゾーンは変換しない。"""
    if not value:
        return None
    match = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})(?:[ T](\d{1,2}:\d{2}(?::\d{2})?))?", value)
    try:
        if match:
            day = date(*map(int, match.group(1, 2, 3)))
            if match[4]:
                datetime(day.year, day.month, day.day, *map(int, match[4].split(":")))
            return day.isoformat()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return date.fromisoformat(value).isoformat()
        if re.match(r"^\d{4}-\d{2}-\d{2}[T ]", value):
            return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        pass
    return None


def profile(path, encoding=None, requested=None, include_roles=()):
    text, codec = decode_file(path, encoding)
    try:
        dialect = csv.Sniffer().sniff(text[:65536], delimiters=",\t;")
    except csv.Error:
        dialect = csv.excel_tab if "\t" in text.split("\n")[0] else csv.excel
    reader = csv.reader(io.StringIO(text, newline=""), dialect=dialect, strict=True)
    headers = next(reader, None)
    if not headers or any(not h.strip() for h in headers):
        raise ValueError("空のファイル、または空のヘッダーがあります")
    if len({normalize(h) for h in headers}) != len(headers):
        raise ValueError("重複するヘッダーがあります。元CSVを確認してください")
    columns = {k: select_column(headers, k, (requested or {}).get(k)) for k in ALIASES}
    if columns["role"] and not include_roles:
        raise ValueError("role列があります。--include-role で質問として数える役割を指定してください")
    if include_roles and not columns["role"]:
        raise ValueError("--include-role にはrole列が必要です")
    roles = {unicodedata.normalize("NFKC", r).strip().casefold() for r in include_roles}
    warnings = []
    if not columns["role"]:
        warnings.append("役割列なし：各行を質問候補として扱います。回答を含む会話ログでないことを確認してください")
    if not columns["date"]:
        warnings.append("日時列なし：期間・日別傾向は不明です")
    if not columns["course"]:
        warnings.append("講座列なし：講座別の比較はできません")
    records = []
    n_input = n_roles = n_empty = n_invalid_date = 0
    for values in reader:
        if not values:
            continue
        n_input += 1
        if len(values) != len(headers):
            raise ValueError(f"物理行{reader.line_num}: 列数がヘッダーと一致しません")
        row = dict(zip(headers, values))

        def get(kind):
            return row[columns[kind]].strip() if columns[kind] else ""

        if columns["role"] and unicodedata.normalize("NFKC", get("role")).casefold() not in roles:
            n_roles += 1
            continue
        question = get("question")
        if not question:
            n_empty += 1
            continue
        raw_date = get("date")
        day = parse_date(raw_date)
        if raw_date and day is None:
            n_invalid_date += 1
        records.append({
            "id": f"R{n_input:06d}", "source_record": n_input,
            "source_line_end": reader.line_num, "question": question,
            "date_raw": raw_date, "date": day, "course": get("course"),
            "video": get("video"), "scene_time": get("scene"),
        })
    counts = Counter((r["question"], r["course"], r["video"]) for r in records)
    duplicate_rows = sum(n - 1 for n in counts.values())
    if duplicate_rows:
        warnings.append("完全一致の重複候補を削除せず数えています。別の学生の質問の可能性があります")
    if n_invalid_date:
        warnings.append("解析できない日時があります。日別集計から除外し、質問総数には含めています")
    if any(not r["date"] for r in records):
        warnings.append("日付が不明の質問があります。日別件数の合計は有効質問数と一致しないことがあります")
    if not records:
        warnings.append("有効質問0件：傾向や補足案を作る根拠がありません")
    stats = {
        "encoding": codec, "delimiter": dialect.delimiter, "columns": columns,
        "included_roles": sorted(roles), "input_records": n_input,
        "excluded_roles": n_roles, "empty_questions": n_empty,
        "valid_questions": len(records), "exact_duplicate_extra_rows": duplicate_rows,
        "missing_dates": sum(not r["date_raw"] for r in records),
        "unparsed_dates": n_invalid_date,
        "missing_courses": sum(not r["course"] for r in records),
        "by_date": dict(sorted(Counter(r["date"] for r in records if r["date"]).items())),
        "by_course": dict(Counter(r["course"] or "(不明)" for r in records).most_common()),
        "date_policy": "記載のタイムゾーンの暦日。タイムゾーンの変換・推測はしない",
        "warnings": warnings,
    }
    return stats, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--encoding")
    for kind in ALIASES:
        parser.add_argument(f"--{kind}-col")
    parser.add_argument("--include-role", action="append", default=[])
    args = parser.parse_args()
    try:
        if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
            raise ValueError("出力先が空ではありません。別のフォルダを指定してください")
        csv.field_size_limit(5_000_000)
        stats, records = profile(args.csv, args.encoding,
                                 {k: getattr(args, f"{k}_col") for k in ALIASES}, args.include_role)
        args.out.mkdir(parents=True, exist_ok=True)
        for name, obj in (("profile.json", stats), ("questions.json", records)):
            (args.out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, LookupError, csv.Error) as exc:
        parser.exit(2, f"読み込み失敗: {exc}\n")
    print(f"入力{stats['input_records']}件 / 役割で除外{stats['excluded_roles']}件 / "
          f"空質問{stats['empty_questions']}件 / 有効質問{stats['valid_questions']}件")
    print(f"出力: {args.out / 'profile.json'}, {args.out / 'questions.json'}")
    for message in stats["warnings"]:
        print(f"注意: {message}")


if __name__ == "__main__":
    main()
