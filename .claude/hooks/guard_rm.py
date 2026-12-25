#!/usr/bin/env python3
import json
import os
import re
import shlex
import sys

SEPARATORS = {";", "&&", "||", "|", "&", "(", ")"}
PREFIX = {"sudo", "command", "env", "xargs", "time", "nohup", "exec", "then", "do", "else", "{", "!"}
# text handed to a program, not commands
HEREDOC = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)(\w+)\1(.*)\n(?:.*\n)*?[ \t]*\2[ \t]*(?=\n|$)")


def runs_rm(command):
    command = HEREDOC.sub(r"\3", command)
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    at_head = True
    for word in lexer:
        if word in SEPARATORS:
            at_head = True
        elif at_head and (word in PREFIX or word.startswith("-") or "=" in word):
            continue  # the real command comes after sudo or FOO=1
        elif at_head:
            if os.path.basename(word) == "rm":
                return True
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
    sys.exit(main())
