#!/usr/bin/env python3
import json
import os
import re
import shlex
import sys

# these run the command that comes after them
PREFIX = {"sudo", "doas", "command", "builtin", "env", "xargs", "parallel", "time", "timeout",
          "gtimeout", "nice", "nohup", "exec", "coproc", "setsid", "ionice", "stdbuf", "busybox",
          "caffeinate", "arch", "chrt", "taskset", "strace", "unshare", "watch",
          "if", "elif", "while", "until", "then", "do", "else", "!"}
# their options that take a word, such as sudo -u bob (numbers are always skipped)
TAKES_WORD = {"sudo": "ugCDhpRrTt", "doas": "uC", "env": "uC", "xargs": "aIJEd", "exec": "a",
              "timeout": "s", "gtimeout": "s", "stdbuf": "ioe", "strace": "oe", "ionice": "c"}
# the same in long form, mostly GNU: timeout --signal KILL 10 rm a. With = it is one word
LONG = {"sudo": {"--user", "--group"}, "env": {"--unset", "--chdir"}, "xargs": {"--arg-file", "--delimiter"},
        "timeout": {"--signal"}, "gtimeout": {"--signal"}, "stdbuf": {"--input", "--output", "--error"},
        "strace": {"--output"}, "ionice": {"--class"}}
NUMBER = re.compile(r"[\d.,-]+[smhd]?")
FIND_RUNS = {"-exec", "-execdir", "-ok", "-okdir"}  # find runs the word after these
# text handed to a program, not commands
HEREDOC = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)(\w[\w.-]*)\1(.*)\n(?:.*\n)*?[ \t]*\2[ \t]*(?=\n|$)")
# comments, and redirects such as 2>/dev/null. Quoted text comes first, so it is left alone
SKIP = re.compile(r"""('[^']*'|"(?:\\.|[^"\\])*"|\\.)|\$'(?:[^'\\]|\\.)*'|(?<![^\s;&|()])#[^\n]*"""
                  r"""|(?:&|(?<!\w)\d+)?[<>]{1,3}[&|]?[ \t]*(?:'[^']*'|"[^"]*"|[^\s;&|()<>'"])+""", re.S)


def runs_rm(command):
    command = SKIP.sub(lambda m: m.group(1) or " ", HEREDOC.sub(r"\3", command))
    command = command.replace("\\\n", " ").replace("\n", " ; ")
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    at_head, in_find, prefix, skip = True, False, "", False
    in_case = in_label = False
    for word in lexer:
        name = os.path.basename(word)
        if in_label and ")" not in word:  # case x in rm) compares a name, it does not run one
            in_label, at_head = word != "esac", False
        elif word == "{" or set(word) <= set("();<>|&"):  # ; && | ( and also ); or <(
            at_head, in_find, prefix, skip = True, False, "", False
            in_label = word.endswith((";;", ";&"))  # the next label of the same case
        elif in_find and word in FIND_RUNS:
            at_head, prefix = True, ""
        elif not at_head:
            if in_case and word == "in":
                in_case, in_label = False, True
        elif skip:  # the bob of sudo -u bob
            skip = False
        elif name in PREFIX:  # the real command comes later
            prefix = name
        elif word.startswith("-"):
            if prefix == "command" and word in ("-v", "-V"):  # only asks where rm is
                at_head = False
            skip = len(word) == 2 and word[1] in TAKES_WORD.get(prefix, "") or word in LONG.get(prefix, ())
        elif name == "rm":
            return True
        elif not (NUMBER.fullmatch(word) or "=" in word):  # timeout 10, FOO=1
            in_find = in_find or name == "find"
            in_case = in_case or word == "case"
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
        print("rm cannot be undone. Run this instead: mkdir -p trash && mv FILE trash/ . "
              "Then tell the user the file is in trash/, not deleted.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    if sys.version_info < (3, 8):  # shlex keeps "true;" as one word there, so some rm would run
        print("rm guard needs Python 3.8 or later. python3 here is %d.%d, so this command was stopped."
              % sys.version_info[:2], file=sys.stderr)
        sys.exit(2)
    try:
        code = main()
    except Exception as e:  # a crash exits with 1, and the command would still run
        print(f"guard_rm.py crashed, so this command was stopped: {e!r}", file=sys.stderr)
        code = 2
    sys.exit(code)
