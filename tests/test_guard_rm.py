import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HOOK = pathlib.Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "guard_rm.py"

BLOCK = [
    "rm a",
    "/bin/rm a",
    "/usr/bin/env rm a",
    "/usr/bin/sudo rm a",
    "sudo rm -rf build",
    "FOO=1 rm a",
    "cd a && rm b",
    "ls | xargs rm",
    "if true; then rm a; fi",
    "cat <<'EOF' > notes.md\nhi\nEOF\nrm a",
    "# clean up\nrm -rf build",
    "ls # don't\nrm a",
    'f=$(mktemp); rm "$f"',
    "(cd a && ls); rm b",
    "cat <(rm a)",
    "f() { rm a; }; f",
    "if rm a; then ls; fi",
    "nice rm a",
    "setsid rm a",
    "ionice -c3 rm a",
    "stdbuf -oL rm a",
    "busybox rm a",
    "find . -name '*.log' -exec rm {} \\;",
    "find . -name '*.log' -exec rm -f {} +",
    "find . -execdir /bin/rm {} \\;",
    "find . -exec echo {} \\; -exec rm {} \\;",
    "find . -exec echo {} + -exec rm {} +",
    "cd a && find . -type f -exec sudo rm {} +",
    "\\rm a",
    "2>/dev/null rm a",
    "> log rm a",
    "&>log rm a",
    "2>&1 rm a",
    "timeout 10 rm a",
    "timeout -k 5 -s KILL 10 rm a",
    "sudo -u bob rm a",
    "env -u FOO rm a",
    "nice -n 5 rm a",
    "ls | xargs -n 1 rm",
    "ls | xargs -I % rm %",
    "caffeinate -i rm a",
    "taskset -c 0,1 rm a",
    "function f { rm a; }; f",
    "case x in x) rm a;; esac",
    "for f in *.log\ndo\n  rm \"$f\"\ndone",
    "exec -a x rm a",
    "coproc rm a",
    'echo "unbalanced',  # cannot be read, so it is stopped
    # options that take a word, in the GNU spelling. Found on Linux
    "xargs -a list rm",
    "xargs --arg-file list rm",
    "ls | xargs --delimiter '\\n' rm",
    "env --unset FOO rm a",
    "env --chdir src rm a",
    "timeout --signal KILL 10 rm a",
    "stdbuf --output L rm a",
    "ionice -c idle rm a",
    "ionice --class idle rm a",
    "strace --output log rm a",
    "sudo --user bob rm a",
    "case x in a) ls;; x) rm a;; esac",
    "case x in\n  a) ls ;;\n  *) ls ;;\nesac\nrm a",
    "for case in a b; do rm $case; done",
    "for ((i=0;;i++)); do rm a; done",
]
ALLOW = [
    'git commit -m "rm the old file"',
    'echo "never use rm here" >> README.md',
    'grep "rm " notes.txt',
    "cat <<'EOF' > notes.md\nit's fine to write rm here\nrm a\nEOF",
    "# don't rm this\nls",
    'git commit -m "fix #12: rm the old file"',
    "ls \\\n  rm",
    "ls 2>&1 | cat",
    "find . -name rm",
    "find . -exec grep rm {} \\;",
    "find . -name '*.log' | grep rm",
    "git rm --cached a",
    "command -v rm",
    "ls 2>/dev/null rm",
    "cat a > rm",
    "timeout 10 grep rm a",
    "xargs -n 1 echo rm",
    "sudo -u bob grep rm a",
    "for rm in a b; do echo $rm; done",
    'echo "a > b; rm"',
    "echo $'it\\'s'",
    "docker rm web",
    "npm rm lodash",
    # the rm of a case label is a name to compare, not a command
    "case $1 in add) echo add;; rm) echo remove;; esac",
    "case $1 in\n  rm|del) echo remove ;;\n  *) echo other ;;\nesac",
    "cat <<'END-NOTES' > notes.md\nit's fine to write rm here\nrm a\nEND-NOTES",
    "xargs --arg-file list grep rm",
    "timeout --signal KILL 10 grep rm a",
    "sudo --user bob grep rm a",
]
# Known gaps. If one of these starts to be blocked, update the README.
NOT_CAUGHT = [
    "find . -delete",
    "git reset --hard",
    "git clean -fdx",
    "git checkout -- .",
    "git rm a",
    "git rm -f a",
    'bash -c "rm a"',
    "bash <<EOF\nrm a\nEOF",
    'echo "$(rm a)"',
    "X=rm; $X a",
    'bash <<< "rm a"',
    'echo "rm a" | sh',
    "eval 'rm a'",
    "ssh host 'rm a'",
    "flock lock rm a",
    "alias del=rm\ndel a",
    "/bin/r? a",
    "bash clean.sh",
    "make clean",
    "unlink a",
    "rsync -a --delete src/ dst/",
    "python3 -c 'import os; os.remove(\"a\")'",
    ": > a",
    "docker exec web rm a",
    # Linux
    "flock lock -c 'rm a'",
    "script -qc 'rm a' /dev/null",
    "env -S 'rm a'",
    "setpriv --no-new-privs rm a",
    "fakeroot rm a",
    "gio trash a",
    "shred -u a",
    "truncate --size=0 a",
]


# Input the hook cannot handle. A crash must stop the command, not let it run.
BROKEN_INPUT = [
    "",
    "{",
    "[]",
    '{"tool_input": "x"}',
    '{"tool_input": {"command": 5}}',
]


def run_raw(data):
    return subprocess.run([sys.executable, str(HOOK)], input=data, text=True, capture_output=True)


def run(command):
    return run_raw(json.dumps({"tool_input": {"command": command}}))


class GuardRm(unittest.TestCase):
    def test_blocks(self):
        for command in BLOCK:
            with self.subTest(command=command):
                result = run(command)
                self.assertEqual(result.returncode, 2)
                self.assertIn("mv FILE trash/", result.stderr)
                self.assertIn("tell the user", result.stderr)

    def test_allows(self):
        for command in ALLOW:
            with self.subTest(command=command):
                self.assertEqual(run(command).returncode, 0)

    def test_known_gaps(self):
        for command in NOT_CAUGHT:
            with self.subTest(command=command):
                self.assertEqual(run(command).returncode, 0)

    def test_crash_blocks(self):
        for data in BROKEN_INPUT:
            with self.subTest(data=data):
                result = run_raw(data)
                self.assertEqual(result.returncode, 2)
                self.assertIn("crashed", result.stderr)

    def test_old_python_blocks(self):
        # the last lines of the hook, run as if this were Python 3.7
        fake = ("import runpy, sys; sys.version_info = (3, 7, 9); "
                "runpy.run_path(sys.argv[1], run_name='__main__')")
        done = subprocess.run([sys.executable, "-c", fake, str(HOOK)], capture_output=True, text=True,
                              input=json.dumps({"tool_input": {"command": "ls"}}))
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("needs Python 3.8", done.stderr)


class Plugin(unittest.TestCase):
    def test_plugin_runs_the_same_file(self):
        root = HOOK.parents[2]
        entry = json.loads((root / "hooks" / "hooks.json").read_text())["hooks"]["PreToolUse"][0]
        command = entry["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(root))
        call = json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm a"}})
        done = subprocess.run(command, shell=True, input=call, capture_output=True, text=True)
        self.assertEqual((entry["matcher"], done.returncode), ("Bash", 2), done.stderr)

    def test_missing_python_blocks(self):
        root = HOOK.parents[2]
        entry = json.loads((root / "hooks" / "hooks.json").read_text())["hooks"]["PreToolUse"][0]
        with tempfile.TemporaryDirectory() as empty:
            done = subprocess.run(["/bin/sh", "-c", entry["hooks"][0]["command"]], input="{}",
                                  capture_output=True, text=True, env={"PATH": empty})
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("python3", done.stderr)

    def test_names_agree(self):
        folder = HOOK.parents[2] / ".claude-plugin"
        plugin = json.loads((folder / "plugin.json").read_text())
        market = json.loads((folder / "marketplace.json").read_text())
        self.assertEqual([plugin["name"]], [p["name"] for p in market["plugins"]])


if __name__ == "__main__":
    unittest.main()
