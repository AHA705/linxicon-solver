Yes — you can build a tool that automatically finds the fewest intermediate words needed to connect two words, using exactly the same basic idea as Linxicon.

The key is to turn the problem into a graph shortest-path search.
1. Represent every word as an embedding

Use:

sentence-transformers/all-MiniLM-L6-v2


---

ChatGPT said:
Project summary — Semantic Word Connector

You're building a Linxicon-style word connection game.
Goal

Given two words:

START → TARGET

the program finds the fewest words needed to connect them, where two words are connected when their semantic similarity is above 0.40 cosine similarity.

Example:

king → royal → castle

The primary objective is:

    Minimise the number of connections.

A secondary objective could later be:

    Maximise the average similarity of the connections.

Current technology
Word dataset

You're using:

words_dictionary.json

It contains hundreds of thousands of English words in this format:

{
    "aardvark": 1,
    "ability": 1,
    "abacus": 1
}

You load the keys as your vocabulary.
AI model

You're using:

sentence-transformers/all-MiniLM-L6-v2

Each word gets converted into a numerical embedding representing its meaning.
Similarity

You compare embeddings using cosine similarity.

Your Linxicon-style rule is:

similarity > 0.40

means the two words can form a connection.
The problem with the first implementation

The original approach did this for every word being explored:

word
 ↓
compare against ALL ~370,000 words
 ↓
sort all 370,000 similarities
 ↓
take the best 30

Then BFS repeats that for thousands of words.

That's why it became extremely slow.

Even though you added FAISS, BFS can still explore a huge number of nodes.
What the new version should do

I'd redo the project from scratch with performance as a priority.
Architecture

words_dictionary.json
        ↓
   Clean/filter words
        ↓
Generate MiniLM embeddings
        ↓
Save embeddings
        ↓
Build FAISS index
        ↓
Save FAISS index
        ↓
             GAME
               ↓
        Start + Target
               ↓
        Semantic search
               ↓
       A* / optimised search
               ↓
       Shortest word chain
               ↓
    Number of connections
    Average similarity

Important design decisions for the redo
1. Generate embeddings only once

Create:

embeddings.npy

Then reuse it.

Don't regenerate 370k embeddings every time the program starts.
2. Build the FAISS index only once

Create:

words.index

Then load it on subsequent runs.
3. Don't build the entire graph

Do not make:

370,000 words × 370,000 words

Instead, use FAISS to quickly find candidate neighbours when needed.
4. Don't use ordinary BFS as the final search

BFS guarantees the fewest edges, but it can explode:

depth 1 → 50 words
depth 2 → 2,500
depth 3 → 125,000
depth 4 → millions of possible paths

Even with a visited set, this can get expensive.

Use A* or another more intelligent shortest-path search.
5. Separate preprocessing from the actual game

This is important.

Have one program that prepares the database:

build_database.py

and another that actually plays:

main.py

So:

build_database.py
    ↓
words + embeddings + FAISS
    ↓
saved files

main.py
    ↓
load saved files
    ↓
START → TARGET
    ↓
find shortest path

Then you only pay the expensive preprocessing cost once.
Ideal project structure

word-connector/
│
├── words_dictionary.json
│
├── build_database.py
│
├── main.py
│
├── embeddings.npy
│
└── words.index

Later, when you build the actual game:

word-connector/
│
├── backend/
│   ├── build_database.py
│   ├── search.py
│   └── main.py
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── words_dictionary.json
├── embeddings.npy
└── words.index

Final game concept

The user enters:

Word 1: ocean
Word 2: computer

The engine searches for something like:

ocean
  ↓
wave
  ↓
signal
  ↓
digital
  ↓
computer

and reports:

Connections: 4
Average similarity: 0.XX

Eventually you can turn that into the full game:

        OCEAN

          ↓

       _______

          ↓

       _______

          ↓

       _______

          ↓

      COMPUTER

where the player tries to find a chain with as few words as possible.
The main lesson from the first attempt

Don't make the search brute-force.

The expensive part should happen during database preparation, while the actual:

    word A → word B

search needs to be designed to finish in seconds, not hours.
