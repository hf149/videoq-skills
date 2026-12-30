# videoq-skills

VideoQ MCPを使って講義動画・字幕・教材を活用するためのスキル集です。ChatGPT版とClaude版を用意しています。

## スキル一覧

| スキル | 用途 | ChatGPT版 | Claude版 |
|---|---|---|---|
| videoq-review-quiz | 講義字幕から学生用の復習問題HTML、先生用の解答・解説、要確認箇所一覧を作成 | [ZIP](dist/videoq-review-quiz-chatgpt.zip)・[使い方](docs/chatgpt.md) | [ZIP](dist/videoq-review-quiz-claude.zip)・[使い方](docs/claude.md) |
| videoq-question-trends | 指定した講義回の質問をVideoQの質問履歴からすべて集めて分類・集計し（講座全体や質問CSVも可）、根拠質問IDと具体例付きで授業の補足案を作成。字幕照合は任意 | [ZIP](dist/videoq-question-trends-chatgpt.zip)・[使い方](docs/question-trends-chatgpt.md) | [ZIP](dist/videoq-question-trends-claude.zip)・[使い方](docs/question-trends-claude.md) |
| videoq-learning-map | 講義テーマ・主要概念・キーワードの粒度を切り替え、知識グラフの各ノードから動画の該当場面を視聴。用語索引のデータがあれば用語の段も表示 | [ZIP](dist/videoq-learning-map-chatgpt.zip)・[使い方](docs/learning-map.md) | [ZIP](dist/videoq-learning-map-claude.zip)・[使い方](docs/learning-map.md) |
| videoq-term-index | 講義の用語を検索し、先生が説明している場面の動画を開ける用語索引HTMLを作成 | [ZIP](dist/videoq-term-index-chatgpt.zip)・[使い方](docs/term-index.md) | [ZIP](dist/videoq-term-index-claude.zip)・[使い方](docs/term-index.md) |
| videoq-question-shorts | 学生の質問ごとに、答えになる講義の場面を選び、縦型の画面で1問ずつ振り返れるショート動画の視聴ページを作成 | 未対応 | [ZIP](dist/videoq-question-shorts-claude.zip)・[使い方](docs/question-shorts.md) |

<a id="videoq-review-quiz"></a>

## 復習問題作成スキル（videoq-review-quiz）

講義字幕をもとに、学生が回答を入力・保存できる復習問題HTMLと、先生用の解答・解説を作成します。学生はヒント動画から該当場面を見直し、先生は要確認箇所の一覧で問題と解答を点検できます。

### ChatGPT版とClaude版の違い

| | ChatGPT版 | Claude版 |
|---|---|---|
| スキル本体 | [SKILL.md](skills/chatgpt/videoq-review-quiz/SKILL.md) | [SKILL.md](skills/claude/videoq-review-quiz/SKILL.md) |
| 対象 | ChatGPT | Claude Web・Claude Code |
| 作業の進め方 | 1講義ずつ処理し、HTMLと2つのZIPで受け渡し | Claude Codeはローカル作業・必要に応じ並行処理。Web版は1講義ずつ処理しZIPで受け渡し |
| 接続 | ChatGPTのVideoQ MCPプラグイン | Web版はコネクタ、Claude CodeはMCP設定 |
| 検証 | ChatGPTで問題生成・出力と、生成HTMLの操作を確認 | 形式・組み立て確認済み。Claude上での一連の実行は未検証 |

登録・認証・ファイル受け渡しの手順が違うため、スキルを分けています。問題データの形式、組み立てプログラム、HTMLテンプレートは両版で共通です。同じ環境に両方を登録する必要はありません。

<a id="videoq-question-trends"></a>

## 質問ログ分析スキル（videoq-question-trends）

講義回を指定すると、その回に関する質問をVideoQの質問履歴からすべて集め、よく出る質問の要約と次の授業に活かすことをまとめます。講座全体や質問ログCSVも分析できます。CSVは質問本文の列があれば分析できます。会話ログの場合は学生とAIの発言を区別し、日時・講義の列があれば対応する集計も行います。主テーマと質問の種類を分類し、先生向けレポートと分類CSVを作成します。VideoQ MCPは、補足候補を字幕と照合するときに使います。

[架空データと出力例](examples/question-trends/README.md)・[検証範囲](docs/question-trends-verification.md)。ChatGPT版は添付・ダウンロード、Claude版はWeb版の添付とClaude Codeのローカル作業に対応した手順です。ChatGPT版は実登録からサンプルCSVの分析・レポートと分類CSVのダウンロードまで確認済みです。Claude版の一連の分析実行は未検証です。

<a id="videoq-learning-map"></a>

## 講義の知識グラフ（videoq-learning-map）

VideoQ MCPで講義動画と字幕を参照し、科目全体で何をどの順番で学ぶかを示すHTMLを生成します。各行が1本の動画に対応し、実線の矢印で動画内の説明順、破線の矢印で講義をまたぐ知識のつながりをたどれます。キーワードを選ぶと、その説明が始まる時刻からVideoQで視聴できます。

全体図の「表示の粒度」では、科目を俯瞰する「講義テーマ」、動画内の話題を比べる「主要概念」、個別の場面を探す「キーワード」を選べます。粒度を変えると、親子関係に沿ってノードが展開・集約され、講義間の矢印もその粒度に合わせてまとまります。検索と全画面表示にも対応しています。

[用語索引作成スキル](docs/term-index.md)のデータを加えると、キーワードの下に「用語」の段が増えます。用語が講義の流れのどこで出てくるかを確かめられ、同じ用語が出てくるほかの講義も示します。

[ChatGPT版ZIP](dist/videoq-learning-map-chatgpt.zip) · [Claude版ZIP](dist/videoq-learning-map-claude.zip) · [依頼文の例と粒度の切り替え方](docs/learning-map.md)

<a id="videoq-term-index"></a>

## 用語索引作成スキル（videoq-term-index）

講義字幕とスライドから用語を選び、読み・英語・1文の説明と、説明している場面をまとめたHTMLを作成します。学生はひらがなや英語でも用語を検索でき、場面を選ぶとVideoQの動画がその時刻から小窓で開きます。複数の講義に出てくる用語は1項目にまとまり、五十音順・講義順の並べ替えと講義での絞り込みに対応しています。

[ChatGPT版ZIP](dist/videoq-term-index-chatgpt.zip) · [Claude版ZIP](dist/videoq-term-index-claude.zip) · [使い方と動作確認の範囲](docs/term-index.md)

<a id="videoq-question-shorts"></a>

## 質問ショート動画作成スキル（videoq-question-shorts）

学生の質問をまとめ、字幕から答えになる場面を選び、質問と要点を縦型の画面にまとめた視聴ページを作成します。講義動画はVideoQのサーバーから小窓で再生し、場面の終わりで自動で止まります。上下のスワイプで質問を次々に振り返れます。講義で答えていない質問は動画にせず、先生用の確認表に残します。動画ファイルは作らず、視聴にはVideoQへのログインが必要です。

[Claude版ZIP](dist/videoq-question-shorts-claude.zip) · [使い方と動作確認の範囲](docs/question-shorts.md)

## はじめに

1. 字幕や質問履歴を使う場合は、利用するAIにVideoQ公式MCP（`https://videoq.jp/api/mcp`）を接続します。手順は[ChatGPT](docs/chatgpt.md)・[Claude](docs/claude.md)の説明を参照してください。質問CSVだけの分析では接続は不要です。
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
examples/          架空の入力データと出力例
tests/             CSV読み込みなどのテスト
```

スキルを追加するときは `skills/<chatgptまたはclaude>/<スキル名>/SKILL.md` と必要な補助ファイル、利用ガイドを追加し、この一覧を更新してください。ZIPは次のコマンドで作成できます。Python 3の標準ライブラリだけで動きます。

```bash
python3 scripts/package.py chatgpt videoq-review-quiz
python3 scripts/package.py claude videoq-review-quiz
python3 scripts/package.py chatgpt videoq-question-trends
python3 scripts/package.py claude videoq-question-trends
python3 scripts/package.py chatgpt videoq-learning-map
python3 scripts/package.py claude videoq-learning-map
python3 scripts/package.py chatgpt videoq-term-index
python3 scripts/package.py claude videoq-term-index
python3 scripts/package.py claude videoq-question-shorts
```

実際の講義の字幕、生成した問題・用語索引、先生用の解答、学生の質問ログ・分析結果、認証情報はこのリポジトリに保存しないでください。`examples/` は架空データのみです。

## 動作確認

どのスキルも、**VideoQ公式MCPにつないだ動作は未確認です**。手順は2026年12月30日時点の公開されたツールの定義に合わせています。以下の確認結果は、研究室の教材用MCPまたはCSVを使ったときのものです。

[復習問題作成スキルの検証結果と確認範囲](docs/verification.md)を参照してください。

[質問ログ分析スキルの検証結果と確認範囲](docs/question-trends-verification.md)も参照してください。

知識グラフ作成スキルはChatGPTに登録し、VideoQ MCPから取得した実際の2講義の字幕でHTMLを生成しました。生成したHTMLをブラウザーで操作し、「講義テーマ」（2ノード・講義間の関係1本）→「主要概念」（4ノード・2本）→「キーワード」（8ノード・3本）と表示が切り替わり、「主要概念」に戻すと4ノード・2本に集約されることを確認しました。
