# 質問ログ分析の使い方（Claude）

Claude WebとClaude Code向けの `videoq-question-trends` スキルです。質問CSVだけで、質問の傾向と授業で補う内容をまとめます。VideoQ MCPは任意で、補足候補を字幕と照合する際に使います。

## Claude Web

1. [Claude用ZIP](../dist/videoq-question-trends-claude.zip)をダウンロードします。
2. Claudeのスキル登録画面からZIPをアップロードし有効にします。コード実行・ファイル作成も有効にしてください。登録画面の詳細は[既存のClaude向けガイド](claude.md)を参照してください。
3. 新しいチャットに質問CSVを添付して、次のように依頼します。

> videoq-question-trendsスキルを使って、このCSVの質問傾向と授業で補足すべき点をまとめて。主テーマ別・質問の種類別に件数と割合を集計し、補足案には根拠となる質問IDと説明例を付けて。質問傾向レポートと分類結果CSVを作って。

質問日時・講座・動画内時刻などの列があれば活用できます。AIの回答もある会話ログなら、質問本文列と、学生の発言を区別する列・値を伝えてください。

> message列が本文、role列が発言者です。userの行だけを質問として扱ってください。

## Claude Code

リポジトリを取得してルートで実行します。作業先は実際のプロジェクトへ置き換えてください。同名スキルがある場合は内容を確認してから更新します。

```bash
mkdir -p /path/to/project/.claude/skills
cp -R skills/claude/videoq-question-trends /path/to/project/.claude/skills/
```

新しいClaude Codeセッションで依頼します。

```text
/videoq-question-trends /path/to/questions.csv を分析して、質問の傾向と授業で補足すべき点をまとめて。
```

手動で読み込み・基礎集計だけを確認する場合：

```bash
python3 skills/claude/videoq-question-trends/scripts/profile_csv.py /path/to/questions.csv \
  --out /path/to/work/question-trends
```

出力先は空のフォルダにしてください。`profile.json` は基礎集計、`questions.json` は分類前の作業データです。このプログラムだけでは意味による分類や補足案は作りません。Claudeが全有効質問を読んで、それらを作成します。

## VideoQの質問履歴を直接読む

CSVの代わりに、VideoQ公式MCPから質問履歴を読めます。

1. Claudeに、MCPサーバー `https://videoq.jp/api/mcp` を追加し、本人のVideoQアカウントで認可します。権限は読み取り（`videoq.read`）だけで足ります。
2. 新しい会話で、講座と講義回を指定して依頼します。講義回を書かなければ、講座全体を分析します。

> 「画像処理」の第3講に関する質問をすべて集めて分析し、質問の要約と次の授業に活かすことをまとめて。

- 読めるのは自分が所有する講座だけです。1回25件ずつ、全件を順に読みます。25件は1回に読める数で、分析できる数の上限ではありません。
- VideoQの質問履歴は講座単位でしか読めず、学生がどの講義を見て質問したかも記録されていません。そのため講座の全質問を読み、AIの回答がその講義の動画を引用した質問と、内容がその講義に関する質問を選びます。選んだ根拠と件数はレポートに書きます。
- 質問履歴には、質問した人のユーザー名とメールアドレスが含まれ、Claudeに渡ります。学生の情報をAIで扱ってよいか、所属先の決まりを先に確認してください。
- 件数や評価の集計だけなら、質問者の情報を含まない形で見られます。「集計だけ見せて」と依頼してください。
- 成果物には、質問者の情報を載せません。

## 任意の字幕照合

VideoQ MCPを接続している場合は「上位の補足候補を講義字幕と照合して、講義名と時刻も付けて」と依頼します。接続手順は[Claude向けVideoQガイド](claude.md)を参照してください。未接続ならCSVのみの分析を完了し、字幕照合未実施と記載します。

## 入力・出力の注意

- 必須列は質問本文だけ。日時・講義・動画・role列は任意です。UTF-8・UTF-8 BOM・CP932に対応します。
- 氏名・学籍番号・メールは不要です。本文への個人情報の書き込みにも注意してください。
- 出力は `質問傾向レポート.md` と `分類結果.csv`。Web版ではダウンロード、Claude Codeでは保存先が案内されます。
- 質問件数と学生数・理解度を混同しません。重複候補は既定では残して数えます。
- 元CSVと作業用JSONを共有用ファイルへ混ぜません。

[架空データでの例](../examples/question-trends/README.md)と[検証範囲](question-trends-verification.md)も参照してください。
