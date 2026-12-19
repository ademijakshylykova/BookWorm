"""Step 2. Clean with pandas and merge the two sources.

Input : data/raw/books.csv, tags.csv, book_tags.csv, openlibrary.jsonl
Output: data/processed/books_clean.csv  (+ genres_long.csv, ol_info.csv)
"""
import json

import numpy as np
import pandas as pd

from config import CLEAN_CSV, GENRES, OL_CACHE, PROCESSED, RAW


def load_books() -> pd.DataFrame:
    b = pd.read_csv(RAW / "books.csv")
    print("raw books:", b.shape)

    # 1. duplicates
    n0 = len(b)
    b = b.drop_duplicates(subset="book_id").drop_duplicates(subset=["title", "authors"])
    print("removed duplicates:", n0 - len(b))

    # 2. types + missing values
    b["original_publication_year"] = pd.to_numeric(b["original_publication_year"], errors="coerce")
    b["language_code"] = b["language_code"].fillna("unknown").str.lower()
    # normalise English variants: en-US, en-GB, en-CA -> eng
    b["language_code"] = b["language_code"].replace({"en-us": "eng", "en-gb": "eng", "en-ca": "eng", "en": "eng"})
    b["original_title"] = b["original_title"].fillna(b["title"])

    # 3. impossible values (e.g. year 0 or far in the future)
    bad_year = (b["original_publication_year"] < 1000) | (b["original_publication_year"] > 2017)
    print("impossible years set to NaN:", int(bad_year.sum()))
    b.loc[bad_year, "original_publication_year"] = np.nan

    # 4. feature engineering from text columns
    b["first_author"] = b["authors"].str.split(",").str[0].str.strip()
    b["n_authors"] = b["authors"].str.count(",") + 1
    b["is_series"] = b["title"].str.contains(r"#\d", regex=True).astype(int)
    b["title_len"] = b["title"].str.replace(r"\s*\(.*?\)\s*$", "", regex=True).str.len()

    keep = ["book_id", "goodreads_book_id", "title", "authors", "first_author", "n_authors",
            "original_publication_year", "language_code", "is_series", "title_len",
            "books_count", "average_rating", "ratings_count", "work_ratings_count",
            "work_text_reviews_count", "ratings_1", "ratings_2", "ratings_3", "ratings_4",
            "ratings_5", "image_url"]
    return b[keep].reset_index(drop=True)


def load_genres(books: pd.DataFrame) -> pd.DataFrame:
    """Goodreads shelves (tags) -> genre columns. Returns long table book_id, genre, count."""
    tags = pd.read_csv(RAW / "tags.csv")
    bt = pd.read_csv(RAW / "book_tags.csv")
    tags["tag_name"] = tags["tag_name"].str.lower()
    tags = tags[tags["tag_name"].isin(GENRES)]
    long = bt.merge(tags, on="tag_id").rename(columns={"goodreads_book_id": "goodreads_book_id"})
    long = long.merge(books[["book_id", "goodreads_book_id"]], on="goodreads_book_id")
    # a book counts as being in a genre if the genre is among its strongest shelves:
    # keep tags with at least 10% of the book's genre-shelf votes
    total = long.groupby("book_id")["count"].transform("sum")
    long = long[long["count"] >= 0.10 * total]
    return long[["book_id", "tag_name", "count"]].rename(columns={"tag_name": "genre"})


def load_open_library() -> pd.DataFrame:
    if not OL_CACHE.exists():
        print("WARNING: no Open Library file found -> run `python src/fetch_data.py` first.")
        return pd.DataFrame(columns=["book_id", "ol_found", "ol_pages", "ol_first_year",
                                     "ol_edition_count", "ol_subjects"])
    rows = []
    with open(OL_CACHE, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            rows.append({
                "book_id": r["book_id"],
                "ol_found": int(r.get("found", False)),
                "ol_pages": r.get("number_of_pages_median"),
                "ol_first_year": r.get("first_publish_year"),
                "ol_edition_count": r.get("edition_count"),
                "ol_subjects": "|".join((r.get("subject") or [])[:15]),
            })
    ol = pd.DataFrame(rows).drop_duplicates("book_id")
    # sanity: a page count of 0 or > 3000 is an error in the open data
    ol.loc[(ol["ol_pages"] < 20) | (ol["ol_pages"] > 3000), "ol_pages"] = np.nan
    return ol


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    books = load_books()
    genres = load_genres(books)
    ol = load_open_library()

    rows_before = len(books)
    df = books.merge(ol, on="book_id", how="left", validate="one_to_one")
    assert len(df) == rows_before, "merge changed the number of rows (duplicates in a key!)"
    df["ol_found"] = df["ol_found"].fillna(0).astype(int)

    # fill the year from Open Library if Goodreads has none
    df["year"] = df["original_publication_year"].fillna(df["ol_first_year"])
    df["pages"] = df["ol_pages"]

    # one-hot genre columns
    wide = (genres.assign(v=1).pivot_table(index="book_id", columns="genre", values="v", fill_value=0)
            .add_prefix("g_"))
    df = df.merge(wide, left_on="book_id", right_index=True, how="left")
    gcols = [c for c in df.columns if c.startswith("g_")]
    df[gcols] = df[gcols].fillna(0).astype(int)
    df["n_genres"] = df[gcols].sum(axis=1)

    df.to_csv(CLEAN_CSV, index=False)
    genres.to_csv(PROCESSED / "genres_long.csv", index=False)
    ol.to_csv(PROCESSED / "ol_info.csv", index=False)
    print("clean books:", df.shape, "| matched in Open Library:", int(df["ol_found"].sum()))
    print("missing share:\n", df[["year", "pages", "language_code"]].isna().mean().round(3))


if __name__ == "__main__":
    main()
