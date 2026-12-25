# claude-master

ClaudeCodeを利用するための設定ファイルを管理するリポジトリです。

## 概要

このリポジトリには、ClaudeCodeで使用する以下のファイルが含まれています：

- **MCP設定ファイル**: MCPサーバーの接続設定
- **CLAUDE.mdサンプル**: ホームディレクトリ用などのコンテキスト定義
- **AGENTS.mdサンプル**: プロジェクト直下に置く規約の雛形
- **Agent Skills**: カスタムスキルの拡張

## 必要なツールのインストール

macOS（Homebrew使用）での環境構築手順：

```bash
# uvのインストール（MCP サーバー実行に必要）
brew install uv

# Node.jsのインストール（npx使用に必要）
brew install node
```

## CLAUDE.mdの設定

ClaudeCodeのコンテキストを定義するため、`CLAUDE_MD/`配下のサンプル（CLAUDE.md と、それと組で使う雛形）を配置します。ホームディレクトリ用・プロジェクト用など、用途の異なるサンプルが今後追加される可能性があります。

### 配置方法

配置先はサンプルの用途（ホームディレクトリ用かプロジェクト用か）によって異なります。シンボリックリンクまたはコピーで配置し、どちらを使うかも用途に応じてユーザーが判断してください（例: 複数環境で内容を同期したい場合はシンボリックリンク、配置先ごとに内容を個別にカスタマイズしたい場合はコピー）。

```bash
# 例: basic_CLAUDE.md（ホームディレクトリ用）をシンボリックリンクで配置
ln -sf <claude-master>/CLAUDE_MD/basic_CLAUDE.md ~/.claude/CLAUDE.md

# 例: プロジェクト用サンプルをコピーでプロジェクトルートに配置
cp <claude-master>/CLAUDE_MD/<sample>.md <your-project>/CLAUDE.md

# 例: superpowers 用の組（CLAUDE.md と PROJECT.md）をコピーで配置
cp <claude-master>/CLAUDE_MD/superpowers_CLAUDE.md <your-project>/CLAUDE.md
cp <claude-master>/CLAUDE_MD/superpowers_PROJECT.md <your-project>/PROJECT.md
```

### 含まれるサンプル

- `basic_CLAUDE.md`: ホームディレクトリ用（`~/.claude/CLAUDE.md`）の基本的なコンテキストテンプレート
- `superpowers_CLAUDE.md`: superpowers プラグインを使うプロジェクト用の CLAUDE.md テンプレート。`basic_CLAUDE.md` が無い環境（devcontainer など）でも単独で成り立ち、書き換えずにそのまま使える。プロジェクトルートに `CLAUDE.md` としてコピーする
- `superpowers_PROJECT.md`: `superpowers_CLAUDE.md` と組で使う `PROJECT.md` の雛形。セッションを切り替えても、永続されていないこと（サブプロジェクトと plan の状態・次にやること・持ち越し）が失われないようにする置き場で、AI が編集する前提のため `<...>` と編集の指針のコメントを含む。プロジェクトルートに `PROJECT.md` としてコピーする

## AGENTS.mdの設定

`AGENTS_MD/`配下のサンプルを、各プロジェクトの直下に`AGENTS.md`としてコピーして使います。

```bash
# ドキュメントの規約を含まない場合
cp <claude-master>/AGENTS_MD/basic_AGENTS.md <your-project>/AGENTS.md

# ドキュメントの規約を含む場合（document-policyスキルも一緒に配置する）
cp <claude-master>/AGENTS_MD/basic-with-document-policy_AGENTS.md <your-project>/AGENTS.md
mkdir -p <your-project>/.claude/skills/
cp -R <claude-master>/skills/document-policy <your-project>/.claude/skills/document-policy
```

- `basic_AGENTS.md`: プロジェクト用の基本的な規約。コミュニケーション・コーディング・テスト・git・`tmp/`の扱いを定める
- `basic-with-document-policy_AGENTS.md`: `basic_AGENTS.md`の内容に、ドキュメントの置き場と責務、変更時の追従、ADRを書く基準を加えたもの。ドキュメントの書き方のルールは`document-policy`スキルにある

共通の部分は2つのファイルで同じ内容なので、直すときは両方を直してください。どちらも先頭に、プロジェクト概要の雛形がコメントで入っています。

ClaudeCodeは、プロジェクトのディレクトリかその上の階層に`CLAUDE.md`か`CLAUDE.local.md`があると、既定では`AGENTS.md`を読みません（`~/.claude/CLAUDE.md`は影響しません）。既存の`CLAUDE.md`があるプロジェクトでは、内容を`AGENTS.md`に移してから`CLAUDE.md`を削除してください。v2.1.277以降が必要です。

## MCP設定

MCPサーバーへの接続設定です。配置方法（プロジェクトスコープ/ユーザースコープ）、含まれるサーバー一覧、Context7のAPIキー設定などの詳細は[mcp/README.md](mcp/README.md)を参照してください。

## Agent Skillsの設定

カスタムスキルを追加してClaudeCodeの機能を拡張します。スキルはオープン標準（[Agent Skills](https://agentskills.io/)）の形式なので、同じ`SKILL.md`がGitHub Copilot（VS Code、Copilot CLI、cloud agentなど）でも使えます。

### 配置方法

スキルのディレクトリをシンボリックリンクまたはコピーで配置します。どちらを使うかは用途に応じてユーザーが判断してください。

| 種類 | 配置先 | 読み込まれるツール |
|---|---|---|
| プロジェクト用 | `<your-project>/.claude/skills/` | ClaudeCode、GitHub Copilot |
| プロジェクト用 | `<your-project>/.github/skills/` | GitHub Copilot |
| 個人用（全プロジェクト共通） | `~/.claude/skills/` | ClaudeCode、GitHub Copilot |
| 個人用（全プロジェクト共通） | `~/.copilot/skills/` | GitHub Copilot |

`.claude/skills/`に置けば、ClaudeCodeとGitHub Copilotの両方に反映されます。ClaudeCodeでは使わない場合に限り、Copilot専用の`.github/skills/`や`~/.copilot/skills/`も使えます。

```bash
# .claude/skills/ディレクトリが存在しない場合は作成
mkdir -p <your-project>/.claude/skills/

# シンボリックリンクの場合
ln -sf <claude-master>/skills/mermaid-aws-diagram <your-project>/.claude/skills/mermaid-aws-diagram

# コピーの場合
cp -R <claude-master>/skills/mermaid-aws-diagram <your-project>/.claude/skills/mermaid-aws-diagram
```

- 配置先のディレクトリ名は、`SKILL.md`の`name`と同じにしてください。Copilotは一致しないスキルを、エラーを出さずに読み込みません。
- GitHub Copilotがシンボリックリンクを辿るかは、公式ドキュメントに記載がありません。読み込まれない場合はコピーを使ってください。

### 使い方

- **自動**: 依頼内容が`SKILL.md`の`description`に合うと、自動で読み込まれます。
- **手動**: チャットで`/スキル名`と入力します。続けて指示も書けます（例: `/safe-git-commit`）。VS Codeでは`/`だけで一覧が出ます。

詳細は公式ドキュメント（[GitHub Docs](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)、[VS Code](https://code.visualstudio.com/docs/copilot/customization/agent-skills)）を参照してください。

### 含まれるスキル

- `document-policy`: ドキュメントを置き場ごとの責務に沿って書く・整理するスキル。設計書に経緯や比較を混ぜず、ADR・使い方・開発手順に書き分ける
- `mermaid-aws-diagram`: Mermaid形式でAWS構成図を生成するスキル
- `pre-push-secret-scan`: git push前に未公開コミットの差分、マージ時の変更、メッセージ、作成者・コミッターのメールアドレスを検査するスキル。複数リモートでは `--base public/main` のように公開先の比較基準を指定できます。初回公開時は `--all-history` でHEADから辿れる全履歴を検査できます。回帰テストは `python3 -B -m unittest discover -s skills/pre-push-secret-scan/tests` で実行できます。
- `safe-git-commit`: 個別ファイル指定または`git add -u`のみ許可する等、安全なgit staging/commitワークフローを提供するスキル
- **[usage-guard](skills/usage-guard/SKILL.md)**（Claude Code専用、Python 3.8以上、macOS/Linux）を対象プロジェクトの `.claude/skills/usage-guard/` に配置し、`/usage-guard リファクタリングして` または「5時間制限前に止めて」と依頼します。`/usage-guard off` は`watch` を止めてキャッシュを削除します。
  - ローカル対話セッションで、ログイン済みの `claude -p "/usage"` の英語出力（Claude Code 2.1.354 で確認）を開始時と以降60秒ごとに確認します。取得できない場合は作業を保留します。既定では5時間枠が90%以上、または週間枠（全モデル）が96%以上でバックグラウンド監視が正常終了し、親に新規着手を止め、進行中の作業を最寄りの安全な区切りで終えるよう促します。中断やセッション切り替えを指示すると、残作業があっても指定した区切りで Claude が `TaskStop` を使って `watch` を止めます。依頼完了時や、返答待ちで作業を進められないときも `watch` を止めます。停止し忘れに備え、監視は1回につき最長12時間です。時間満了後も作業中の場合や、同じ会話で次の作業を始める前に、同じ閾値で利用率を再確認して監視を再開します。取得時刻、両枠の使用率、適用中の閾値を `~/.cache/usage-guard/usage.json` に保存し、単一セッションでの利用を想定しています。通知の処理までに時間がかかる場合があります。
  - スキル呼び出し後は同じ会話で `PreToolUse(Agent)` が起動前に使用率を確認し、両枠のうち厳しい方を採用します。通常は最大3並列。5時間枠は70%以上で2、80%以上で1、週間枠は90%以上で2、93%以上で1です。いずれかが引き継ぎ条件に達すると新規委任を拒否します。フックは保存値だけを参照し、ファイルがなければ何もしません。同じ会話で「再開して」と伝えると両枠を取得し直し、どちらも引き継ぎ条件を下回れば再開します。既存の作業は強制終了しません。
  - 利用枠の逼迫で作業を見送るか切り上げるとき、未完了の作業を別のセッションに移すとき、または引き継ぎを依頼されたときは、ユーザー指定、プロジェクトの引き継ぎ規約の順に保存先を選びます。どちらもなければプロジェクト直下の `.handoff.md` を全文上書きします。指定の書式に収まらない再開情報は、明示的な禁止がなければ、指定先への参照と不足分だけを別途 `.handoff.md` に残せます。次の会話では実際の保存先を示してください（例「.handoff.mdに従って」）。次回の監視が不要と指定されない限り、引き継ぎ書に `usage-guard` の起動指示と変更した閾値を残します。ファイル名だけでは起動しません。
  - 閾値は `/usage-guard 5時間枠85%で、週間枠95%で引き継いで` のように指定できます。手動なら `check` と `watch` の両方に `--hours-stop 85 --week-stop 95` を付けます。すべて指定値以上で発動し、未指定の項目は既定値になります。全項目は `python3 skills/usage-guard/scripts/check_usage.py --help` で確認できます。
  - [ADR 001  バックグラウンドタスクの完了通知を採用した理由](adr/001_usage_guard_background_monitoring.md)

## utilsディレクトリ

ClaudeCodeの利用状況を調べる・作業を補助するスクリプト群です。各スクリプトの使い方は[utils/README.md](utils/README.md)を参照してください。

## ディレクトリ構成

```
claude-master/
├── CLAUDE.md           # このリポジトリ自体の規約
├── adr/                # 設計判断の記録
├── AGENTS_MD/          # AGENTS.mdのサンプル
│   ├── basic_AGENTS.md
│   └── basic-with-document-policy_AGENTS.md
├── CLAUDE_MD/          # CLAUDE.mdのサンプルと、組で使う雛形
│   ├── basic_CLAUDE.md
│   ├── superpowers_CLAUDE.md
│   └── superpowers_PROJECT.md
├── mcp/                # MCP設定ファイル
│   ├── README.md
│   └── all.mcp.json
├── skills/             # Agent Skills
│   ├── document-policy/
│   ├── mermaid-aws-diagram/
│   ├── pre-push-secret-scan/
│   ├── safe-git-commit/
│   └── usage-guard/
├── utils/              # 補助スクリプト
│   ├── README.md
│   └── bin/
│       ├── cc_dir_usage.sh
│       ├── cc_history2md.py
│       ├── cc_times.py
│       └── commit_by_claude.sh
└── tmp/               # 一時ファイル置き場（.gitignoreで除外）
```

## 使い方

設定完了後、ClaudeCodeを起動すれば自動的にMCPサーバーとスキルが読み込まれます。

```bash
claude
```
