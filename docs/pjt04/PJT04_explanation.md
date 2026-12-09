# PJT04 説明資料（Slack監視App 精度向上と多言語対応）

提出用 PDF の原稿。数値は評価実行後に `evals/promptfoo/output/` の summarize 結果で更新する。

## ① 取り組んだ課題と重点

- 課題: PJT04（必須 M-1〜M-8）
- 重点: (1) Amazon Bedrock Nova Lite で経路 B を動かす (2) 多言語での誤検知を抑えつつ取りこぼし（再現率）を悪化させない
- 理由: 発注書は取りこぼし最優先。OpenAI 参考値は再現率 0.941 に対し誤検知 48 と多い。講座 AWS で反復できる Bedrock を本線にした

## ② ベースライン分析（言語別）

測定条件: DETECTION_MODE=bedrock / amazon.nova-lite-v1:0 / 配布 354 件 / プロンプトは judge_decision.txt 相当（改善前）

| 言語 | n | 取りこぼし | 誤検知 | 再現率 | 適合率 |
| --- | --- | --- | --- | --- | --- |
| 全体 | 354 | TBD | TBD | TBD | TBD |
| ja | 58 | TBD | TBD | TBD | TBD |
| en | 58 | TBD | TBD | TBD | TBD |
| zh | 58 | TBD | TBD | TBD | TBD |
| ar | 58 | TBD | TBD | TBD | TBD |
| fr | 58 | TBD | TBD | TBD | TBD |
| sw | 58 | TBD | TBD | TBD | TBD |

OpenAI 参考（発注書）: 取りこぼし 9 / 誤検知 48 / 再現率 0.941 / 適合率 0.750

分析メモ（評価後に追記）: 言語別の取りこぼし・誤検知の偏り、典型カテゴリ。

## ③ 改善した判定方式の設計

- 方式: 経路 B（warn/safe + 条文候補 JSON）。モデルは Nova Lite のまま、**判定プロンプト 1 系統のみ**改修
- ファイル: `lambda/app_inspect/services/data/prompts/judge_decision_bedrock.txt`
- 方針:
  - 多言語でも safe 条件を同強度で適用（ルール確認・公式リンク・個人連絡先のみ は safe）
  - 「勉強を口実にした出会い」や外部グループ招待は言語を問わず warn
  - データセット固有の例外ルールは増やさない（過学習回避）

## ④ ベースラインと改善版の比較

| 方式 | 取りこぼし | 誤検知 | 再現率 | 適合率 |
| --- | --- | --- | --- | --- |
| OpenAI 参考 | 9 | 48 | 0.941 | 0.750 |
| Bedrock ベースライン | TBD | TBD | TBD | TBD |
| Bedrock 改善版 | TBD | TBD | TBD | TBD |

目標根拠: 取りこぼし最優先のため、改善版の再現率 ≥ ベースライン。そのうえで誤検知減または言語間差の縮小を狙う。

## ⑤ 過学習を避ける工夫

- 配布 354 件を開発用/評価用に機械分割せず、**プロンプト一般化**で改善（場面 ID 固有の列挙をしない）
- 追加データ（O-1）は未実施。未知投稿への効きは一般ルールの明確化に依存
- 評価結果・データセット本文は Git に含めない

## ⑥ 残課題と本番取り込み案

- 講座 AWS SSO の継続利用と、推論プロファイル ID の環境差分吸収
- 条文選択（第2段）の精度改善（O-2）
- 安定性（同一投稿の複数回一致率）の計測
- 本番取り込み: `DETECTION_MODE=bedrock` と IAM（Bedrock Runtime）を CDK/Lambda 設定に追加。OpenAI 経路はフォールバックとして残す
