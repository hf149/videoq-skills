# videoq-skills

VideoQ MCPを使って講義動画・字幕・教材を活用するためのスキル集です。ChatGPT向けのスキルから追加していきます。

## スキル一覧

| スキル | 用途 | 配布ZIP | 使い方 |
|---|---|---|---|
| [videoq-review-quiz](skills/videoq-review-quiz/SKILL.md) | 講義字幕から学生用の復習問題HTML、先生用の解答・解説、要確認箇所一覧を作成 | [ChatGPT用ZIP](dist/videoq-review-quiz-chatgpt.zip) | [利用ガイド](docs/videoq-review-quiz.md) |

## はじめに

1. [VideoQ MCP導入ガイド](https://mprg-videoq-mcp.tail6b31a4.ts.net/setup)に従い、ChatGPTにVideoQ MCPを接続します。
2. 配布ZIPをダウンロードし、ChatGPTの「プラグイン」→「スキル」→「追加」→「コンピューターからアップロード」から登録します。
3. 新しいチャットでスキルとVideoQ MCPを選択し、利用ガイドの例を使って依頼します。

画面名や利用できるメニューは、アカウント・所属先の設定・サービスの更新によって異なります。

## リポジトリの構成

```text
skills/<スキル名>/  スキル本体（SKILL.md、プログラム、テンプレートなど）
docs/              各スキルの日本語の使い方
dist/              ChatGPTにアップロードするZIP
scripts/           配布ZIPを組み立てるプログラム
```

スキルを追加するときは `skills/<スキル名>/SKILL.md` と必要な補助ファイル、`docs/<スキル名>.md` を追加し、この一覧を更新してください。ZIPは次のコマンドで作成できます。Python 3の標準ライブラリだけで動きます。

```bash
python3 scripts/package.py videoq-review-quiz
```

講義の字幕、生成した問題、先生用の解答、認証情報はこのリポジトリに保存しないでください。

## 動作確認

[復習問題作成スキルの検証結果と確認範囲](docs/verification.md)を参照してください。
