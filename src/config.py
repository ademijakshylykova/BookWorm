"""Shared paths and constants for the BookWorm project."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "bookworm.db"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"

OL_CACHE = RAW / "openlibrary.jsonl"   # one JSON object per line (cache of API answers)
CLEAN_CSV = PROCESSED / "books_clean.csv"

# Goodreads user "shelves" that are real genres (the rest, e.g. "to-read", are noise)
GENRES = [
    "fantasy", "science-fiction", "romance", "mystery", "thriller", "horror",
    "historical-fiction", "young-adult", "non-fiction", "biography", "history",
    "classics", "childrens", "humor", "poetry", "graphic-novels", "self-help",
    "philosophy", "religion", "crime", "contemporary", "dystopia", "paranormal",
]

# Columns that are (almost) the target written differently -> NEVER use as features
LEAKY_COLUMNS = [
    "average_rating", "ratings_count", "work_ratings_count", "work_text_reviews_count",
    "ratings_1", "ratings_2", "ratings_3", "ratings_4", "ratings_5",
    "ol_ratings_average", "ol_ratings_count",
]

RANDOM_STATE = 42
