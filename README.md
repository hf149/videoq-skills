# videoq-skills

VideoQ MCPを使って講義動画・字幕・教材を活用するためのスキル集です。ChatGPT版とClaude版を用意しています。

## スキル一覧

| スキル | 用途 | ChatGPT版 | Claude版 |
|---|---|---|---|
| videoq-review-quiz | 講義字幕から学生用の復習問題HTML、先生用の解答・解説、要確認箇所一覧を作成 | [ZIP](dist/videoq-review-quiz-chatgpt.zip)・[使い方](docs/chatgpt.md) | [ZIP](dist/videoq-review-quiz-claude.zip)・[使い方](docs/claude.md) |

## どちらを使うか

| | ChatGPT版 | Claude版 |
|---|---|---|
| スキル本体 | [SKILL.md](skills/chatgpt/videoq-review-quiz/SKILL.md) | [SKILL.md](skills/claude/videoq-review-quiz/SKILL.md) |
| 対象 | ChatGPT | Claude Web・Claude Code |
| 作業の進め方 | 1講義ずつ処理し、HTMLと2つのZIPで受け渡し | Claude Codeはローカル作業・必要に応じ並行処理。Web版は1講義ずつ処理しZIPで受け渡し |
| 接続 | ChatGPTのVideoQ MCPプラグイン | Web版はコネクタ、Claude CodeはMCP設定 |
| 検証 | ChatGPTで問題生成・出力と、生成HTMLの操作を確認 | 形式・組み立て確認済み。Claude上での一連の実行は未検証 |

登録・認証・ファイル受け渡しの手順が違うため、スキルを分けています。問題データの形式、組み立てプログラム、HTMLテンプレートは両版で共通です。同じ環境に両方を登録する必要はありません。

## はじめに

1. [VideoQ MCP導入ガイド](https://mprg-videoq-mcp.tail6b31a4.ts.net/setup)に従い、利用するAIにVideoQ MCPを接続します。
2. 上の表から利用するAI向けのZIPと使い方を選び、スキルを登録します。GitHubのZIP表示ページではダウンロードボタンを使用します。
3. 新しいチャットで利用ガイドの例を使って依頼します。

画面名や利用できるメニューは、アカウント・所属先の設定・サービスの更新によって異なります。

## リポジトリの構成

```text
skills/chatgpt/<スキル名>/  ChatGPT版のスキル本体
skills/claude/<スキル名>/   Claude版のスキル本体
docs/              各スキルの日本語の使い方
dist/              各AIに登録するZIP
scripts/           配布ZIPを組み立てるプログラム
```

スキルを追加するときは `skills/<chatgptまたはclaude>/<スキル名>/SKILL.md` と必要な補助ファイル、利用ガイドを追加し、この一覧を更新してください。ZIPは次のコマンドで作成できます。Python 3の標準ライブラリだけで動きます。

```bash
python3 scripts/package.py chatgpt videoq-review-quiz
python3 scripts/package.py claude videoq-review-quiz
```

講義の字幕、生成した問題、先生用の解答、認証情報はこのリポジトリに保存しないでください。

## 動作確認

[復習問題作成スキルの検証結果と確認範囲](docs/verification.md)を参照してください。
