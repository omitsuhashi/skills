# 設定例

## scripts

scripts は導入したツールに合わせて統合する。次は完成形の一例であり、依存関係や既存 scripts を置き換えるための全 manifest ではない。

```json
{
  "private": true,
  "type": "module",
  "scripts": {
    "check": "biome check .",
    "fix": "biome check --write .",
    "typecheck": "tsc --noEmit",
    "test": "vitest run"
  }
}
```

### 型チェックと実行環境

Node.js で TypeScript を直接実行する場合の最小例:

```json
{
  "compilerOptions": {
    "target": "ESNext",
    "lib": ["ESNext"],
    "module": "NodeNext",
    "types": ["node"],
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noEmit": true,
    "rewriteRelativeImportExtensions": true,
    "erasableSyntaxOnly": true,
    "verbatimModuleSyntax": true
  },
  "include": ["src", "tests"]
}
```

## Lefthook

新規に Lefthook を使う場合は、postinstall による自動 hook 書込みを無効に記録し、設定後に明示的に導入する。次のコマンドは `pnpm-workspace.yaml` の `allowBuilds` に `lefthook: false` を保存するため、そのファイルも Git 管理する。

```bash
pnpm add --save-dev --save-exact --allow-build='!lefthook' lefthook@latest
```

最小 `lefthook.yml`:

```yaml
pre-commit:
  commands:
    biome:
      run: pnpm exec biome check --no-errors-on-unmatched --files-ignore-unknown=true {staged_files}
```

```bash
pnpm exec lefthook install
```

標準構成は検査だけを行う。修正は `pnpm run fix` で実施し、差分を確認して再度 stage する。自動再ステージは依頼された場合にだけ検討する。pnpm で依存を追加しただけでは hook の有効化は保証されないため、導入後や clone 後に実際の hook を確認する。
