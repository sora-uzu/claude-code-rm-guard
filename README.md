# claude-code-rm-guard

A Claude Code hook that blocks `rm`, and leaves `git commit -m "rm the old file"` alone.

It checks which program each command runs. It does not search the text for `rm`.

**Need more than `rm`?** My paid pack, [Claude Code Guardrails](https://uzunaruda.gumroad.com/l/wwwvrz) ($9), has 8 hooks. It also stops force pushes, commits to `main`, keys written into files, and "done" without a passing test.

| Command | Result |
|---|---|
| `rm a`, `sudo rm -rf build`, `cd a && rm b`, `ls \| xargs rm` | blocked |
| `git commit -m "rm the old file"` | runs |
| `echo "never use rm here" >> README.md` | runs |
| `grep "rm " notes.txt` | runs |

When it blocks a command, it tells Claude to move the file into `trash/` instead.

One Python file of about 50 lines. Standard library only, no network calls.

## Install

1. Copy [`.claude/hooks/guard_rm.py`](.claude/hooks/guard_rm.py) into your project's `.claude/hooks/` folder.
2. Add the `PreToolUse` entry from [`.claude/settings.json`](.claude/settings.json) to your own `.claude/settings.json`. If you already have hooks, add it next to them.
3. Type `/hooks` in Claude Code. The new entry should be listed.

**Then break the rule on purpose.** In a throwaway folder, create `old.log` and ask Claude to delete it with `rm`. If it is refused and the file is still there, the hook works.

## What it does not catch

| Command | This hook | [Claude Code Guardrails](https://uzunaruda.gumroad.com/l/wwwvrz) (paid) |
|---|---|---|
| `find . -delete`, `git reset --hard` | runs | **blocked** |
| `bash -c "rm a"`, `bash <<EOF`, `echo "$(rm a)"` | runs | **blocked** |
| `timeout 10 rm a`, `sudo -u bob rm a` (a value before `rm`) | runs | **blocked** |
| `X=rm; $X a` (the name comes from a variable) | runs | runs |
| Deleting from another language, such as Python | runs | runs |

This hook catches slips. It is not a security boundary. Keep files you can't lose in git and in a backup.

## Tests

```bash
python3 -m unittest discover -s tests
```

They cover 19 commands that must be blocked, 8 that must run, and the 8 known gaps above.

Python 3.9 or later. Tested on macOS in December 2026. Not tested on Windows.

## Changes

**2026-12-25.** The first version let these commands through. If you copied it earlier, copy `guard_rm.py` again.

- A comment line hid every command after it, so `rm` ran in a command that starts with `# clean up`
- `rm` right after `);` was missed, as in `f=$(mktemp); rm "$f"`
- `rm` after a prefix written with its path was missed, as in `/usr/bin/env rm a`

## License

MIT. This repository is complete and free on its own.

Written with help from AI. Not affiliated with Anthropic.
