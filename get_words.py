#!/usr/bin/env python3
"""Fetch https://linxicon.com/game/practice x times and store each pair of words
with their connection score (both words share the same score).

Each run of the page returns a graph of two words connected by a similarity score, e.g.:
    {word:"stuff",score:0.001479574100975161}
Stored as rows: word1, word2, score
"""

import argparse
import csv
import json
import re
import sys
import urllib.request

URL = "https://linxicon.com/game/practice"

# Matches {word:"stuff",score:0.001479574100975161} — word may contain escaped
# quotes, score handles ints, floats, negatives, and exponent notation.
# Score can be 0. that is expected.
PATTERN = re.compile(
    r'\{word:"(?P<word>(?:[^"\\]|\\.)*)",'
    r'score:(?P<score>[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\}'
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


def main() -> None:
    ap = argparse.ArgumentParser(description="Run the linxicon practice game x times and store word pairs.")
    ap.add_argument("-n", "--runs", type=int, default=10, help="times to fetch the page (default 10)")
    ap.add_argument("-o", "--output", default="words.csv", help="output file (default words.csv)")
    ap.add_argument("--json", action="store_true", help="write JSON instead of CSV")
    ap.add_argument("url", nargs="?", default=URL, help=f"page URL (default {URL})")
    args = ap.parse_args()

    rows = []
    for i in range(1, args.runs + 1):
        try:
            words = extract(fetch(args.url))
        except Exception as e:
            print(f"run {i}/{args.runs}: fetch failed: {e}", file=sys.stderr)
            continue
        if len(words) < 2:
            print(f"run {i}/{args.runs}: expected 2 words, got {len(words)}", file=sys.stderr)
            continue
        w1, w2 = words[0]["word"], words[1]["word"]
        score = words[0]["score"]  # same score for both words (the connection)
        rows.append((w1, w2, score))
        print(f"{i}/{args.runs}  {w1} <-> {w2}  {score:.10g}")

    if args.json:
        data = [{"word1": a, "word2": b, "score": s} for a, b, s in rows]
        with open(args.output, "w") as f:
            json.dump(data, f, indent=2)
    else:
        with open(args.output, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["word1", "word2", "score"])
            w.writerows(rows)

    print(f"\nstored {len(rows)}/{args.runs} pairs in {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
