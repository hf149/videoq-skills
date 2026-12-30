# 復習問題作成スキルの使い方（Claude）

[Claude用ZIP](../dist/videoq-review-quiz-claude.zip)を使います。スキル名は `videoq-review-quiz` です。既存のClaude Code用スキルを基に、Claude Webでの接続・ファイル受け渡しの手順を追加しています。Claude上での一連の問題生成は今回未検証です。

> [!NOTE]
> 2026年12月30日に、手順をVideoQ公式MCP（`https://videoq.jp/api/mcp`）のツールに合わせました。公開されているツールの定義と照合したもので、**公式MCPにつないだ動作は未確認です**。公式MCPは再生リンクを返さないため、動画を小窓で開くアドレス（`playbackBase`）はVideoQの管理者に確認してください。

## Claude Webで使う

1. コネクタに名前「VideoQ MCP」、URL `https://videoq.jp/api/mcp` を登録し、本人のVideoQアカウントで認可します。権限は読み取り（`videoq.read`）だけで足ります。
2. Claudeの設定でコード実行・ファイル作成を有効にします。
3. 「プラグイン」→「追加」→アップロードからClaude用ZIPを登録します。「カスタマイズ」の画面が表示される場合は「Skills」→「＋」→スキル作成→アップロードを使います。
4. スキルを有効にし、新しいチャットでVideoQ MCPコネクタを有効にして、次の準備確認を依頼します。

> videoq-review-quizスキルを使って、準備だけ確認して。VideoQ MCPで参照できる講座一覧と、組み立てプログラムが使えるかを確認して。問題はまだ作らないで。

登録メニューや名称はアカウント・組織設定・更新で変わることがあります。[Claude公式のスキル登録手順](https://support.claude.com/en/articles/12512180-use-skills-in-claude)も参照してください。

講義を選んだら次のように依頼します。まず1講義で試してください。

> videoq-review-quizスキルを使い、「（講義名）」の復習問題を作って。科目名は「（科目名）」。VideoQ MCPで字幕を最初から最後まで読み、学生用HTML・先生用ZIP・作業データZIPを作成して。

続きのチャットには、前回の `作業データ.zip` を添付します。字幕が取得できなければ、コネクタと認証を確認します。

## Claude Codeで使う

### スキルを配置する

このリポジトリを取得して、Claude版フォルダを作業プロジェクトの `.claude/skills/` にコピーします。リポジトリのルートで、次を実行してください。

```bash
mkdir -p /path/to/project/.claude/skills
cp -R skills/claude/videoq-review-quiz /path/to/project/.claude/skills/
```

`/path/to/project` は実際の作業先に置き換えます。既に同名スキルがある場合は、変更内容を確認してから更新してください。個人用なら `~/.claude/skills/` に置く方法もあります。配置仕様は[Claude Code公式ドキュメント](https://code.claude.com/docs/en/skills)を参照してください。

### VideoQ MCPを接続する

作業プロジェクトのターミナルで設定します。

```bash
claude mcp add --transport http videoq https://videoq.jp/api/mcp
claude mcp login videoq
```

ブラウザで本人のVideoQアカウントを認可し、新しいClaude Codeセッションを開きます。接続済みなら追加を繰り返す必要はありません。詳細は[Claude Code公式のMCP設定](https://code.claude.com/docs/en/mcp)を参照してください。

### 実行する

```text
/videoq-review-quiz 「（講義名）」の復習問題を作って。科目名は「（科目名）」。
```

講義が未指定なら、スキルが取得する講座一覧から選びます。標準の出力先は作業プロジェクト下の `review-quiz/` です。複数講義を依頼し、サブエージェントが使える場合は並行処理できます。

修正後の再組み立ては、リポジトリから次のように実行できます。

```bash
python3 skills/claude/videoq-review-quiz/scripts/build.py /path/to/project/review-quiz
```

## 学生への配布と回答

- 学生に渡すのは `review-quiz.html` だけです。`teacher/`、先生用ZIP、作業データZIPには解答が入っています。
- HTMLはダウンロードして普段のブラウザで開きます。最初の考えを入力すると、ヒント・動画を使えます。
- 動画は開始時刻を指定した小窓で開きます。再生と区間末尾での停止は手動です。
- 回答はブラウザ内に保存されます。学生はTXTに保存してLMSなどへ提出します。
- 字幕だけでは図・式・板書・音声を照合できません。区分Aの要確認箇所と、学生アカウントでの視聴権限を先生が配布前に確認してください。

Pythonを使えない環境では、学生用問題と先生用解答を分けたMarkdownで受け取ります。その場合、組み立てプログラムによる点検は行われません。
