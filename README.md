# claude-code-rm-guard

A Claude Code hook that blocks `rm`, and leaves `git commit -m "rm the old file"` alone.

It checks which program each command runs. It does not search the text for `rm`.

**Last update: December 28, 2026.** Readers on DEV found ways past it, and I fixed the ones a hook like this can fix. See [what changed](#changes) and [what still gets through](#what-it-does-not-catch).

**Need more than `rm`?** My paid pack, [Claude Code Guardrails](https://uzunaruda.gumroad.com/l/wwwvrz) ($9), has 8 hooks. It also stops force pushes, commits to `main`, keys written into files, and "done" without a passing test. The pack was updated on the same day too. It blocks every command here that this hook blocks, and can also lock a folder with the sandbox.

| Command | Result |
|---|---|
| `rm a`, `sudo rm -rf build`, `cd a && rm b`, `ls \| xargs rm` | blocked |
| `timeout 10 rm a`, `2>/dev/null rm a`, `find . -name '*.log' -exec rm {} \;` | blocked |
| `git commit -m "rm the old file"` | runs |
| `echo "never use rm here" >> README.md` | runs |
| `grep "rm " notes.txt` | runs |

When it blocks a command, it gives Claude the command to move the file into `trash/` instead, and asks it to tell you where the file is. `mv` replaces a file with the same name, so if you trash two files called `a.txt`, only the last one is left.

One Python file of about 90 lines. Standard library only, no network calls.

## Install

You need Python 3.8 or later as `python3`. Check with `python3 --version`.

**In one line**, with Claude Code 2.1.275 or later. If you copied the hook by hand before, take that entry out of `settings.json` first. Otherwise both copies run, and the old one keeps blocking after you remove the plugin. Then type this in Claude Code:

```
/plugin install uzu-rm-guard --marketplace sora-uzu/claude-code-rm-guard
```

It runs in all your projects. To take it out, run `claude plugin uninstall uzu-rm-guard@sora-uzu` in a terminal.

**By hand**, for one project or an older version:

1. Copy [`.claude/hooks/guard_rm.py`](.claude/hooks/guard_rm.py) into your project's `.claude/hooks/` folder.
2. Add the `PreToolUse` entry from [`.claude/settings.json`](.claude/settings.json) to your own `.claude/settings.json`. If you already have hooks, add it next to them.
Either way, type `/hooks` in Claude Code. The new entry should be listed.

**Then break the rule on purpose.** In a throwaway folder, create `old.log` and ask Claude to delete it with `rm`. If it is refused and the file is still there, the hook works.

## Add a deny rule too

```json
{ "permissions": { "deny": ["Bash(rm *)"] } }
```

The rule and the hook miss different things. I ran each command in Claude Code 2.1.291 with only the rule, and through this hook:

| Command | Rule only | This hook |
|---|---|---|
| `echo "$(rm a)"` | **blocked** | runs |
| `bash -c "rm a"` | asks you first | runs |
| `/bin/rm a`, `xargs -n1 rm` | runs | **blocked** |
| `find . -exec rm {} \;` | runs | **blocked** |

With both, all of these are stopped or wait for your answer.

## If the hook itself breaks

A hook that crashes exits with code 1, and Claude Code then runs the command anyway. Three things here stop that:

- `guard_rm.py` catches its own errors and exits with 2, which blocks the command. This works on any version.
- `|| exit 2` at the end of the hook's command covers a missing `python3` or a typo in the file, on any version. Without it, on 2.1.291, plugin 1.0.0 let `rm a` run when `python3` was missing. If `python3` is older than 3.8, `guard_rm.py` stops every command and says so.
- `"onFailure": "block"` covers a timeout. It needs Claude Code 2.1.295 or later, and older versions ignore it.

The catch: while the hook is broken, every Bash command is blocked, even `git commit`. Fix `guard_rm.py`, or take the entry out of `settings.json`. If you installed the plugin, run `claude plugin disable uzu-rm-guard@sora-uzu`.

## What it does not catch

The hook reads the line before the shell runs it, and looks at which program each command starts. So whole kinds of commands get past it:

| Kind | Examples | This hook | [Claude Code Guardrails](https://uzunaruda.gumroad.com/l/wwwvrz) (paid) |
|---|---|---|---|
| Deleting without `rm` | `find . -delete`, `unlink a`, `rsync --delete`, `git clean -fdx`, `git checkout -- .`, `git reset --hard`, `git rm -f a` | runs | **blocked** |
| `rm` inside text that another program runs | `bash -c "rm a"`, `bash <<EOF`, `echo "rm a" \| sh`, `ssh host 'rm a'`, `echo "$(rm a)"` | runs | **blocked** |
| A prefix that isn't in the list at the top of the file | `flock lock rm a` | runs | knows more of them |
| A name the shell fills in | `X=rm; $X a`, an alias, `/bin/r? a` | runs | runs |
| Files and programs that delete inside | `bash clean.sh`, `make clean`, a line of Python | runs | runs |
| Emptying or overwriting a file | `: > a`, `mv b a` | runs | runs |
| Inside a container | `docker exec web rm a` | runs | runs |
| Linux programs that the list does not know | `gio trash a`, `fakeroot rm a`, `setpriv --no-new-privs rm a` | runs | runs |

[WAYS.md](WAYS.md) lists 119 ways to delete a file, with the source of each. 105 of them worked on my Mac, and this hook stops 45 of those. The end of the file has 98 more lines for Linux.

For a missing prefix, add the word to `PREFIX`.

Plain `git rm a` runs in both. Git refuses it when the file has changes you haven't committed, so the last commit still has the file. `-f` skips that check.

It also stops a few lines that delete nothing: a list such as `tools=(rm mv)`, `[[ $x =~ ^(rm|mv)$ ]]`, a function named `rm`, and a here-document that starts with `<<\EOF` or shares its line with a second one.

This hook catches slips. It is not a security boundary. For a folder you can't lose, block writing with Claude Code's [sandbox](https://code.claude.com/docs/en/sandboxing). It doesn't depend on how the command is written ([a picture of when each one runs](docs/hook-and-sandbox.png)). And keep your work in git and in a backup.

## Tests

```bash
python3 -m unittest discover -s tests
```

They cover 63 commands that must be blocked, 29 that must run, 5 broken inputs that must be blocked, and 32 known gaps.

Python 3.8 or later. Tested on macOS and on Ubuntu 24.04 in December 2026, with Python 3.8, 3.9 and 3.15 on Ubuntu. Of the 119 ways, 108 lost the file on Ubuntu, and this hook stops 51 of those. Not tested on Windows.

## Changes

**2026-12-29, plugin 1.0.1.** If you copied the hook by hand, copy `guard_rm.py` again and add `|| exit 2` to your entry in `settings.json`. With Python 3.7, five of the test commands got through with no message, such as `if true; then rm a; fi`. Now every command is stopped there, and the message says why. A missing `python3` is stopped on any version of Claude Code.

**2026-12-28.** You can install it as a plugin now, in one line. The hook itself did not change, so a copy from December 27 is still the latest.

**2026-12-27.** Copy `guard_rm.py` again. These got through, and are blocked now:

- `find . -exec rm {} \;`, and `rm` after `setsid`, `ionice` or `busybox`. Thanks to Henry Yan, who found these in the comments on DEV
- `rm` after a redirect, as in `2>/dev/null rm a`
- `rm` after a prefix that takes a value, as in `timeout 10 rm a`, `sudo -u bob rm a` or `xargs -n 1 rm`
- `rm` after `caffeinate`, `taskset`, `coproc` and a few more

`command -v rm` used to be blocked by mistake. It runs now. Thanks also to Sattyam Jain, who suggested the deny rule.

Later the same day I ran it on Linux, and fixed what came up:

- `rm` after a long option with a space before its value is blocked now, as in `timeout --signal KILL 10 rm a`, `xargs -a list rm` or `sudo --user bob rm a`
- Two harmless things run now: an `rm)` label in a `case`, and a here-document whose end word has a `-` or a `.`, such as `<<'END-NOTES'`

The message to Claude is new too. I ran the old one 30 times with Claude Haiku 4.5. In 12 runs the file went somewhere other than `trash/`, and in 12 runs Claude said it was deleted or removed. With the new one, all 30 files went to `trash/`, and Claude said so every time.

**2026-12-26.** If the hook crashed, the command still ran. Now it is blocked. Copy `guard_rm.py` again, and add `"onFailure": "block"` to your entry in `settings.json`. Thanks to Ky, who pointed out the setting in the comments on DEV.

**2026-12-25.** The first version let these commands through. If you copied it earlier, copy `guard_rm.py` again.

- A comment line hid every command after it, so `rm` ran in a command that starts with `# clean up`
- `rm` right after `);` was missed, as in `f=$(mktemp); rm "$f"`
- `rm` after a prefix written with its path was missed, as in `/usr/bin/env rm a`

## License

MIT. This repository is complete and free on its own.

Not affiliated with Anthropic.
