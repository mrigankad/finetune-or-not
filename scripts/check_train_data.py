#!/usr/bin/env python3
"""Validate a fine-tuning dataset in chat JSON Lines format.

Usage:
    python check_train_data.py train.jsonl
    python check_train_data.py train.jsonl --test test.jsonl
    python check_train_data.py train.jsonl --test test.jsonl --min-examples 200 --max-tokens 4096

Each line is one JSON object with a "messages" list. Each message has a role (system, user
or assistant) and content (text). The last message must be an assistant turn.

Checks, per file: readable, JSON per line, schema (roles, text content, at least one user
and one assistant turn, last turn is assistant). On the training file: empty assistant turns,
exact duplicate examples, the same input with different answers, number of examples, and
length distribution (characters and an approximate token count, characters / 4).
With --test: exact overlap between train and test, the same final user message in both
files, and the size of the test set.

Message content is never printed; the report gives line numbers and counts only.
Exit code is always 0. Score: OK counts 1, WARN counts 0.5, FAIL counts 0, divided by the
number of checks run.
"""
import argparse
import json
import math
import sys
from collections import Counter

ROLES = {"system", "user", "assistant"}
POINTS = {"OK": 1.0, "WARN": 0.5, "FAIL": 0.0}


class Parser(argparse.ArgumentParser):
    """Argument errors print a FAIL line and still exit 0."""

    def error(self, message):
        print(f"FAIL usage: {message}")
        sys.exit(0)


class Report:
    def __init__(self):
        self.checks = []

    def add(self, status, message):
        self.checks.append((status, message))

    def score(self):
        if not self.checks:
            return 0
        total = sum(POINTS[status] for status, _ in self.checks)
        return round(100 * total / len(self.checks))

    def print_checks(self):
        for status, message in self.checks:
            print(f"{status:<4} {message}")


def norm(text):
    return " ".join(text.lower().split())


def conversation_key(messages):
    return "\x1f".join(f"{m['role']}:{norm(m['content'])}" for m in messages)


def input_key(messages):
    """Everything except the final assistant turn."""
    body = messages[:-1] if messages and messages[-1]["role"] == "assistant" else messages
    return conversation_key(body)


def last_user_key(messages):
    users = [m for m in messages if m["role"] == "user"]
    return norm(users[-1]["content"]) if users else ""


def percentile(values, pct):
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def schema_problems(rec):
    if not isinstance(rec, dict):
        return ["line is not a JSON object"]
    msgs = rec.get("messages")
    if not isinstance(msgs, list) or not msgs:
        return ["messages must be a non-empty list"]
    problems = []
    for i, m in enumerate(msgs):
        if not isinstance(m, dict):
            problems.append(f"message {i} is not an object")
            continue
        if m.get("role") not in ROLES:
            problems.append(f"message {i} has an invalid role")
        content = m.get("content")
        if not isinstance(content, str):
            problems.append(f"message {i} content is not text")
        elif m.get("role") != "assistant" and not content.strip():
            problems.append(f"message {i} content is empty")
    roles = [m.get("role") for m in msgs if isinstance(m, dict)]
    if "user" not in roles:
        problems.append("no user message")
    if "assistant" not in roles:
        problems.append("no assistant message")
    if isinstance(msgs[-1], dict) and msgs[-1].get("role") != "assistant":
        problems.append("last message is not an assistant turn")
    return problems


def load(path, label, report):
    """Read a JSONL file and add its read, JSON and schema checks. Returns valid examples."""
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as exc:
        report.add("FAIL", f"{label}: cannot read {path}: {exc.strerror}")
        return []
    report.add("OK", f"{label}: file readable, {len(lines)} lines")

    parsed, broken = [], []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            parsed.append((number, json.loads(line)))
        except json.JSONDecodeError:
            broken.append(number)
    if broken:
        report.add("FAIL", f"{label}: {len(broken)} line(s) are not JSON; lines "
                   + ", ".join(str(n) for n in broken[:10]))
    else:
        report.add("OK", f"{label}: every line is JSON")

    valid, bad = [], []
    for number, rec in parsed:
        problems = schema_problems(rec)
        if problems:
            bad.append((number, problems[0]))
        else:
            valid.append((number, rec["messages"]))
    if bad:
        report.add("FAIL", f"{label}: {len(bad)} example(s) fail the schema; first is line "
                   f"{bad[0][0]}: {bad[0][1]}")
    else:
        report.add("OK", f"{label}: all {len(valid)} examples match the chat schema")
    return valid


def run(args, report):
    train = load(args.train, "train", report)
    if not train:
        report.add("FAIL", "no valid training examples")
        return
    print(f"INFO examples: {len(train)}; distinct system prompts: "
          f"{len({norm(m['content']) for _, msgs in train for m in msgs if m['role'] == 'system'})}")

    empty_assistant = sum(
        1 for _, msgs in train for m in msgs
        if m["role"] == "assistant" and not m["content"].strip())
    if empty_assistant:
        report.add("FAIL", f"{empty_assistant} empty assistant turn(s); the model would learn to say nothing")
    else:
        report.add("OK", "no empty assistant turns")

    keys = Counter(conversation_key(msgs) for _, msgs in train)
    extra = sum(c - 1 for c in keys.values() if c > 1)
    share = extra / len(train)
    if extra == 0:
        report.add("OK", "no exact duplicate examples")
    elif share > 0.05:
        report.add("FAIL", f"{extra} duplicate example(s), {share:.1%} of the set; remove them before training")
    else:
        report.add("WARN", f"{extra} duplicate example(s), {share:.1%} of the set; remove them")

    answers = {}
    for _, msgs in train:
        if msgs[-1]["role"] == "assistant":
            answers.setdefault(input_key(msgs), set()).add(norm(msgs[-1]["content"]))
    conflicts = sum(1 for outs in answers.values() if len(outs) > 1)
    if conflicts:
        report.add("WARN", f"{conflicts} input(s) have different answers; keep one answer per input or mark the choice")
    else:
        report.add("OK", "no input has conflicting answers")

    n = len(train)
    if n < 10:
        report.add("FAIL", f"only {n} examples; fine-tuning needs at least 10 and usually 200 or more")
    elif n < args.min_examples:
        report.add("WARN", f"{n} examples is below the {args.min_examples} rule of thumb for style or format tuning")
    else:
        report.add("OK", f"{n} examples, at or above {args.min_examples}")

    chars = [sum(len(m["content"]) for m in msgs) for _, msgs in train]
    tokens = [c / 4 for c in chars]
    p50, p90 = percentile(tokens, 50), percentile(tokens, 90)
    p99, top = percentile(tokens, 99), max(tokens)
    print(f"INFO length (approx tokens, chars/4): p50 {p50:.0f}, p90 {p90:.0f}, "
          f"p99 {p99:.0f}, max {top:.0f}")
    over = sum(1 for t in tokens if t > args.max_tokens)
    if over:
        report.add("WARN", f"{over} example(s) are over {args.max_tokens} tokens; cut or split them")
    elif p50 > 0 and p99 > 10 * p50:
        report.add("WARN", f"long tail: p99 is {p99 / p50:.1f} times the median; check for pasted documents")
    else:
        report.add("OK", "length distribution is within limits")

    if not args.test:
        return
    test = load(args.test, "test", report)
    if not test:
        report.add("FAIL", "no valid test examples")
        return
    train_keys = {conversation_key(msgs) for _, msgs in train}
    exact = [n for n, msgs in test if conversation_key(msgs) in train_keys]
    if exact:
        report.add("FAIL", f"{len(exact)} test example(s) appear exactly in train; first test line {exact[0]}")
    else:
        report.add("OK", "no test example appears exactly in train")

    train_last = {last_user_key(msgs) for _, msgs in train}
    exact_set = set(exact)
    shared = [n for n, msgs in test
              if n not in exact_set and last_user_key(msgs) in train_last]
    if shared:
        report.add("WARN", f"{len(shared)} test example(s) share their final user message with train; check for leakage")
    else:
        report.add("OK", "no shared final user message between train and test")

    if len(test) < 50:
        report.add("WARN", f"test set has {len(test)} examples; use at least 50 for a usable comparison")
    else:
        report.add("OK", f"test set has {len(test)} examples")


def main():
    parser = Parser(description="Validate a chat-format fine-tuning dataset (JSON Lines).")
    parser.add_argument("train", help="training file, one chat example per line")
    parser.add_argument("--test", help="held-out test file in the same format")
    parser.add_argument("--min-examples", type=int, default=200,
                        help="rule-of-thumb minimum for style or format tuning (default 200)")
    parser.add_argument("--max-tokens", type=int, default=4096,
                        help="approximate per-example token limit (default 4096)")
    args = parser.parse_args()

    report = Report()
    try:
        run(args, report)
    except Exception as exc:  # report the problem; the exit code stays 0
        report.add("FAIL", f"checker error: {exc}")
    report.print_checks()
    print(f"Score: {report.score()}/100")
    return 0


if __name__ == "__main__":
    sys.exit(main())
