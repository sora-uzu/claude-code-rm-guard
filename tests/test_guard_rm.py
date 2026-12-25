import json
import pathlib
import subprocess
import sys
import unittest

HOOK = pathlib.Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "guard_rm.py"

BLOCK = [
    "rm a",
    "/bin/rm a",
    "sudo rm -rf build",
    "FOO=1 rm a",
    "cd a && rm b",
    "ls | xargs rm",
    "if true; then rm a; fi",
    "cat <<'EOF' > notes.md\nhi\nEOF\nrm a",
    'echo "unbalanced',  # cannot be read, so it is stopped
]
ALLOW = [
    'git commit -m "rm the old file"',
    'echo "never use rm here" >> README.md',
    'grep "rm " notes.txt',
    "cat <<'EOF' > notes.md\nit's fine to write rm here\nrm a\nEOF",
]
# Known gaps. If one of these starts to be blocked, update the README.
NOT_CAUGHT = [
    "find . -delete",
    "git reset --hard",
    'bash -c "rm a"',
    "bash <<EOF\nrm a\nEOF",
    'echo "$(rm a)"',
]


def run(command):
    data = json.dumps({"tool_input": {"command": command}})
    return subprocess.run([sys.executable, str(HOOK)], input=data, text=True, capture_output=True)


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


if __name__ == "__main__":
    unittest.main()
