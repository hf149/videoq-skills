# 架空の質問ログを使った分析例

すべて説明用に作成した架空データです。実在の学生・質問・授業の評価ではありません。`student_id` の値もテスト用です。VideoQ MCPによる字幕照合は行っていません。

- [questions.csv](questions.csv)：AI回答・空質問・同文の質問・曖昧な日時を含む12レコード。
- [classification.csv](classification.csv)：有効質問10件を読んで意味で分類した例。AI回答・空質問を除外し、学生の識別列は含めていません。
- [report.md](report.md)：その分類を集計し、根拠ID付きで授業の補足案をまとめた例。

リポジトリのルートで基礎集計を再現できます。出力先は空のフォルダにしてください。

```bash
python3 skills/chatgpt/videoq-question-trends/scripts/profile_csv.py \
  examples/question-trends/questions.csv --include-role user --out work/question-trends-demo
```

Claude版では `chatgpt` を `claude` に置き換えます。プログラムが生成するのは読み込み結果と基礎集計までで、意味による分類と補足案はスキルを使うAIが全有効質問を読んで作成します。

期待値：入力12件、役割で除外1件、空質問1件、有効質問10件、完全一致の重複候補1件、日時を解釈できない有効質問1件。質問数を質問者数として扱わない例です。
