# 配置と依存関係の記述例

見積を画面で試算し、確定した見積を定期的に出力するシステムを例にする。以下のパスはすべて構成案。アプリと定期処理は同じ計算規則を使い、別々に起動できる。

## どこに何を置くか

```text
applications/                   # 利用者が起動するアプリごとに分ける
  estimator/
    form.ts                     # 画面入力を数量と単価に変換し、計算結果を表示する
workflows/                      # 独立して実行する処理ごとに分ける
  export-quotes/
    main.ts                     # 起動時に出力先を選び、書き込み関数を渡す
    export.ts                   # 見積ごとに金額を計算し、出力行を作る
modules/                        # 複数の利用元が使う業務機能ごとに分ける
  pricing/
    total.ts                    # 公開関数 calculateTotal で割引後の合計を返す
    discount.ts                 # 数量別の割引率を決める内部規則
    total.test.ts               # 割引が変わる境界値を公開関数から検証する
adapters/                       # 外部との入出力方式ごとに分ける
  csv/
    writer.ts                   # 公開関数 writeRows で行をCSVに変換して保存する
```

画面だけの表示形式は `form.ts`、出力する列の選択は `export.ts`、CSVの引用符処理は `writer.ts` に置く。割引率は画面と出力の両方で一致させるため、計算側だけが決める。

## どこからどこを参照できるか

表はこの例のフォルダをまたぐ直接のソース依存をすべて示す。左から右へ参照し、記載のない経路は許可しない。

| 依存元 | 依存先と公開窓口 | 用途 |
| --- | --- | --- |
| `applications/estimator/` の `form.ts` | `modules/pricing/total.ts` の `calculateTotal` | 画面での試算 |
| `workflows/export-quotes/` の `export.ts` | `modules/pricing/total.ts` の `calculateTotal` | 出力用の金額計算 |
| `workflows/export-quotes/` の `main.ts` | `adapters/csv/writer.ts` の `writeRows` | 出力先の組み立て |
| `modules/pricing/` | なし | 計算規則を利用元から独立させる |
| `adapters/csv/` | なし | 行の値だけを受け取る |

画面と定期処理は互いを参照しない。どちらからも `discount.ts` の直接参照は禁止する。計算側では `total.ts` が `discount.ts` を参照する。

## 定期出力でファイルがどうつながるか

- 起動時に `main.ts` が `export.ts` の出力処理へ見積一覧と `writeRows` を渡す。
- `export.ts` は数量と単価を `calculateTotal` に渡し、返った金額を含む行を作る。受け取った関数を呼んで行を保存する。
- 実行時には `export.ts` から書き込みが起きる。ソース上で `writer.ts` を直接参照するのは `main.ts` だけで、`export.ts` は行を受け取る関数の型を定める。

## 構成が変わる場合

画面だけで試算する小さなアプリなら、計算を `applications/estimator/pricing/` に置ける。独立した出力処理や共有する利用元がなければ、そのための最上位フォルダは作らない。逆に、出力処理を画面からも実行するなら、画面が使える公開操作を定め、起動ファイルへの直接依存を避ける。新しい参照を依存表と境界検査に反映する。
