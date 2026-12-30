# ファイルの形式

```
作業フォルダ/
├── shorts.json             入力
├── question-shorts.html    build.py が作る(学生用)
└── teacher-check.md        build.py が作る(先生用)
```

## shorts.json

質問は架空、時刻は説明用の例。

```json
{
  "subject": "画像処理",
  "playbackBase": "https://(VideoQのホスト)/api/materials-playback/",
  "lectures": {
    "9-9": {"title": "05-01-二値化", "lastSubtitleSeconds": 2100.5}
  },
  "shorts": [
    {
      "question": "しきい値は、どうやって決めるのですか？",
      "point": "明るさの分布を見て、2つの山の間の値を選びます。",
      "lecture": "9-9",
      "start": "10:05",
      "end": "11:20.4",
      "questionIds": ["R000002", "R000007"],
      "reason": "分布の図を使って、決め方を順に話している"
    }
  ],
  "skipped": [
    {"question": "試験の範囲はどこですか", "questionIds": ["R000005"], "reason": "講義で扱っていない"}
  ]
}
```

| 項目 | 書き方 |
|---|---|
| `playbackBase` | 動画を再生するアドレスの前半。決め方は下の「再生のしくみ」 |
| `lectures` のキー | `<講座ID>-<動画ID>`。動画IDは `get_course_info` で確かめる(講座IDと違うことがある) |
| `lastSubtitleSeconds` | `overview_video` で分かる、最後の字幕の終了時刻(秒) |
| `question` | 書き直した質問。画面に出る |
| `point` | 要点。画面に出る。プレーンテキストで書き、数式はUnicodeにする |
| `start`・`end` | `"分:秒"` か `"時:分:秒"`。秒は小数も書ける |
| `questionIds` | 根拠の質問ID。1つの質問は1か所だけに入れる。先生用の表だけに出る |
| `reason` | 場面を選んだ理由、講義にない補足。先生用の表だけに出る |
| `skipped` | 動画にしなかった質問。なければ `[]` |

`shorts` の並び順が、動画の番号と見る順番になる。講義の順か、件数の多い順にする。

学生用の一覧には、質問・講義名・時刻と、2件以上のときだけ「同じ内容の質問 n件」が出る。

長すぎて画面に入らない文章や、範囲外の時刻などは `--check` で止まる。

## 再生のしくみ

公式MCPは再生リンクを返さないので、先生かVideoQの管理者に聞く。推測して作らない。ツールの結果に `playback_url` があるときは、その**ホスト名だけ**を取り、後に `/api/materials-playback/` を付ける。画面で開くのは `<playbackBase><講座ID>/<動画ID>?t=<秒>` の形だけで、videoq.jpの動画ページ（`/videos/<動画ID>`）の形には対応していない。講座IDと動画IDは接続先ごとに違うことがあるため、組み立てる前に1つ開き、同じ講義が映るか確かめる。自分で開けなければ、先生に1か所だけ試してもらう。アドレスが分からないときは、動画のリンクが働かないことを先に伝え、進め方を決めてもらう。

小窓では `<playbackBase><講座ID>/<動画ID>/stream?n=<番号>#t=<開始>,<終了>` を開く。動画だけのアドレスで、`#t=` の範囲の終わりで止まる。ログインしていないと何も映らないため、最初の確認と「VideoQにログインする」では、ログイン画面に進む `<playbackBase><講座ID>/<動画ID>?t=<秒>` を開く。
