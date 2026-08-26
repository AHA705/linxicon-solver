#!/usr/bin/env python3
"""Multithreaded version: fetch https://linxicon.com/game/practice concurrently
and store each pair of words with their connection score.

Each fetch returns a graph of two words sharing one similarity score:
    {word:"stuff",score:0.001479574100975161}
Stored as rows: word1, word2, score
Output file name includes the start date-time: words_YYYYMMDD_HHMMSS.csv
"""

import argparse
import concurrent.futures
import csv
import json
import re
import sys
import urllib.request
from datetime import datetime

URL = "https://linxicon.com/game/practice"

# Matches {word:"stuff",score:0.001479574100975161} — word may contain escaped
# quotes, score handles ints, floats, negatives, and exponent notation.
PATTERN = re.compile(
    r'\{word:"(?P<word>(?:[^"\\]|\\.)*)",'
    r"score:(?P<score>[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\}"
)


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def extract(html: str):
    """Return unique [{word, score}] dicts found in the page, in order."""
    matches = PATTERN.findall(html)
    results = [
        {"word": w.encode("utf-8").decode("unicode_escape"), "score": float(s)}
        for w, s in matches
    ]
    seen, unique = set(), []
    for r in results:
        if r["word"] not in seen:
            seen.add(r["word"])
            unique.append(r)
    return unique


def run_once(url: str):
    """One fetch + parse. Returns (word1, word2, score) or None."""
    words = extract(fetch(url))
    if len(words) < 2:
        return None
    return (
        words[0]["word"],
        words[1]["word"],
        words[0]["score"],
    )  # shared connection score


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Multithreaded linxicon practice word-pair collector."
    )
    ap.add_argument(
        "-n", "--runs", type=int, default=10, help="total fetches (default 10)"
    )
    ap.add_argument(
        "-w", "--workers", type=int, default=4, help="concurrent threads (default 4)"
    )
    ap.add_argument("--json", action="store_true", help="write JSON instead of CSV")
    ap.add_argument("url", nargs="?", default=URL, help=f"page URL (default {URL})")
    args = ap.parse_args()

    results = [None] * args.runs

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_once, args.url): i for i in range(args.runs)}
        for fut in concurrent.futures.as_completed(futs):
            i = futs[fut]
            try:
                results[i] = fut.result()
            except Exception as e:
                print(f"run {i + 1}/{args.runs}: failed: {e}", file=sys.stderr)
            else:
                if results[i] is None:
                    print(
                        f"run {i + 1}/{args.runs}: expected 2 words, got fewer",
                        file=sys.stderr,
                    )
                else:
                    w1, w2, score = results[i]
                    print(f"{i + 1}/{args.runs}  {w1} <-> {w2}  {score:.10g}")
    # Store successful results in SQLite
    new_count = 0
    updated_count = 0

    for result in results:
        if result is None:
            continue

        w1, w2, score = result

        is_new = add_relation(w1, w2, score)

        if is_new:
            new_count += 1
        else:
            updated_count += 1

    db.commit()

    print(
        f"\ncompleted {new_count + updated_count}/{args.runs} runs",
        file=sys.stderr
    )
    print(f"new relations:     {new_count}", file=sys.stderr)
    print(f"updated relations: {updated_count}", file=sys.stderr)

if __name__ == "__main__":
    main()
