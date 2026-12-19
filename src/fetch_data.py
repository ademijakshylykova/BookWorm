"""Step 1. Collect data from 2 sources.

Source A: Goodbooks-10k (CSV files, from GitHub)   -> data/raw/*.csv
Source B: Open Library Search API (JSON)           -> data/raw/openlibrary.jsonl

Usage:
    python src/fetch_data.py              # CSVs + Open Library for the first 3000 books
    python src/fetch_data.py --n 10000    # all books (takes ~1 hour)
    python src/fetch_data.py --skip-ol    # only CSVs

The Open Library part is RESUMABLE: already downloaded books are skipped,
so you can stop it (Ctrl+C) and run it again.
"""
import argparse
import json
import re
import time
import urllib.request

import pandas as pd
import requests

from config import OL_CACHE, RAW

BASE = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/"
FILES = ["books.csv", "tags.csv", "book_tags.csv"]
OL_URL = "https://openlibrary.org/search.json"
OL_FIELDS = "key,title,author_name,first_publish_year,number_of_pages_median,edition_count,subject"


def download_csvs():
    RAW.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        path = RAW / f
        if path.exists() and path.stat().st_size > 0:
            print("have", f)
            continue
        print("downloading", f)
        urllib.request.urlretrieve(BASE + f, path)


def clean_title_for_search(title: str) -> str:
    """'The Hunger Games (The Hunger Games, #1)' -> 'The Hunger Games'"""
    return re.sub(r"\s*\(.*?\)\s*$", "", title).strip()


def fetch_open_library(n: int, pause: float = 0.4):
    books = pd.read_csv(RAW / "books.csv").head(n)
    done = set()
    if OL_CACHE.exists():
        with open(OL_CACHE, encoding="utf-8") as f:
            done = {json.loads(line)["book_id"] for line in f if line.strip()}
    todo = books[~books["book_id"].isin(done)]
    print(f"Open Library: {len(done)} cached, {len(todo)} to fetch")

    session = requests.Session()
    session.headers["User-Agent"] = "BookWormStudentProject (course project)"
    with open(OL_CACHE, "a", encoding="utf-8") as out:
        for i, row in enumerate(todo.itertuples(index=False), 1):
            params = {
                "title": clean_title_for_search(row.title),
                "author": str(row.authors).split(",")[0],
                "limit": 1,
                "fields": OL_FIELDS,
            }
            rec = {"book_id": int(row.book_id), "found": False}
            try:
                r = session.get(OL_URL, params=params, timeout=20)
                r.raise_for_status()
                docs = r.json().get("docs", [])
                if docs:
                    rec.update(docs[0])
                    rec["found"] = True
            except Exception as e:  # network error: skip, will be retried next run
                print("  error on", row.book_id, e)
                time.sleep(2)
                continue
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
            if i % 100 == 0:
                print(f"  {i}/{len(todo)}")
            time.sleep(pause)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--skip-ol", action="store_true")
    a = ap.parse_args()
    download_csvs()
    if not a.skip_ol:
        fetch_open_library(a.n)
