# 📚 BookWorm: Book Rating Prediction

Team: Ademi Zhakshylykova, Sultan Aitbai uulu · Course: Data Mining and Storage

**Question:** can we predict how readers rate a book (1–5 stars) from its metadata
(genre, year, pages, series, ...) — and what kinds of books exist?

## Data (2 sources, 2 formats)
| Source | Format | What we use |
|---|---|---|
| [Goodbooks-10k](https://github.com/zygmuntz/goodbooks-10k) (Goodreads) | CSV (`books.csv`, `tags.csv`, `book_tags.csv`) | 10 000 books, ratings, authors, year, genre shelves |
| [Open Library Search API](https://openlibrary.org/dev/docs/api/search) | JSON over HTTP | page count, first publish year, edition count, subjects |

## Pipeline
```
fetch_data.py → clean_data.py → build_db.py → eda.py → models.py → app.py
 (CSV + API)     (pandas)        (SQLite)     (charts)  (2 tasks)   (Streamlit)
```

## How to run
```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

python run_all.py --n 3000        # downloads data, cleans, builds DB, charts, models (~25 min, mostly Open Library)
streamlit run app.py              # opens the dashboard in the browser
```
* `--n 3000` = how many books to look up in Open Library (0.4 s per book). Use `--skip-ol` to skip the API
  (then `pages` is empty and the model works without it). The API step is **resumable**: Ctrl+C and run again.
* Run steps one by one if you prefer: `cd src && python fetch_data.py && python clean_data.py && ...`

## Database (SQLite, `data/bookworm.db`)
Schema picture: `docs/schema.png`. Tables: `books`, `authors`, `book_authors` (N:M), `genres`,
`book_genres` (N:M), `ol_info` (1:1, from the API). Example queries: `sql/queries.sql` (`python src/run_queries.py`).

**Why SQLite:** 10k books is small, no server to install, the whole DB is one file, and it still gives
foreign keys, indexes, joins and window functions. A NoSQL store would not help: the data is tabular and relational.

## Mining tasks
1. **Regression – predict `average_rating`.** Baseline = train mean. Models: Random Forest, Hist Gradient Boosting. Metrics: MAE, RMSE, R².
2. **Clustering – types of books.** KMeans on genre flags + decade + series flag. Baseline = random labels. Metric: silhouette.

### Leakage checks (important)
* `ratings_1..5`, `ratings_count`, `work_ratings_count`, `work_text_reviews_count` are **excluded**: the rating can be
  recomputed from them (`reports/figures/06_leakage_ratings_columns.png`). `models.py` asserts this.
* Split is by **first author** (`GroupShuffleSplit`) so the same author is never in train and test.
* We *prove* the leak: training with `ratings_1..5` gives MAE ≈ 0.02 (fake), the honest model ≈ 0.17.
* Clustering never sees the rating; the rating is only used afterwards to describe clusters.
* `books_count` / Open Library `edition_count` are excluded too: they are popularity signals that only exist after a book is successful.

## Results
See the "Model results" tab or `reports/metrics.json`. Honest summary: metadata explains only part of the rating
(R² ≈ 0.2): the model beats the baseline, but a book's quality is mostly *not* in its metadata.

## Limitations
* Goodbooks-10k = popular books only (everything has thousands of ratings), so ratings are squeezed into 3.5–4.5.
* Only the first `--n` books are matched to Open Library; unmatched books have no page count (models handle missing values).
* Matching by title + first author can pick a wrong edition.
* Genres come from user shelves, which are noisy.
* Silhouette keeps rising with k (binary genre features), so k was capped at 10 and chosen for interpretability.

## Project structure
```
app.py            Streamlit dashboard          sql/queries.sql   SQL examples
run_all.py        runs the whole pipeline      docs/schema.png   DB schema picture
src/              pipeline scripts             reports/          charts + metrics.json
data/raw          downloaded data              AI_LOG.md         AI usage log
```
