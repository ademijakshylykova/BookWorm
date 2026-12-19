"""Step 3. Load the clean data into a SQLite database (normalised schema).

Why SQLite: the data is small (10k books), it needs no server, the whole database is
one file that the teacher can run, and it still supports joins, indexes and foreign keys.
"""
import sqlite3

import pandas as pd

from config import CLEAN_CSV, DB_PATH, PROCESSED

SCHEMA = """
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS book_genres;
DROP TABLE IF EXISTS book_authors;
DROP TABLE IF EXISTS ol_info;
DROP TABLE IF EXISTS genres;
DROP TABLE IF EXISTS authors;
DROP TABLE IF EXISTS books;

CREATE TABLE books (
    book_id        INTEGER PRIMARY KEY,
    title          TEXT NOT NULL,
    year           INTEGER,
    language_code  TEXT,
    is_series      INTEGER CHECK (is_series IN (0,1)),
    average_rating REAL CHECK (average_rating BETWEEN 1 AND 5),
    ratings_count  INTEGER,
    books_count    INTEGER,
    image_url      TEXT
);
CREATE TABLE authors (
    author_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL UNIQUE
);
CREATE TABLE book_authors (          -- many-to-many: a book can have several authors
    book_id   INTEGER NOT NULL REFERENCES books(book_id),
    author_id INTEGER NOT NULL REFERENCES authors(author_id),
    PRIMARY KEY (book_id, author_id)
);
CREATE TABLE genres (
    genre_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL UNIQUE
);
CREATE TABLE book_genres (           -- many-to-many
    book_id  INTEGER NOT NULL REFERENCES books(book_id),
    genre_id INTEGER NOT NULL REFERENCES genres(genre_id),
    PRIMARY KEY (book_id, genre_id)
);
CREATE TABLE ol_info (               -- data from the 2nd source (Open Library API), 1:1 with books
    book_id       INTEGER PRIMARY KEY REFERENCES books(book_id),
    found         INTEGER,
    pages         REAL,
    edition_count INTEGER,
    subjects      TEXT
);
CREATE INDEX idx_books_year   ON books(year);
CREATE INDEX idx_ba_author    ON book_authors(author_id);
CREATE INDEX idx_bg_genre     ON book_genres(genre_id);
"""


def main():
    df = pd.read_csv(CLEAN_CSV)
    genres_long = pd.read_csv(PROCESSED / "genres_long.csv")
    ol = pd.read_csv(PROCESSED / "ol_info.csv")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)

    books = df[["book_id", "title", "year", "language_code", "is_series", "average_rating",
                "ratings_count", "books_count", "image_url"]].copy()
    books["year"] = books["year"].round().astype("Int64")
    books.to_sql("books", con, if_exists="append", index=False)

    # authors (split "A, B" into separate rows)
    ba = df[["book_id", "authors"]].assign(name=lambda d: d["authors"].str.split(",")).explode("name")
    ba["name"] = ba["name"].str.strip()
    ba = ba[ba["name"] != ""].drop_duplicates(["book_id", "name"])
    pd.DataFrame({"name": sorted(ba["name"].unique())}).to_sql("authors", con, if_exists="append", index=False)
    amap = pd.read_sql("SELECT author_id, name FROM authors", con)
    ba.merge(amap, on="name")[["book_id", "author_id"]].to_sql("book_authors", con, if_exists="append", index=False)

    pd.DataFrame({"name": sorted(genres_long["genre"].unique())}).to_sql("genres", con, if_exists="append", index=False)
    gmap = pd.read_sql("SELECT genre_id, name FROM genres", con)
    (genres_long.merge(gmap, left_on="genre", right_on="name")[["book_id", "genre_id"]]
     .drop_duplicates().to_sql("book_genres", con, if_exists="append", index=False))

    if len(ol):
        ol_t = ol.rename(columns={"ol_found": "found", "ol_pages": "pages",
                                  "ol_edition_count": "edition_count", "ol_subjects": "subjects"})
        ol_t[["book_id", "found", "pages", "edition_count", "subjects"]].to_sql(
            "ol_info", con, if_exists="append", index=False)
    con.commit()

    for t in ["books", "authors", "book_authors", "genres", "book_genres", "ol_info"]:
        print(f"{t:13s}", con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    con.close()


if __name__ == "__main__":
    main()
