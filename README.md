# Linxicon Solver

An experimental solver for finding word chains in [Linxicon](Linxicon.com).

## Goal

I want to find the best solution to any word-pair problem on Linxicon.

Linxicon represents relationships between words using cosine similarity.
I initially attempted to reproduce its results using [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), as described in the Linxicon [FAQ](Linxicon.com/faq), but the similarity scores I found did not match those returned by the site.

This project attempts to reverse-engineer the similarity pipeline used by Linxicon by collecting word pairs and their observed similarity scores.

Once enough of the similarity graph has been reconstructed or the underlying similarity pipeline is reproduced, the goal is to use graph-search algorithms to find the shortest path between two words.