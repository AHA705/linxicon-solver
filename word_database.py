import sqlite3
import csv

# This will be a database for all words and scores scraped from https://linxicon.com

db = sqlite3.connect("words.db")

db.execute("""
CREATE TABLE IF NOT EXISTS word (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL UNIQUE
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS relation (
    word_a INTEGER NOT NULL,
    word_b INTEGER NOT NULL,
    score REAL NOT NULL,

    PRIMARY KEY (word_a, word_b),
    
    FOREIGN KEY (word_a) REFERENCES word(id),
    FOREIGN KEY (word_b) REFERENCES word(id),
    
    CHECK (word_a < word_b)
)
""")

db.execute("""
CREATE INDEX IF NOT EXISTS idx_relation_word_a
ON relation(word_a)
""")

db.execute("""
CREATE INDEX IF NOT EXISTS idx_relation_word_b
ON relation(word_b)
""")

db.commit()

def get_or_create_word(word):
    """Return the ID for a word, creating it if necessary."""
    word = word.strip()

    db.execute(
        "INSERT OR IGNORE INTO word (word) VALUES (?)",
        (word,)
    )

    return db.execute(
        "SELECT id FROM word WHERE word = ?",
        (word,)
    ).fetchone()[0]


def add_relation(word_a, word_b, score):
    """Add a symmetric word relationship if it doesn't already exist."""
    word_a = word_a.strip()
    word_b = word_b.strip()

    id_a = get_or_create_word(word_a)
    id_b = get_or_create_word(word_b)

    # A/B and B/A are the same relationship
    id_a, id_b = sorted((id_a, id_b))

    cursor = db.execute("""
        INSERT OR IGNORE INTO relation (word_a, word_b, score)
        VALUES (?, ?, ?)
    """, (id_a, id_b, float(score)))

    return cursor.rowcount == 1

def commit():
    db.commit()

def print_db():
        
    rows = db.execute("""
        SELECT
            w1.word AS word_a,
            w2.word AS word_b,
            r.score
        FROM relation r
        JOIN word w1 ON r.word_a = w1.id
        JOIN word w2 ON r.word_b = w2.id
        ORDER BY r.score DESC
    """).fetchall()

    print(f"{'Word A':<20} {'Word B':<20} {'Score':>10}")
    print("-" * 52)

    for word_a, word_b, score in rows:
        print(f"{word_a:<20} {word_b:<20} {score:>9.2%}")

#print_db()