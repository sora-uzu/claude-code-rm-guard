import json
import pathlib
import subprocess
import sys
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
    'echo "unbalanced',  # cannot be read, so it is stopped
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
    "timeout 10 rm a",
    "sudo -u bob rm a",
    "X=rm; $X a",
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
                self.assertIn("trash/", result.stderr)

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


if __name__ == "__main__":
    unittest.main()
