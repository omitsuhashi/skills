# uv の設定例

### 最小 `pyproject.toml` のイメージ

`uv add --dev ...` を使えば自動で更新されますが、完成形のイメージは次です。

```toml
[project]
name = "example"
version = "0.1.0"

[dependency-groups]
dev = [
  "ruff",
  "pytest",
  "pre-commit",
  # "mypy",
  # "poethepoet",
]

[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

`requires-python` も必須ではありません。公開パッケージにする、対応バージョンを明示したい、といった要件があるときだけ追加します。

### 最小 `.pre-commit-config.yaml`

コミットを遅くしすぎないため、最初は `ruff` だけを hook に載せます。

標準の `pre-commit` 挙動でよい場合、つまり自動修正が入ったら commit を止めて人間が確認し、再度 `git add` する運用なら次を使います。

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: vX.Y.Z
    hooks:
      - id: ruff-check
        args: [--fix]
        types_or: [python, pyi]
      - id: ruff-format
        types_or: [python, pyi]
```

`rev` は固定値ではなく、その時点の最新安定版へ更新してください。導入後も `pre-commit autoupdate` で追従します。
