-- BookWorm: example SQL queries (run with: python src/run_queries.py)

-- Q1. Top 10 authors by average rating (at least 5 books in the dataset)
SELECT a.name, COUNT(*) AS n_books, ROUND(AVG(b.average_rating), 2) AS avg_rating
FROM authors a
JOIN book_authors ba ON ba.author_id = a.author_id
JOIN books b         ON b.book_id = ba.book_id
GROUP BY a.author_id
HAVING COUNT(*) >= 5
ORDER BY avg_rating DESC, n_books DESC
LIMIT 10;

-- Q2. Average rating and number of books per genre
SELECT g.name AS genre, COUNT(*) AS n_books, ROUND(AVG(b.average_rating), 3) AS avg_rating
FROM genres g
JOIN book_genres bg ON bg.genre_id = g.genre_id
JOIN books b        ON b.book_id = bg.book_id
GROUP BY g.genre_id
ORDER BY avg_rating DESC;

-- Q3. Average rating by decade (window: only decades with 50+ books)
SELECT (year / 10) * 10 AS decade, COUNT(*) AS n_books, ROUND(AVG(average_rating), 3) AS avg_rating
FROM books
WHERE year IS NOT NULL AND year >= 1900
GROUP BY decade
HAVING COUNT(*) >= 50
ORDER BY decade;

-- Q4. Do series books rate higher than standalone books?
SELECT CASE is_series WHEN 1 THEN 'series' ELSE 'standalone' END AS kind,
       COUNT(*) AS n_books, ROUND(AVG(average_rating), 3) AS avg_rating
FROM books
GROUP BY is_series;

-- Q5. Page count vs rating (only books matched in Open Library = the second source)
SELECT CASE WHEN o.pages < 200 THEN '1: <200'
            WHEN o.pages < 400 THEN '2: 200-399'
            WHEN o.pages < 600 THEN '3: 400-599'
            ELSE '4: 600+' END AS page_bucket,
       COUNT(*) AS n_books, ROUND(AVG(b.average_rating), 3) AS avg_rating
FROM books b
JOIN ol_info o ON o.book_id = b.book_id
WHERE o.pages IS NOT NULL
GROUP BY page_bucket
ORDER BY page_bucket;

-- Q6. Best book of every genre (CTE + window function)
WITH ranked AS (
    SELECT g.name AS genre, b.title, b.average_rating,
           ROW_NUMBER() OVER (PARTITION BY g.genre_id ORDER BY b.average_rating DESC, b.ratings_count DESC) AS rn
    FROM books b
    JOIN book_genres bg ON bg.book_id = b.book_id
    JOIN genres g       ON g.genre_id = bg.genre_id
    WHERE b.ratings_count > 10000
)
SELECT genre, title, average_rating FROM ranked WHERE rn = 1 ORDER BY genre;
