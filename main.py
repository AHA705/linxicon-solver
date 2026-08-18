import json
from collections import deque

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


# ============================================================
# SETTINGS
# ============================================================

SIMILARITY_THRESHOLD = 0.40

# How many potential neighbours FAISS should return
NEIGHBOURS_TO_CHECK = 50

# None = use the entire dictionary
MAX_WORDS = None


# ============================================================
# LOAD WORDS
# ============================================================

def load_words():
    print("Loading English words...")

    with open("words_dictionary.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    words = [
        word.lower()
        for word in data.keys()
        if word.isalpha()
        and 2 <= len(word) <= 15
    ]

    words = list(set(words))

    if MAX_WORDS:
        words = words[:MAX_WORDS]

    print(f"Loaded {len(words):,} words.")

    return words


# ============================================================
# CREATE EMBEDDINGS
# ============================================================

def create_embeddings(words):
    print("Loading AI model...")

    model = SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    print("Creating embeddings...")

    embeddings = model.encode(
        words,
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=64
    )

    # FAISS wants float32
    embeddings = np.asarray(
        embeddings,
        dtype="float32"
    )

    return model, embeddings


# ============================================================
# BUILD FAISS INDEX
# ============================================================

def create_faiss_index(embeddings):
    print("Building FAISS index...")

    # Because embeddings are normalized,
    # inner product = cosine similarity
    index = faiss.IndexFlatIP(
        embeddings.shape[1]
    )

    index.add(embeddings)

    print(
        f"FAISS index contains "
        f"{index.ntotal:,} vectors."
    )

    return index


# ============================================================
# FIND NEIGHBOURS
# ============================================================

def find_neighbours(
    word,
    words,
    embeddings,
    word_to_index,
    index
):

    if word not in word_to_index:
        return []

    word_index = word_to_index[word]

    query = embeddings[
        word_index
    ].reshape(1, -1)

    # FAISS finds the nearest vectors
    scores, indices = index.search(
        query,
        NEIGHBOURS_TO_CHECK + 1
    )

    neighbours = []

    for score, i in zip(
        scores[0],
        indices[0]
    ):

        if i == word_index:
            continue

        score = float(score)

        # Since vectors are normalized,
        # inner product is cosine similarity
        if score < SIMILARITY_THRESHOLD:
            continue

        neighbours.append(
            (
                words[i],
                score
            )
        )

    return neighbours


# ============================================================
# SHORTEST PATH
# ============================================================

def shortest_path(
    start,
    goal,
    words,
    embeddings,
    word_to_index,
    index
):

    if start not in word_to_index:
        print(
            f'"{start}" is not in the dictionary.'
        )
        return None

    if goal not in word_to_index:
        print(
            f'"{goal}" is not in the dictionary.'
        )
        return None

    queue = deque()

    queue.append(
        (start, [start])
    )

    visited = {start}

    nodes_checked = 0

    while queue:

        current, path = queue.popleft()

        nodes_checked += 1

        print(
            f"\rSearching: "
            f"{current:<20} "
            f"depth={len(path)-1} "
            f"nodes={nodes_checked}",
            end=""
        )

        # Found target
        if current == goal:
            print()
            return path

        neighbours = find_neighbours(
            current,
            words,
            embeddings,
            word_to_index,
            index
        )

        for neighbour, similarity in neighbours:

            if neighbour not in visited:

                visited.add(neighbour)

                queue.append(
                    (
                        neighbour,
                        path + [neighbour]
                    )
                )

    print()

    return None


# ============================================================
# MAIN
# ============================================================

def main():

    # --------------------------------
    # Load dictionary
    # --------------------------------

    words = load_words()

    # --------------------------------
    # Create lookup
    # --------------------------------

    word_to_index = {
        word: i
        for i, word in enumerate(words)
    }

    # --------------------------------
    # Create embeddings
    # --------------------------------

    model, embeddings = create_embeddings(
        words
    )

    # --------------------------------
    # Create FAISS index
    # --------------------------------

    index = create_faiss_index(
        embeddings
    )

    print()
    print("=" * 60)
    print("              SEMANTIC WORD CONNECTOR")
    print("=" * 60)
    print()
    print(
        f"Words: {len(words):,}"
    )
    print(
        f"Similarity threshold: "
        f"{SIMILARITY_THRESHOLD}"
    )
    print(
        f"Neighbours searched: "
        f"{NEIGHBOURS_TO_CHECK}"
    )
    print()

    # --------------------------------
    # Game loop
    # --------------------------------

    while True:

        start = input(
            "Starting word (or 'quit'): "
        ).strip().lower()

        if start == "quit":
            break

        goal = input(
            "Target word: "
        ).strip().lower()

        print()
        print(
            f"Finding shortest path:"
        )
        print(
            f"{start} → {goal}"
        )
        print()

        path = shortest_path(
            start,
            goal,
            words,
            embeddings,
            word_to_index,
            index
        )

        print()

        if path:

            print("=" * 60)
            print("FOUND!")
            print("=" * 60)

            print()
            print(
                " → ".join(path)
            )

            print()
            print(
                f"Connections: "
                f"{len(path) - 1}"
            )

            print(
                f"Words in path: "
                f"{len(path)}"
            )

        else:

            print(
                "No connection found."
            )

        print()
        print("=" * 60)
        print()


if __name__ == "__main__":
    main()
