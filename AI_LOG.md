# AI log

Team: Ademi Zhakshylykova, Sultan Aitbai uulu
Tool used: Claude (Anthropic), in the Claude app.

## 1. How we used AI

| # | Our question | What the AI answered | What we did with it |
|---|--------------|----------------------|---------------------|
| 1 | How to read the task and plan a week | Explained the requirements and gave a day-by-day plan | Used it as a checklist |
| 2 | Which topics are free and of medium difficulty | Suggested several topics, among them BookWorm | Chose BookWorm and wrote it in the shared list of topics |
| 3 | Plan for BookWorm: data sources, tasks, baseline, leakage | Suggested Goodbooks-10k (CSV) + Open Library API, rating regression and KMeans clustering | Kept the plan |
| 4 | Write the full pipeline: download, cleaning, SQLite database, charts, models, Streamlit app, README | Generated the scripts in `src/`, `app.py`, `sql/queries.sql` | Ran every script on our computer, checked the output (SQL results, metrics, app tabs) and compared the numbers with the report |
| 5 | How to run everything on Windows | Gave step-by-step terminal commands | Followed them, fixed the problems listed below |
| 6 | Draft of the report, speech for the defence, answers to likely questions | Wrote drafts | Checked every number against our own results (`run_queries.py`, Model results tab) |

## 2. Cases where the AI was wrong

1. **Crash on an empty feature.** The first run of `models.py` (without the Open Library file) crashed with "window shape cannot be larger than input array shape". The page-count column was completely empty and the AI code did not handle that. Fix: the code now removes features that have no data and prints a warning.
2. **Wrong command for our computer.** The AI told us to run `pip install -r requirements.txt`. On our Windows computer the command `pip` was not found, and then even `python -m pip` failed with "No module named pip". We had to run `python -m ensurepip --upgrade` first and then `python -m pip install -r requirements.txt`.
3. **"Best k" was meaningless.** The first clustering code chose k with the highest silhouette between 2 and 10. For binary genre columns the silhouette keeps growing with k, so the "best" k was always the largest allowed value. A human decision was needed: we capped k at 10 and kept it because the 10 clusters can be described in words (mystery, non-fiction, classics, and so on).
4. **The AI could not test the API step.** The AI environment could not reach Open Library, so it could not test that part. We ran it ourselves: 3,000 books were queried, 2,665 matched, 2,512 have a page count. The pipeline had to work with many missing page counts.
5. **Outdated function parameter.** The generated Streamlit code used `use_container_width`, which is deprecated and printed warnings. It was replaced with `width="stretch"`.

## 3. What we checked ourselves

- Ran the whole pipeline (`python run_all.py --n 3000`) and the app on our own computer.
- Ran `python src/run_queries.py` and compared the SQL results (series 4.065 vs standalone 3.952, graphic novels highest, contemporary lowest) with the report.
- Checked the number of rows in the database (`ol_info` has 3,000 rows) and wrote it in the report.
- Checked that the leaky columns `ratings_1..5` are not in the features and that no author is in both train and test (the code has asserts for both).
- Confirmed the main results ourselves: baseline MAE 0.199, best model MAE 0.172, R² 0.24, silhouette 0.25 against -0.02 for random labels.
