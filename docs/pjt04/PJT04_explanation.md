# PJT04 説明資料
Slack監視App の精度向上と多言語対応（必須のみ）

リポジトリ: https://github.com/ShoShohh/lecture_slack_inspection （Public / Apache-2.0）

## ① 取り組んだ課題と重点

- 対象: 必須 M-1〜M-8（任意 O-1〜O-9 は未着手）
- 重点1: Amazon Bedrock（Nova Lite）で経路 B（warn/safe + 条文候補の JSON）を既存 OpenAI 方式を壊さず追加
- 重点2: 多言語向け判定プロンプトを1系統だけ改善し、取りこぼし（再現率）を悪化させない
- 理由: 発注書は取りこぼし最優先。OpenAI 参考値は再現率 0.941 に対し誤検知 48 と多い。講座 AWS で反復できる Bedrock を本線にした

## ② ベースライン分析（言語別）

測定条件: DETECTION_MODE=bedrock / amazon.nova-lite-v1:0 / 配布354件 / 改善前プロンプト（judge_decision.txt 相当）

| 言語 | 件数 | 取りこぼし | 誤検知 | 再現率 | 適合率 |
| --- | --- | --- | --- | --- | --- |
| 全体 | 354 | （測定後記入） | （測定後記入） | （測定後記入） | （測定後記入） |
| ja/en/zh/ar/fr/sw | 各58 | （測定後記入） | （測定後記入） | （測定後記入） | （測定後記入） |

OpenAI 参考（発注書・経路B）: 取りこぼし9 / 誤検知48 / 再現率0.941 / 適合率0.750

データセット構成からの事前観察（正解ラベルの偏り）:
- 警告153 / 非警告201。出会い目的（勉強の形）が警告側で最大（18件）
- 非警告側はルール確認・公式解答議論・自己紹介・個人連絡先などが厚い → 誤検知の温床になりやすい
- 6言語対訳が主なので、言語差は「基準の揺れ」として観測する

## ③ 改善した判定方式の設計

- モデルは Nova Lite のまま。変更は判定プロンプト1系統のみ
- ファイル: lambda/app_inspect/services/data/prompts/judge_decision_bedrock.txt
- 設計:
  1. 多言語でも safe 条件を同強度（ルール確認・公式リンク・個人連絡先のみは safe）
  2. 外部グループ招待・勉強を口実にした出会いは言語を問わず warn
  3. 場面ID固有の例外列挙はしない（過学習回避）

## ④ ベースラインと改善版の比較

| 方式 | 取りこぼし | 誤検知 | 再現率 | 適合率 |
| --- | --- | --- | --- | --- |
| OpenAI 参考 | 9 | 48 | 0.941 | 0.750 |
| Bedrock ベースライン | （測定後） | （測定後） | （測定後） | （測定後） |
| Bedrock 改善版 | （測定後） | （測定後） | （測定後） | （測定後） |

目標根拠: 取りこぼし最優先のため、改善版の再現率 ≥ ベースライン。その上で誤検知減または言語間差の縮小を狙う。
測定手順: docs/pjt04/run_eval_pipeline.sh（結果は commit しない）

## ⑤ 過学習を避ける工夫

- プロンプト一般化のみ。シナリオ固有フレーズの列挙なし
- 追加データ（O-1）は未実施
- 評価データ・結果 JSON は gitignore（公開repoに本文を載せない）

## ⑥ 残課題と本番取り込み案

- 講座 AWS SSO の継続と modelId / 推論プロファイル差分
- 条文選択（第2段）精度（O-2）
- 判定安定性の複数回測定
- 本番: DETECTION_MODE=bedrock と Bedrock Runtime IAM。OpenAI はフォールバックとして残す

## 実装の確認ポイント（コード）

- lambda/common/bedrock_chat.py: Converse を Chat Completions 風に包む
- ViolationDetector: detection_mode=bedrock → 経路B
- evals/promptfoo/harness.py / run_bedrock_eval.py / summarize.py
- テスト: pytest 178 passed（Bedrock はモック、API実呼びなし）
