"""Step 4. Exploratory data analysis -> PNG charts in reports/figures/"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import CLEAN_CSV, REPORTS

FIG = REPORTS / "figures"
FIG.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(CLEAN_CSV)
gcols = [c for c in df.columns if c.startswith("g_")]


def save(name):
    plt.tight_layout()
    plt.savefig(FIG / name, dpi=130)
    plt.close()
    print("saved", name)


# 1. target distribution
plt.figure(figsize=(6, 4))
df["average_rating"].hist(bins=40, color="#4C78A8")
plt.axvline(df["average_rating"].mean(), color="red", ls="--", label=f"mean = {df['average_rating'].mean():.2f}")
plt.xlabel("average rating"); plt.ylabel("books"); plt.title("Distribution of book ratings"); plt.legend()
save("01_rating_distribution.png")

# 2. rating by decade
d = df.dropna(subset=["year"]).assign(decade=lambda x: (x["year"] // 10 * 10).astype(int))
d = d[d["decade"] >= 1900].groupby("decade")["average_rating"].agg(["mean", "count"])
d = d[d["count"] >= 50]
plt.figure(figsize=(7, 4))
plt.plot(d.index, d["mean"], marker="o", color="#F58518")
plt.xlabel("decade"); plt.ylabel("mean rating"); plt.title("Mean rating by decade (50+ books)")
save("02_rating_by_decade.png")

# 3. rating by genre
g = pd.Series({c[2:]: df.loc[df[c] == 1, "average_rating"].mean() for c in gcols}).sort_values()
plt.figure(figsize=(7, 6))
g.plot.barh(color="#54A24B"); plt.xlim(3.6, g.max() + 0.1)
plt.xlabel("mean rating"); plt.title("Mean rating by genre")
save("03_rating_by_genre.png")

# 4. pages vs rating (Open Library source)
p = df.dropna(subset=["pages"])
if len(p) > 50:
    plt.figure(figsize=(6, 4))
    plt.scatter(p["pages"], p["average_rating"], s=6, alpha=0.4)
    plt.xlabel("pages (Open Library)"); plt.ylabel("average rating"); plt.title(
        f"Pages vs rating (corr = {p['pages'].corr(p['average_rating']):.2f})")
    save("04_pages_vs_rating.png")

# 5. popularity vs rating (shows why ratings_count is a risky feature)
plt.figure(figsize=(6, 4))
plt.scatter(df["ratings_count"], df["average_rating"], s=5, alpha=0.3)
plt.xscale("log"); plt.xlabel("ratings count (log)"); plt.ylabel("average rating")
plt.title("Popularity vs rating")
save("05_popularity_vs_rating.png")

# 6. leakage picture: ratings_1..5 vs average rating
df["recomputed"] = sum(df[f"ratings_{i}"] * i for i in range(1, 6)) / df[[f"ratings_{i}" for i in range(1, 6)]].sum(axis=1)
plt.figure(figsize=(5, 5))
plt.scatter(df["recomputed"], df["average_rating"], s=4, alpha=0.3)
plt.xlabel("rating recomputed from ratings_1..5"); plt.ylabel("average_rating")
plt.title("LEAKAGE: the target can be rebuilt from ratings_1..5")
save("06_leakage_ratings_columns.png")

# 7. missing values
miss = df[["year", "pages", "language_code"]].isna().mean() * 100
plt.figure(figsize=(5, 3)); miss.plot.bar(color="#B279A2"); plt.ylabel("% missing")
plt.title("Missing values after merge"); save("07_missing.png")

print(df[["average_rating", "year", "pages", "ratings_count"]].describe().round(2))
