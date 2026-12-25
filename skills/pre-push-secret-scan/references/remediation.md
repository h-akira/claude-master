# Remediating unpushed commits

Contents:
- [Before touching history](#before-touching-history)
- [If the value was ever pushed](#if-the-value-was-ever-pushed)
- [Recipe A: only the newest commit](#recipe-a-only-the-newest-commit)
- [Recipe B: strip a path from every unpushed commit](#recipe-b-strip-a-path-from-every-unpushed-commit)
- [Recipe C: redact content across unpushed commits](#recipe-c-redact-content-across-unpushed-commits)
- [Recipe D: rewrite a commit message](#recipe-d-rewrite-a-commit-message)
- [Verify](#verify)
- [Recovery](#recovery)

All recipes rewrite history and therefore need explicit developer approval first. They are safe
here only because every target commit is unpushed: nobody else has these SHAs.

## Before touching history

Check the output, not just the exit codes. Require a clean worktree and index, no operation
in progress, and current remote-tracking refs. Confirm every affected commit is unpublished.
A destination-specific scan can include commits already shared elsewhere.

```bash
git status --short
git worktree list
git rev-list HEAD --not --remotes
git rev-list --merges HEAD --not --remotes
```

Stop if the unpublished range is empty. If it includes merges, do not apply the linear recipes
below. Plan a separate topology-preserving rewrite with the developer and verify each merge
resolution. Ordinary rebase can flatten merges and discard manual resolutions.

For linear history, identify the oldest unpublished commit and verify its parent. Compare
`git rev-list "$BASE"..HEAD` with the unpublished set before proceeding. If there is no parent,
use `--root` instead of `"$BASE"` in rebase commands and omit the base in log commands.

```bash
OLDEST=$(git rev-list --reverse HEAD --not --remotes | head -1)
BASE=$(git rev-parse --verify "$OLDEST^")
git branch backup/pre-secret-scan
```

Handle a root commit explicitly. Stop on other errors or an existing backup name.
The backup contains the original secrets. Keep it local and avoid pushing all branches or
mirroring the repository. Confirm the rewrite commands with the developer before running them.

## If the value was ever pushed

Rewriting only helps for commits that exist nowhere else. Before rewriting, ask whether the value
itself is live:

- Already on a remote, or present in an open PR, CI log, or a colleague's clone → **rotate the
  credential first**; history rewriting alone does not undo the exposure, and force-pushing over a
  shared branch is a separate, disruptive decision for the developer to make.
- A real, currently valid credential that never left the machine → rewriting is enough, but
  recommend rotation anyway: the value has also passed through the editor, the shell history, and
  the reflog.
- An account ID, hostname, or path → rewriting is enough; nothing to rotate.

## Recipe A: only the newest commit

The common case, and the cheapest.

```bash
# Remove a file that should never have been tracked
git rm --cached path/to/.env
printf '.env\n' >> .gitignore
git add .gitignore
git commit --amend --no-edit

# Or: fix the content, then fold it into the same commit
git add src/config.py
git commit --amend --no-edit
```

`git rm --cached` keeps the file in the working tree — the developer's local `.env` is not
deleted.

## Recipe B: strip a path from every unpushed commit

Copy any local files to a secure location outside the repository before rebasing.
Check out the rewritten commits in a clean, disposable worktree if local copies may interfere.
Substitute only the confirmed paths. Update the tracked ignore file **after** rebase succeeds.

```bash
git rebase "$BASE" --exec 'git rm -r --cached --ignore-unmatch -q -- .env && git commit --amend --no-edit --allow-empty -q'
printf '\n.env\n' >> .gitignore
git add .gitignore && git commit -m "chore: ignore local environment files"
```

Later changes to the same path can conflict with its removal. Stop on a conflict, inspect the
state, and resolve only the approved paths or abort. Verify ignored local copies against the
secure copy before cleanup. Do not assume the rebase preserved them.

## Recipe C: redact content across unpushed commits

Write an idempotent redaction script outside the repository (the scratchpad directory), then run it
once per commit. Idempotence matters: it runs against every commit, including ones where the value
is absent.

```python
# /path/to/scratchpad/redact.py
import pathlib
REPLACEMENTS = {
  '"ghp_REALTOKENVALUE"': 'os.environ["GH_TOKEN"]',
  '<the literal 12-digit account id>': '${AWS_ACCOUNT_ID}',
}
for path in ["src/config.py", "template.yaml"]:
  p = pathlib.Path(path)
  if not p.exists():
    continue
  text = original = p.read_text()
  for old, new in REPLACEMENTS.items():
    text = text.replace(old, new)
  if text != original:
    p.write_text(text)
```

```bash
git rebase "$BASE" --exec 'python3 /path/to/scratchpad/redact.py && git add -u && git commit --amend --no-edit --allow-empty -q'
```

Replacing a literal with an environment lookup changes runtime behaviour: the substitute must be
valid code, and the developer needs to know the value now has to come from somewhere else. Say so
when reporting the fix. If the replacement is not mechanical, do Recipe A per commit via
`git rebase --onto` or an interactive rebase instead of guessing.

## Recipe D: rewrite a commit message

For the newest commit:

```bash
git commit --amend -m "fix: point to the production endpoint"
```

For an older unpushed commit, drive the interactive rebase non-interactively (never launch
`git rebase -i` without both editors overridden — an editor prompt hangs the session):

```bash
printf 'fix: point to the production endpoint\n' > /path/to/scratchpad/newmsg.txt
GIT_SEQUENCE_EDITOR="sed -i.bak 's/^pick 682fce0/reword 682fce0/'" \
GIT_EDITOR="cp /path/to/scratchpad/newmsg.txt" \
git rebase -i "$BASE"
```

`GIT_EDITOR="cp <file>"` works because git appends the message file as the final argument.

## Verify

Re-run the scanner with the original scope, using its absolute path. Review findings and
suppressed results. Check the new commit sequence without printing raw subjects.

```bash
git log --format=%h "$BASE"..HEAD
git diff --stat backup/pre-secret-scan HEAD
```

For root rewrites use `HEAD` alone in the log. Verify intermediate changes and messages locally
with redaction. Never pass a credential as a command argument or paste raw patches into chat.
The backup intentionally retains the old history. After the developer confirms the result,
ask before deleting that branch. Reflogs and other refs may still retain the original data.

Do not push. Report the result and let the developer push.

## Recovery

Use `git rebase --abort` during rebase. After a completed rewrite, preserve any new work,
check the branch and worktree, and obtain explicit approval for a recovery plan using the
backup. Never discard local changes automatically.
