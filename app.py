"""BookWorm dashboard.  Run:  streamlit run app.py"""
import json
import sqlite3

import joblib
import numpy as np
import pandas as pd
import streamlit as st

from src.config import DB_PATH, MODELS, PROCESSED, REPORTS

st.set_page_config(page_title="BookWorm", page_icon="📚", layout="wide")


@st.cache_data
def q(sql, params=()):
    con = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql(sql, con, params=params)
    finally:
        con.close()


@st.cache_resource
def load_model():
    return joblib.load(MODELS / "rating_model.joblib")


st.title("📚 BookWorm: Book Rating Prediction")
st.caption("Goodbooks-10k (CSV) + Open Library (API) → SQLite → analysis and ML")
tab1, tab2, tab3, tab4 = st.tabs(["🔎 Explore books", "🎯 Predict a rating", "🧩 Book clusters", "📊 Model results"])

# ------------------------------------------------------------------ Tab 1
with tab1:
    genres = q("SELECT name FROM genres ORDER BY name")["name"].tolist()
    c1, c2, c3 = st.columns(3)
    genre = c1.selectbox("Genre", ["(all)"] + genres)
    years = c2.slider("Publication year", 1900, 2017, (1950, 2017))
    text = c3.text_input("Title or author contains")

    sql = """SELECT DISTINCT b.title, GROUP_CONCAT(DISTINCT a.name) AS authors, b.year, b.average_rating, b.ratings_count
             FROM books b
             JOIN book_authors ba ON ba.book_id = b.book_id
             JOIN authors a ON a.author_id = ba.author_id
             {genre_join}
             WHERE b.year BETWEEN ? AND ? AND (b.title LIKE ? OR a.name LIKE ?) {genre_where}
             GROUP BY b.book_id ORDER BY b.average_rating DESC, b.ratings_count DESC LIMIT 200"""
    params = [years[0], years[1], f"%{text}%", f"%{text}%"]
    if genre != "(all)":
        sql = sql.format(genre_join="JOIN book_genres bg ON bg.book_id=b.book_id JOIN genres g ON g.genre_id=bg.genre_id",
                         genre_where="AND g.name = ?")
        params.append(genre)
    else:
        sql = sql.format(genre_join="", genre_where="")
    res = q(sql, tuple(params))
    st.write(f"**{len(res)} books** (top 200 by rating)")
    st.dataframe(res, width="stretch", hide_index=True)

    left, right = st.columns(2)
    left.subheader("Mean rating by genre")
    left.bar_chart(q("""SELECT g.name AS genre, AVG(b.average_rating) AS mean_rating FROM genres g
                        JOIN book_genres bg ON bg.genre_id=g.genre_id JOIN books b ON b.book_id=bg.book_id
                        GROUP BY g.genre_id ORDER BY mean_rating DESC""").set_index("genre"))
    right.subheader("Mean rating by decade")
    right.line_chart(q("""SELECT (year/10)*10 AS decade, AVG(average_rating) AS mean_rating FROM books
                          WHERE year>=1900 GROUP BY decade HAVING COUNT(*)>=50""").set_index("decade"))

# ------------------------------------------------------------------ Tab 2
with tab2:
    st.write("Enter the facts about a book **before it is published/rated**. "
             "The model never sees ratings, review counts or rating histograms (that would be data leakage).")
    pack = load_model()
    feats = pack["features"]
    gnames = [f[2:] for f in feats if f.startswith("g_")]
    c1, c2, c3 = st.columns(3)
    year = c1.number_input("Publication year", 1900, 2017, 2010)
    pages = c1.number_input("Pages (0 = unknown)", 0, 3000, 320)
    n_auth = c2.number_input("Number of authors", 1, 6, 1)
    title_len = c2.number_input("Title length (characters)", 1, 120, 25)
    series = c3.checkbox("Part of a series")
    english = c3.checkbox("English", value=True)
    chosen = st.multiselect("Genres", gnames, default=["fantasy"])
    if st.button("Predict rating", type="primary"):
        row = {f: 0 for f in feats}
        row.update({"year": year, "pages": pages if pages > 0 else np.nan, "n_authors": n_auth,
                    "title_len": title_len, "is_series": int(series), "is_english": int(english),
                    "n_genres": len(chosen)})
        for g in chosen:
            row[f"g_{g}"] = 1
        X = pd.DataFrame([row])[feats]
        pred = float(pack["model"].predict(X)[0])
        st.metric("Predicted average rating", f"{pred:.2f} / 5")
        st.caption("Typical error of the model (MAE) is about 0.17–0.18 stars. Ratings are hard to predict "
                   "from metadata alone, so use this as a rough guide.")

# ------------------------------------------------------------------ Tab 3
with tab3:
    cl = pd.read_csv(PROCESSED / "clusters.csv")
    prof = pd.read_csv(PROCESSED / "cluster_profile.csv")
    st.write("Books grouped by genre profile, decade and series flag with KMeans "
             "(ratings were **not** used to build the clusters).")
    st.dataframe(prof, width="stretch", hide_index=True)
    sel = st.multiselect("Show clusters", sorted(cl["cluster"].unique()), default=sorted(cl["cluster"].unique()))
    sub = cl[cl["cluster"].isin(sel)].copy()
    sub["cluster"] = sub["cluster"].astype(str)
    st.scatter_chart(sub, x="pc1", y="pc2", color="cluster", size=20, height=500)
    pick = st.selectbox("Books of a cluster", sorted(cl["cluster"].unique()))
    st.dataframe(cl[cl["cluster"] == pick][["title", "authors", "average_rating"]]
                 .sort_values("average_rating", ascending=False).head(30),
                 width="stretch", hide_index=True)

# ------------------------------------------------------------------ Tab 4
with tab4:
    m = json.loads((REPORTS / "metrics.json").read_text())
    t1, t2 = m["task1"], m["task2"]
    st.subheader("Task 1: rating prediction (regression)")
    st.caption(t1["split"] + f" · train {t1['n_train']} / test {t1['n_test']} · best model: {t1['best']}")
    st.dataframe(pd.DataFrame(t1["results"]).T, width="stretch")
    st.subheader("Leakage experiments")
    st.dataframe(pd.DataFrame(t1["leakage_experiments"]).T, width="stretch")
    st.caption("Adding ratings_1..5 makes the error collapse, because the target can be recomputed from them. "
               "That is why they are excluded from the real model.")
    st.subheader("Most important features")
    st.bar_chart(pd.Series(t1["feature_importance"]))
    st.subheader("Task 2: clustering")
    st.write(f"Best k = **{t2['best_k']}**, silhouette = **{t2['silhouette_kmeans']}** "
             f"vs random baseline **{t2['silhouette_random']}**")
    st.line_chart(pd.Series(t2["silhouette_by_k"], name="silhouette"))
