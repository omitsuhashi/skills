"""Preview or install the skill in a repository without replacing local edits."""
import argparse
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
DEST = Path(".agents/skills/one-issue-one-pr")
FILES = ("SKILL.md", "scripts/check.py", "scripts/setup.py", "assets/one-issue-one-pr.yml")
START = "<!-- one-issue-one-pr:start -->"
END = "<!-- one-issue-one-pr:end -->"
BLOCK = f"""{START}
### 1 Issue・1 PR の確認手順

Issue の起票・実装への着手・PR の作成や更新・マージの前に [one-issue-one-pr]({DEST.as_posix()}/SKILL.md) を参照する。
着手前に1本で完了できる Issue を1件選ぶか起票し、大きければ分割する。PR 本文の先頭行は `Closes #番号` とし、各完了条件の根拠を示す。関連 Issue を列挙しない。作成・更新後とマージ前に、予定した未完了 Issue 1件だけが閉じることを双方向で照合する。承認手順を守り、マージ後の完了を確認する。
{END}
"""


def install(root, apply=False):
    root = root.resolve(strict=True)
    if not (root / ".git").exists():
        raise ValueError("Specify the repository root")
    changes = {}
    for relative in [*(DEST / name for name in FILES), Path("AGENTS.md")]:
        path = root / relative
        if any((root / part).is_symlink() for part in [relative, *relative.parents]):
            raise ValueError(f"Refusing symlink: {relative}")
        old = path.read_bytes() if path.exists() else None
        if relative == Path("AGENTS.md"):
            text = (old or b"").decode()
            if START in text or END in text:
                if text.count(START) != 1 or text.count(END) != 1 or BLOCK not in text:
                    raise ValueError("Review modified AGENTS.md section")
                continue
            new = (text + ("\n\n" if text else "") + BLOCK).encode()
        else:
            new = (SOURCE / relative.relative_to(DEST)).read_bytes()
            if old is not None and old != new:
                raise ValueError(f"Review local changes: {relative}")
        if old != new:
            changes[path] = (old, new)

    if apply:
        for path, (old, new) in changes.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if old is None:
                with path.open("xb") as out:
                    out.write(new)
            else:
                with path.open("r+b") as out:
                    if out.read() != old:
                        raise ValueError("AGENTS.md changed during setup")
                    out.write(new[len(old):])
    return [str(path.relative_to(root)) for path in changes]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        changes = install(args.root, args.apply)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print("Applied" if args.apply else "Preview", changes)
