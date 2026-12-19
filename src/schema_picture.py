"""Draw the database schema -> docs/schema.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from config import ROOT

T = {
 "books":        (0.38, 0.52, ["PK book_id", "title", "year", "language_code", "is_series", "average_rating", "ratings_count", "books_count", "image_url"], "#DCE9F7"),
 "authors":      (0.04, 0.78, ["PK author_id", "name (unique)"], "#E6F3E1"),
 "book_authors": (0.04, 0.52, ["PK,FK book_id", "PK,FK author_id"], "#F3F3F3"),
 "genres":       (0.76, 0.78, ["PK genre_id", "name (unique)"], "#E6F3E1"),
 "book_genres":  (0.76, 0.52, ["PK,FK book_id", "PK,FK genre_id"], "#F3F3F3"),
 "ol_info":      (0.38, 0.12, ["PK,FK book_id", "found", "pages", "edition_count", "subjects"], "#FBE8D0"),
}
fig, ax = plt.subplots(figsize=(11, 6.5)); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
pos = {}
for name, (x, ytop, cols, color) in T.items():
    h = 0.05 + 0.045 * len(cols); w = 0.22
    y = ytop - h + 0.17 if name != "books" else ytop - h + 0.40
    y = {"books": 0.33, "authors": 0.82, "book_authors": 0.58, "genres": 0.82, "book_genres": 0.58, "ol_info": 0.04}[name]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.005", fc=color, ec="#444"))
    ax.text(x + w / 2, y + h - 0.03, name, ha="center", va="center", weight="bold", fontsize=11)
    for i, c in enumerate(cols):
        ax.text(x + 0.01, y + h - 0.075 - i * 0.045, c, fontsize=9, va="center")
    pos[name] = (x, y, w, h)
def link(a, b, la, lb, side_a="r", side_b="l"):
    xa, ya, wa, ha = pos[a]; xb, yb, wb, hb = pos[b]
    p1 = (xa + (wa if side_a == "r" else 0 if side_a == "l" else wa / 2), ya + (ha / 2 if side_a in "rl" else (ha if side_a == "t" else 0)))
    p2 = (xb + (wb if side_b == "r" else 0 if side_b == "l" else wb / 2), yb + (hb / 2 if side_b in "rl" else (hb if side_b == "t" else 0)))
    ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="-", color="#555"))
    ax.text(*p1, la, fontsize=8, color="#b00"); ax.text(*p2, lb, fontsize=8, color="#b00")
link("authors", "book_authors", "1", "N", "b", "t")
link("book_authors", "books", "N", "1", "r", "l")
link("genres", "book_genres", "1", "N", "b", "t")
link("book_genres", "books", "N", "1", "l", "r")
link("books", "ol_info", "1", "1", "b", "t")
ax.set_title("BookWorm database schema (SQLite)", fontsize=13)
(ROOT / "docs").mkdir(exist_ok=True)
plt.savefig(ROOT / "docs" / "schema.png", dpi=130, bbox_inches="tight")
print("saved docs/schema.png")
