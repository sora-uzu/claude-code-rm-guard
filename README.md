# claude-code-rm-guard

A Claude Code hook that blocks `rm`, and leaves `git commit -m "rm the old file"` alone.

It checks which program each command runs. It does not search the text for `rm`.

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

- `find . -delete` and `git reset --hard`
- `bash -c "rm a"`, `bash <<EOF`, and `echo "$(rm a)"`
- `timeout 10 rm a` and `sudo -u bob rm a`, where a value comes before `rm`
- A name that comes from a variable, such as `X=rm; $X a`
- Deleting from another language, such as Python

My paid pack, [Claude Code Guardrails](https://uzunaruda.gumroad.com/l/wwwvrz), blocks everything in the first three lines. It also checks for leaked keys, and for "done" without a passing test. It does not catch the last two lines either.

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
