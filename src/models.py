"""Step 5. Two data-mining tasks.

Task 1 (regression)  : predict a book's average rating from its metadata.
    Baseline         : always predict the mean rating of the training set.
    Models           : Random Forest, Hist Gradient Boosting.
    Metrics          : MAE, RMSE, R2 on a held-out test set.
    Leakage check    : (a) leaky columns are removed, (b) split by AUTHOR,
                       (c) we also train WITH the leaky columns to show what a leak looks like.

Task 2 (clustering)  : group books by genre profile, decade and series flag (KMeans).
    Baseline         : random cluster labels with the same k.
    Metric           : silhouette score (+ cluster profile table).
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, silhouette_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from config import CLEAN_CSV, LEAKY_COLUMNS, MODELS, PROCESSED, RANDOM_STATE, REPORTS

MODELS.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)
df = pd.read_csv(CLEAN_CSV)
gcols = [c for c in df.columns if c.startswith("g_")]
df["is_english"] = (df["language_code"] == "eng").astype(int)

FEATURES = ["year", "pages", "n_authors", "title_len", "is_series", "n_genres", "is_english"] + gcols
TARGET = "average_rating"
empty = [f for f in FEATURES if df[f].isna().all()]
if empty:
    print("WARNING: features with no data (run fetch_data.py for Open Library?):", empty)
    FEATURES = [f for f in FEATURES if f not in empty]
assert not set(FEATURES) & set(LEAKY_COLUMNS), "leaky column in features!"


def metrics(y, p):
    return {"MAE": round(mean_absolute_error(y, p), 4),
            "RMSE": round(float(np.sqrt(mean_squared_error(y, p))), 4),
            "R2": round(r2_score(y, p), 4)}


# ---------------------------------------------------------------- Task 1
X, y = df[FEATURES], df[TARGET]
groups = df["first_author"]

# split by author: no author appears in both train and test
gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=RANDOM_STATE)
tr, te = next(gss.split(X, y, groups))
assert set(groups.iloc[tr]).isdisjoint(set(groups.iloc[te])), "author leakage!"
Xtr, Xte, ytr, yte = X.iloc[tr], X.iloc[te], y.iloc[tr], y.iloc[te]
print(f"train {len(tr)} | test {len(te)} | authors shared between them: 0")

models = {
    "Baseline (train mean)": DummyRegressor(strategy="mean"),
    "Random Forest": make_pipeline(SimpleImputer(strategy="median"),
                                   RandomForestRegressor(n_estimators=300, min_samples_leaf=5,
                                                         n_jobs=-1, random_state=RANDOM_STATE)),
    "Hist Gradient Boosting": HistGradientBoostingRegressor(max_depth=4, learning_rate=0.05,
                                                            max_iter=300, random_state=RANDOM_STATE),
}
results = {}
for name, m in models.items():
    m.fit(Xtr.fillna(0) if name.startswith("Baseline") else Xtr, ytr)
    pred = m.predict(Xte.fillna(0) if name.startswith("Baseline") else Xte)
    results[name] = metrics(yte, pred)
    print(f"{name:25s}", results[name])

# ---- leakage experiments (for the report and the defence)
leak = {}
# (a) random split instead of author split -> usually slightly optimistic
Xa, Xb, ya, yb = train_test_split(X, y, test_size=0.2, random_state=RANDOM_STATE)
m = HistGradientBoostingRegressor(max_depth=4, learning_rate=0.05, max_iter=300, random_state=RANDOM_STATE).fit(Xa, ya)
leak["random split (not by author)"] = metrics(yb, m.predict(Xb))
# (b) add the rating histogram columns -> the target leaks in
leaky_feats = FEATURES + ["ratings_1", "ratings_2", "ratings_3", "ratings_4", "ratings_5"]
m = HistGradientBoostingRegressor(max_depth=4, learning_rate=0.05, max_iter=300, random_state=RANDOM_STATE)
m.fit(df.iloc[tr][leaky_feats], ytr)
leak["WITH leaky ratings_1..5 (WRONG)"] = metrics(yte, m.predict(df.iloc[te][leaky_feats]))
for k, v in leak.items():
    print(f"leak check: {k:35s}", v)

best_name = min((k for k in results if not k.startswith("Baseline")), key=lambda k: results[k]["MAE"])
best = models[best_name]
joblib.dump({"model": best, "features": FEATURES, "name": best_name,
             "year_median": float(df["year"].median())}, MODELS / "rating_model.joblib")

imp = {}
if best_name == "Random Forest":
    imp = dict(zip(FEATURES, best[-1].feature_importances_.round(4)))
else:  # permutation importance for HGB
    from sklearn.inspection import permutation_importance
    pi = permutation_importance(best, Xte, yte, n_repeats=5, random_state=RANDOM_STATE,
                                scoring="neg_mean_absolute_error")
    imp = dict(zip(FEATURES, pi.importances_mean.round(4)))
imp = dict(sorted(imp.items(), key=lambda kv: -kv[1])[:15])

# ---------------------------------------------------------------- Task 2
cl_feats = gcols + ["is_series"]
dec = ((df["year"].fillna(df["year"].median()) // 10) * 10).clip(1900, 2010)
Xc = df[cl_feats].copy()
Xc["decade"] = dec
Xs = StandardScaler().fit_transform(Xc)

sil = {}
for k in range(2, 11):
    lab = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit_predict(Xs)
    sil[k] = round(silhouette_score(Xs, lab, sample_size=5000, random_state=RANDOM_STATE), 4)
best_k = max(sil, key=sil.get)
km = KMeans(n_clusters=best_k, n_init=10, random_state=RANDOM_STATE).fit(Xs)
df["cluster"] = km.labels_
rng = np.random.default_rng(RANDOM_STATE)
rand_sil = silhouette_score(Xs, rng.integers(0, best_k, len(df)), sample_size=5000, random_state=RANDOM_STATE)
print("silhouette by k:", sil, "| best k =", best_k, "| random baseline:", round(rand_sil, 4))

# profile: top genres + mean rating (rating was NOT used for clustering -> no leakage)
prof = []
for c in range(best_k):
    sub = df[df["cluster"] == c]
    top = sub[gcols].mean().sort_values(ascending=False).head(3)
    prof.append({"cluster": c, "n_books": len(sub),
                 "top_genres": ", ".join(f"{i[2:]} ({v:.0%})" for i, v in top.items()),
                 "median_year": float(sub["year"].median()),
                 "series_share": round(sub["is_series"].mean(), 2),
                 "mean_rating": round(sub[TARGET].mean(), 3)})
prof = pd.DataFrame(prof)
print(prof.to_string(index=False))

xy = PCA(n_components=2, random_state=RANDOM_STATE).fit_transform(Xs)
df["pc1"], df["pc2"] = xy[:, 0], xy[:, 1]
df[["book_id", "title", "authors", "cluster", "pc1", "pc2", TARGET]].to_csv(PROCESSED / "clusters.csv", index=False)
prof.to_csv(PROCESSED / "cluster_profile.csv", index=False)

# ---------------------------------------------------------------- save everything for the app/report
out = {"task1": {"split": "GroupShuffleSplit by first author, 80/20", "n_train": int(len(tr)),
                 "n_test": int(len(te)), "results": results, "best": best_name,
                 "leakage_experiments": leak, "feature_importance": {k: float(v) for k, v in imp.items()}},
       "task2": {"features": cl_feats + ["decade"], "silhouette_by_k": sil, "best_k": int(best_k),
                 "silhouette_kmeans": round(float(sil[best_k]), 4), "silhouette_random": round(float(rand_sil), 4)}}
(REPORTS / "metrics.json").write_text(json.dumps(out, indent=2))
print("saved reports/metrics.json")
