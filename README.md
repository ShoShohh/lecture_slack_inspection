## 最終課題での取り組み

AIE 2026 Autumn 最終課題 **PJT04（Slack監視App の精度向上と多言語対応）** 向けの変更です。

### 取り組んだ課題（必須のみ）

| ID | 内容 |
| --- | --- |
| M-1〜M-2 | 本リポジトリを fork。評価データはローカルのみ（commit しない） |
| M-3 | `DETECTION_MODE=bedrock`（Amazon Nova Lite・経路 B）を追加し、評価データでベースライン計測 |
| M-4〜M-5 | 多言語向け判定プロンプトを 1 系統改善（再現率を下げないことを優先）。`lambda/.../prompts/judge_decision_bedrock.txt` に反映 |
| M-6 | 既存 pytest を維持し、Bedrock 経路のユニットテストを追加（API 実呼びなし） |
| M-8 | 本節（実行手順・変更点・評価してほしい点） |

任意（O-1〜O-9）は未着手です。

### 判定方式の変更点

- 既存の OpenAI 方式（`decisions` / `luna` / `llm_score`）は残しています
- 追加: `DETECTION_MODE=bedrock`
  - Amazon Bedrock Runtime `converse` を OpenAI Chat Completions 風に薄く包む（`lambda/common/bedrock_chat.py`）
  - 経路 B 相当: 「警告すべきか」+ 条文候補を通常呼び出しで JSON 出力（Decisions API は使わない）
  - 既定モデル: `amazon.nova-lite-v1:0`（環境変数 `BEDROCK_MODEL_ID` で上書き可）
- 評価配線: `evals/promptfoo/harness.py` の `MODELS` / `get_client` / `PRICES`、`promptfooconfig.yml` の bedrock provider
- promptfoo の native 依存が使えない環境向けに `evals/promptfoo/run_bedrock_eval.py` も用意（同じ `ViolationDetector` / `summarize.py`）

### 評価の実行手順

前提: 第7回の講座 AWS に SSO ログイン済み（Bedrock Nova Lite が呼べること）。評価データセットは commit しません。

```bash
# 1) 依存
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pyyaml
export AWS_PROFILE=aie2026 AWS_REGION=ap-northeast-1

# 2) データセット（ローカルのみ。Google ドライブ配布の zip を展開）
cd evals/promptfoo
python load_dataset.py /path/to/pjt04_eval_dataset/eval_posts.jsonl

# 3) Bedrock 評価（promptfoo または run_bedrock_eval.py）
python run_bedrock_eval.py -o output/bedrock_baseline.json --workers 2
python summarize.py output/bedrock_baseline.json

# 改善プロンプト適用後は同じコマンドで output/bedrock_improved.json を取り、再集計
```

OpenAI 版の参考値（発注書記載）: 取りこぼし 9 / 誤検知 48 / 再現率 0.941 / 適合率 0.750。

### 追加した評価用データ

なし（配布の 354 件のみ。過学習を避けるため、このセットに合わせた例外ルールは増やしていません）。

### 特に評価してほしいポイント

1. Bedrock（Nova Lite）経路 B が既存 OpenAI 方式を壊さずに追加されていること
2. 多言語プロンプト改善が **再現率を下げずに** 誤検知または言語間差を改善していること
3. ユニットテストがモックのみで Bedrock 経路を固定していること

### 利用ライブラリ・ライセンス

本リポジトリは **Apache License 2.0**（`LICENSE`）です。主な依存: `boto3`（AWS）、`openai`、`requests`、`slack_sdk`、評価用に `promptfoo`（推奨）/ `PyYAML`。評価データセット本文は公開リポジトリに含めていません。

---

## ディレクトリ構成

```
lecture_slack_inspection/
├── .github/               # GitHub Actions ワークフロー
├── contracts/             # API仕様・スキーマ・テストデータ
│   ├── specs/             # Markdown仕様書
│   ├── schemas/           # JSONスキーマ
│   └── fixtures/          # テスト用JSONフィクスチャ
├── evals/                 # プロンプト評価（promptfoo）
│   └── promptfoo/         # 評価設定・テストケース
├── infra/                 # AWS CDK インフラ定義
│   ├── stacks/            # CDKスタック
│   └── tests/             # インフラテスト
├── lambda/                # Lambda アプリケーション
│   ├── app_alert/         # 警告通知（承認ボタン）
│   ├── app_batch/         # バッチ処理（定期スキャン）
│   ├── app_inspect/       # 投稿検査（Events API）
│   ├── app_oauth/         # OAuth認証
│   ├── app_remind/        # リマインダー通知
│   ├── common/            # 共通モジュール
│   └── Dockerfile         # Lambdaコンテナ定義
├── prompt_engineering/    # プロンプトエンジニアリング
├── tests/                 # テストコード
│   ├── conftest.py        # pytest設定
│   ├── unit/              # ユニットテスト
│   └── integration/       # 統合テスト
├── requirements.txt       # 共通依存
└── README.md              # 本ファイル
```

---

## Lambda アプリケーション一覧

| Lambda | 役割 | トリガー |
|--------|------|----------|
| `app_inspect` | 投稿検査・違反判定 | Slack Events API |
| `app_alert` | 警告通知（承認ボタン） | Slack Interactive |
| `app_remind` | リマインダー送信 | スケジュール |
| `app_batch` | 一括スキャン処理 | スケジュール |
| `app_oauth` | ワークスペース認証 | Slack OAuth |

---

## 詳細ディレクトリ

### `contracts/`
API仕様・スキーマ・テストデータを管理。

| ディレクトリ | 説明 |
|-------------|------|
| `specs/` | Markdown仕様書（Block Kit、Lambda入力） |
| `schemas/` | JSONスキーマ（データ検証） |
| `fixtures/` | テスト用JSONデータ |

### `evals/`
プロンプト評価・改善。

- `promptfoo/`: 評価設定とテストケース
- 評価対象: `lambda/app_inspect/services/data/prompts/`

### `infra/`
AWSインフラ（CDK）。

- `stacks/`: API Gateway、Lambda、IAM定義
- `tests/`: CDKユニットテスト

### `lambda/`
アプリケーションコード（Bot本体）。

#### `app_inspect/` - 投稿検査
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |
| `services/inspection_flow.py` | 検出フロー制御 |
| `services/violation_detector.py` | 違反検出 |
| `services/moderation.py` | モデレーション処理 |
| `services/violation_transition.py` | 状態遷移 |
| `components/slack_builder.py` | Slackメッセージ構築 |
| `components/slack_event_parser.py` | イベント解析 |

#### `app_alert/` - 警告通知
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |
| `services/actions.py` | ボタンアクション処理 |

#### `app_remind/` - リマインダー
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |
| `services/reminder.py` | リマインダーロジック |

#### `app_batch/` - バッチ処理
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |
| `services/scanner.py` | スキャンロジック |

#### `app_oauth/` - OAuth認証
| ファイル | 説明 |
|----------|------|
| `handler.py` | Lambdaエントリーポイント |

#### `common/` - 共通モジュール
| ファイル | 説明 |
|----------|------|
| `notion_client.py` | Notion APIクライアント |
| `slack_utils.py` | Slackユーティリティ |
| `template_manager.py` | テンプレート管理 |
| `secret_manager.py` | シークレット管理 |
| `observability.py` | ログ・メトリクス |
| `health.py` | ヘルスチェック |

### `tests/`
テストコード。

| ディレクトリ | 説明 |
|-------------|------|
| `conftest.py` | pytest設定・フィクスチャー |
| `unit/` | ユニットテスト |
| `integration/` | 連携テスト・契約検証 |

---

### プロンプト更新
- 本番: `lambda/app_inspect/services/data/prompts/`
- 評価: `evals/promptfoo/`

### テスト追加
- ユニット: `tests/unit/test_<app>.py`
- 統合: `tests/integration/`
- 契約: `tests/integration/test_a_to_b_flow_contract.py`

### ログ確認
- `lambda/common/observability.py`で構造化ログ
- CloudWatch Logsで参照