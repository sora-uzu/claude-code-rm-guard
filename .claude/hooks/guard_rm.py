#!/usr/bin/env python3
import json
import os
import re
import shlex
import sys

PREFIX = {"sudo", "command", "env", "xargs", "time", "nice", "nohup", "exec",
          "setsid", "ionice", "stdbuf", "busybox",
          "if", "elif", "while", "until", "then", "do", "else", "{", "!"}
FIND_RUNS = {"-exec", "-execdir", "-ok", "-okdir"}  # find runs the word after these
# text handed to a program, not commands
HEREDOC = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)(\w+)\1(.*)\n(?:.*\n)*?[ \t]*\2[ \t]*(?=\n|$)")
# quoted text comes first, so a # inside quotes is not a comment
COMMENT = re.compile(r"""('[^']*'|"(?:\\.|[^"\\])*"|\\.)|(?<![^\s;&|()])#[^\n]*""", re.S)


def runs_rm(command):
    command = COMMENT.sub(lambda m: m.group(1) or "", HEREDOC.sub(r"\3", command))
    command = command.replace("\\\n", " ").replace("\n", " ; ")
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    at_head, in_find = True, False
    for word in lexer:
        if set(word) <= set("();<>|&") and set(word) - set("<>"):  # ; && | ( and also ); or <(
            at_head, in_find = True, False
        elif in_find and word in FIND_RUNS:
            at_head = True
        elif at_head and (os.path.basename(word) in PREFIX or word.startswith("-") or "=" in word):
            continue  # the real command comes after sudo or FOO=1
        elif at_head:
            if os.path.basename(word) == "rm":
                return True
            in_find = in_find or os.path.basename(word) == "find"
            at_head = False
    return False


def main():
    data = json.load(sys.stdin)
    command = (data.get("tool_input") or {}).get("command", "")
    try:
        found = runs_rm(command)
    except ValueError:  # unbalanced quotes: if we cannot read it, stop it
        found = True
    if found:
        print("rm cannot be undone. Move the file into a trash/ folder with mv instead.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception as e:  # a crash exits with 1, and the command would still run
        print(f"guard_rm.py crashed, so this command was stopped: {e!r}", file=sys.stderr)
        code = 2
    sys.exit(code)
