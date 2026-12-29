"""Read-only GitHub checks. Never evaluate PR text or display its contents."""
import argparse
import json
import re
import subprocess
import sys

QUERY = """
query($owner:String!, $name:String!, $number:Int!) {
  repository(owner:$owner,name:$name) {
    nameWithOwner
    defaultBranchRef { name }
    ITEM
  }
}
"""
ISSUE = """
issue(number:$number) {
  number state
  closedByPullRequestsReferences(first:2,includeClosedPrs:false) {
    totalCount nodes { number state repository { nameWithOwner } }
  }
}
"""
PR = """
pullRequest(number:$number) {
  number state body baseRefName
  closingIssuesReferences(first:2) {
    totalCount nodes { number state repository { nameWithOwner } }
  }
}
"""


def read(repo, kind, number):
    owner, name = repo.split("/")
    command = ["gh", "api", "graphql", "-f", "query=" + QUERY.replace(
        "ITEM", PR if kind == "pr" else ISSUE),
        "-f", "owner=" + owner, "-f", "name=" + name, "-F", f"number={number}"]
    response = json.loads(subprocess.check_output(command, timeout=40))
    if response.get("errors"):
        raise ValueError("GitHub returned GraphQL errors")
    return response["data"]["repository"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def linked(connection, repo, number):
    if number is None:
        return connection["totalCount"] == 0 and connection["nodes"] == []
    return connection["totalCount"] == 1 and connection["nodes"] == [
        {"number": number, "state": "OPEN", "repository": {"nameWithOwner": repo}}
    ]


def check(repo, kind, number, expected=None, fetch=read):
    data = fetch(repo, kind, number)
    canonical = data["nameWithOwner"]
    require(canonical.lower() == repo.lower(), "Repository mismatch")
    if kind == "pr":
        pr = data["pullRequest"]
        require(pr["number"] == number and pr["state"] == "OPEN", "Expected an open PR")
        require(pr["baseRefName"] == data["defaultBranchRef"]["name"],
                "Target the default branch")
        body = pr["body"].strip()
        match = re.fullmatch(r"Closes #([1-9][0-9]*)", body.split("\n", 1)[0].rstrip())
        require(match and len(re.findall(r"#[0-9]+", body)) == 1,
                "Start with Closes #N and omit other issue numbers")
        issue_number = int(match[1])
        require(expected is None or expected == issue_number, "Planned issue mismatch")
        require(linked(pr["closingIssuesReferences"], canonical, issue_number),
                "Expected exactly one matching open issue in this repository")
        data = fetch(repo, "issue", issue_number)
    else:
        issue_number = number
    issue = data["issue"]
    require(data["nameWithOwner"] == canonical and issue["number"] == issue_number
            and issue["state"] == "OPEN", "Expected an open issue")
    require(linked(issue["closedByPullRequestsReferences"], canonical,
                   number if kind == "pr" else None),
            "Check for a competing PR or missing reverse link on the issue")
    return issue_number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("kind", choices=["pr", "issue"])
    parser.add_argument("number", type=int)
    parser.add_argument("expected", nargs="?", type=int)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo):
        parser.error("Use owner/repo")
    if args.kind == "issue" and args.expected is not None:
        parser.error("Expected issue is only for pr mode")
    try:
        result = check(args.repo, args.kind, args.number, args.expected)
    except (ValueError, KeyError, TypeError, AttributeError, OSError,
            subprocess.SubprocessError) as exc:
        print("Check failed:", exc if type(exc) is ValueError else type(exc).__name__,
              file=sys.stderr)
        return 1
    print(f"Verified {args.repo} issue #{result}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
