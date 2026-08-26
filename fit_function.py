#!/usr/bin/env python3
"""Find the site's scoring function by testing candidate transforms of MiniLM-L6.

For every (word, word, site_score) triple in the collected CSVs, compute the
score under each candidate function and compare. All math in float64, matching
the site's float64 fingerprint.

Candidates:
  raw            cos(x, y)
  raw_clip       max(0, cos(x, y))
  centered       cos(x-m, y-m)                    m = corpus mean
  centered_clip  max(0, cos(x-m, y-m))
  norm_center    normalize rows -> subtract their mean -> cos
  norm_center_clip  same + max(0, .)
  whitened_clip  ((x-m)/sd) per dim -> cos -> max(0, .)

Usage: python3 fit_function.py [pairs_csv ...]
"""

import csv
import sys

import numpy as np

WORDS = "words.json"
EMB = "old_attempt/embeddings.npy"


def load_pairs(paths, full_precision_only=False):
    """full_precision_only: drop rows whose score string has <5 decimal digits
    (sidebar display values like 0.6 / 1.000, not server-payload values)."""
    pairs, seen, dropped = [], set(), 0
    for p in paths:
        with open(p, newline="") as f:
            for row in csv.DictReader(f):
                if "word1" in row:
                    a, b = row["word1"].strip(), row["word2"].strip()
                    ss = row["score"]
                else:
                    a, b = row["word_a"].strip(), row["word_b"].strip()
                    ss = row["site_score"]
                s = float(ss)
                if not a or not b:
                    continue
                if full_precision_only:
                    dec = ss.split(".")[-1] if "." in ss else ""
                    if len(dec) < 5:
                        dropped += 1
                        continue
                key = (a, b) if a <= b else (b, a)
                if key in seen:
                    continue
                seen.add(key)
                pairs.append((a, b, s))
    if dropped:
        print(f"dropped {dropped} quantized-display rows", file=sys.stderr)
    return pairs


def main() -> None:
    args = sys.argv[1:]
    full_precision = "--full-precision" in args
    args = [a for a in args if a != "--full-precision"]
    paths = args or ["words_20260826_214705.csv", "game924/game924_pairs.csv"]
    pairs = load_pairs(paths, full_precision_only=full_precision)
    print(f"{len(pairs)} unique pairs from {paths}", file=sys.stderr)

    import json

    words = json.load(open(WORDS))
    idx = {w: i for i, w in enumerate(words)}
    missing = [w for w in {a for a, b, _ in pairs} | {b for a, b, _ in pairs} if w not in idx]
    if missing:
        print(f"WARNING: {len(missing)} words not in DB, e.g. {missing[:5]}", file=sys.stderr)
        pairs = [(a, b, s) for a, b, s in pairs if a in idx and b in idx]

    E = np.load(EMB, mmap_mode="r")  # float32
    a_idx = np.array([idx[a] for a, _, _ in pairs])
    b_idx = np.array([idx[b] for _, b, _ in pairs])

    X = E[a_idx].astype(np.float64)
    Y = E[b_idx].astype(np.float64)

    # corpus stats (float64)
    Em = np.asarray(E, dtype=np.float64)  # full read, 1.1GB
    mean = Em.mean(axis=0)
    sd = Em.std(axis=0)
    sd[sd == 0] = 1.0
    del Em

    Xn = X / np.linalg.norm(X, axis=1, keepdims=True)
    Yn = Y / np.linalg.norm(Y, axis=1, keepdims=True)
    nm = Xn.mean(axis=0)

    def cos(A, B):
        n = np.linalg.norm(A, axis=1) * np.linalg.norm(B, axis=1)
        n[n == 0] = 1.0
        return (A * B).sum(axis=1) / n

    cands = {
        "raw": cos(X, Y),
        "raw_clip": np.maximum(0.0, cos(X, Y)),
        "centered": cos(X - mean, Y - mean),
        "centered_clip": np.maximum(0.0, cos(X - mean, Y - mean)),
        "norm_center": cos(Xn - nm, Yn - nm),
        "norm_center_clip": np.maximum(0.0, cos(Xn - nm, Yn - nm)),
        "whitened_clip": np.maximum(0.0, cos((X - mean) / sd, (Y - mean) / sd)),
    }

    site = np.array([s for _, _, s in pairs], dtype=np.float64)
    zero = site == 0.0

    def spearman(u, v):
        ru = u.argsort().argsort().astype(np.float64)
        rv = v.argsort().argsort().astype(np.float64)
        return float(np.corrcoef(ru, rv)[0, 1])

    print(f"\n{'candidate':18} {'MAE':>10} {'max|err|':>12} {'spearman':>9} {'zero-match':>11} {'exact':>6}")
    for name, c in cands.items():
        err = np.abs(c - site)
        # zero-match: fraction of site-zero rows the candidate also predicts <= 0
        zm = float(((c <= 0) == zero).mean())
        exact = int((c == site).sum())
        print(f"{name:18} {err.mean():10.6f} {err.max():12.3e} {spearman(c, site):9.4f} {zm:11.4f} {exact:6d}")

    # best candidate detail: top-10 worst pairs
    best = min(cands, key=lambda k: np.abs(cands[k] - site).mean())
    err = np.abs(cands[best] - site)
    print(f"\nworst 10 pairs for '{best}':")
    for i in np.argsort(err)[::-1][:10]:
        a, b, s = pairs[i]
        print(f"  {a} <-> {b}: site={s!r} cand={cands[best][i]!r} err={err[i]:.3e}")


if __name__ == "__main__":
    main()
