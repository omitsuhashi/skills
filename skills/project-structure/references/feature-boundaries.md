# 配置と依存関係の記述例

見積アプリと定期出力を別々に起動する構成案。見積の試算・確定・参照は同じ業務に属する。出力側は見積を変更できない。画面だけで試算するなら、計算処理を画面のアプリ内に置くだけでもよい。

## どこに何を置くか

```text
applications/
  estimator/
    main.ts                # 見積の保存先を接続し、画面に試算・確定操作を渡す
    form.ts                # 入力を変換し、試算結果や確定結果を表示する
modules/
  quotes/
    estimate.ts            # 公開操作 estimate が現在の条件で試算する
    pricing.ts             # 単価・数量・割引から金額を決める内部規則
    confirm.ts             # 公開操作 confirm が条件の版を確認し、見積を確定する
    read.ts                # 公開操作 readConfirmed が指定版の確定記録を返す
    store.ts               # 見積側が定める一括保存と確定記録の読取契約
    quotes.test.ts         # 条件変更、保存失敗、確定の再試行を検証する
workflows/
  export-quotes/
    main.ts                # 確定記録の参照と出力先を組み立てる
    export.ts              # 対象IDと版から記録を取得し、出力項目と書込契約を定める
    export.test.ts         # 確定額の維持、記録欠落、出力の再試行を検証する
adapters/
  sqlite/
    quotes.ts              # 見積の保存・読取契約を実装する
  csv/
    writer.ts              # 行をCSVへ変換し、完成したファイルを一括で置き換える
```

## 見積の規則と操作が増えた場合

上の小さい `quotes/` では試算と確定を一緒に検証できる。承認と再試算が加わり、割引と承認限度額の両方を複数の操作で使うとする。`pricing/`・`approval/`・`workflow/` を横に並べると、承認をやり直す条件と再申請の手順の置き先が重なる。規則と手順を別々に変更できるよう、次の案を比較する。

| 変更 | 見積機能内の置き先 | 検証 |
| --- | --- | --- |
| 割引後の金額が限度額を超えたら再承認を求める | `domain/approval.ts` が金額と限度額から判定する | `tests/domain/approval.test.ts` で境界値を確認する |
| 確定前に版を確認し、必要なら再申請に戻す | `application/confirm.ts` が判定結果から次の操作を選ぶ | `tests/application/confirm.test.ts` で確定の停止を確認する |
| 保存失敗後に同じ版で再試行する | `application/store.ts` の契約を既存の SQLite 側が実装する | `tests/integration/confirm.test.ts` で二重確定がないことを確認する |

既存の見積参照と同じ保存契約を使えるか比較する。確定側が SQLite の生成関数から戻り値の型を得ていたら、型だけでも依存が逆向きになる。確定側に必要な操作を定義し、保存実装の型を参照すると検査が失敗することを確かめる。

## 既存の見積アプリを再設計する場合

上の目標案を、画面と定期出力がそれぞれ割引を計算している現行構成と比べる。試算は最新の条件を使い、定期出力は確定時の金額を守る。この違いから次のように判断する。

| 現行の配置 | 判断と目標の配置 | 理由 |
| --- | --- | --- |
| `applications/estimator/form.ts` 内の入力変換と割引計算 | 分割。変換は画面に残し、計算は `modules/quotes/pricing.ts` に移す | 割引規則を画面なしで検証でき、変更先が一つに決まる |
| `workflows/export-quotes/export.ts` 内の再計算 | 再計算を廃止し、`modules/quotes/read.ts` から確定額を受け取る | 現在の割引率が変わっても、確定済みの出力は変わらない |
| `workflows/export-quotes/main.ts` | 維持。参照操作をここで接続する | 定期実行は画面と独立して起動し、既存の起動パスを利用する |

現行の再計算が確定時の条件を使い、記録済みの金額と同じ結果を返すことを移行前に確認する。金額が変わる場合は仕様差として切り分ける。

## どこからどこを参照できるか

左から右へ直接参照する。例のフォルダ間で許可するソース依存は以下に限る。型だけの参照も含む。

| 依存元 | 参照先 | 用途 |
| --- | --- | --- |
| `applications/estimator/main.ts` | `modules/quotes/estimate.ts`、`modules/quotes/confirm.ts` | 試算・確定操作を画面に渡す |
| `applications/estimator/main.ts` | `adapters/sqlite/quotes.ts` | 保存実装を生成し確定操作に渡す |
| `workflows/export-quotes/main.ts` | `modules/quotes/read.ts`、`adapters/sqlite/quotes.ts` | 読取専用の実装を接続し、確定記録の参照操作を渡す |
| `workflows/export-quotes/main.ts` | `adapters/csv/writer.ts` | 書き込み関数を渡す |
| `adapters/sqlite/quotes.ts` | `modules/quotes/store.ts` | 保存・読取の型を実装する |
| `adapters/csv/writer.ts` | `workflows/export-quotes/export.ts` | 出力側の書込契約を型として参照する |
| `modules/quotes/` | なし | 業務規則を画面・定期処理・保存方式から独立させる |

画面と定期処理は互いを参照しない。`pricing.ts` は見積内部に閉じる。`store.ts` は保存実装向けの契約であり、出力処理が見積テーブルを直接読むことはできない。

## 操作と保証をたどる

- **試算と確定** — `form.ts` は数量・単価を試算操作に渡し、金額と条件の版を表示する。確定時に版が変わっていたら `confirm.ts` は再試算を求める。見積一件を集約とし、明細・適用条件・合計・確定状態を一つのトランザクションで記録する。同じ見積IDと版の重複確定は同一内容なら既存結果を返し、内容が違えば競合とする。
- **定期出力** — `export.ts` は注入された参照操作に見積IDと版を渡し、記録済みの金額を使う。書き込み時は `export.ts` が注入された関数を呼ぶ。書込契約の型参照は逆向きで、CSV側が出力側の型に従う。
- **失敗と再開** — 記録が欠けていれば出力を止める。保存済みの見積は変更しない。CSV書込みに失敗したら未完成のファイルを公開せず、同じ対象一覧と出力IDで再実行し、同じファイルを置き換える。

検証例として、1,000円を10%引きで確定した後、割引率を20%に変更する。新しい試算は800円、確定済みの出力は再試行後も900円で一件だけとなる。SQLiteの一括保存は一時DBで途中失敗を起こし、明細だけが残らないことも確認する。
