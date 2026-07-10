# WikiBoxd — Golden Query Outputs

This document records stable outputs used to manually verify the WikiBoxd database after importing MovieLens data and generating synthetic application data.

Expected setup:

```bash
docker compose exec app python scripts/import/import_movielens.py --drop
docker compose exec app python scripts/seed/seed_synthetic_data.py --drop
```

---

## Collection Counts

Check with:

```bash
curl "http://localhost:5000/api/stats"
```

Expected counts:

```text
movies: 9742
users: 610
reviews: 100836
watchlist: 6100
lists: 1220
list_movies: 6100
```

---

## Movie Search

Query:

```bash
curl "http://localhost:5000/api/movies?search=Toy&limit=5"
```

Expected stable values:

```text
status: ok
total: 8
movies returned with limit=5: 5
```

---

## Movie Detail with Reviews

Query:

```bash
curl "http://localhost:5000/api/movies/1?review_limit=3"
```

Expected stable values:

```text
status: ok
movie_id: 1
title: Toy Story (1995)
review_count: 215
average_rating: 3.9209302325581397
reviews returned with review_limit=3: 3
```

This query verifies the MongoDB `$lookup` between `movies` and `reviews`.

---

## Reviews by Movie

Query:

```bash
curl "http://localhost:5000/api/reviews?movie_id=1&limit=3"
```

Expected stable values:

```text
status: ok
total: 215
reviews returned with limit=3: 3
```

---

## User Watchlist

Query:

```bash
curl "http://localhost:5000/api/watchlist?user_id=1&limit=3"
```

Expected stable values after synthetic seed:

```text
status: ok
user_id: 1
total: 10
watchlist entries returned with limit=3: 3
```

The response includes movie information through a MongoDB `$lookup`.

---

## User Custom Lists

Query:

```bash
curl "http://localhost:5000/api/lists?user_id=1"
```

Expected stable values after synthetic seed:

```text
status: ok
user_id: 1
total: 2
expected list ids include:
- list_1_favorites
- list_1_rewatch
```

Each synthetic list contains 5 movies.

---

## Custom List Movies

Query:

```bash
curl "http://localhost:5000/api/lists/list_1_favorites/movies"
```

Expected stable values:

```text
status: ok
list_id: list_1_favorites
total: 5
```

The response includes movie information through a MongoDB `$lookup`.

---

## Required Indexes

Required project indexes:

```text
movies.title
reviews.movie_id
reviews.user_id
```

Create indexes:

```bash
docker compose exec app python scripts/indexes/manage_indexes.py create
```

List indexes:

```bash
docker compose exec app python scripts/indexes/manage_indexes.py list
```

Expected project index names:

```text
idx_movies_title
idx_reviews_movie_id
idx_reviews_user_id
```

Drop project indexes:

```bash
docker compose exec app python scripts/indexes/manage_indexes.py drop
```

---

## Benchmark

Run the benchmark with and without indexes:

```bash
docker compose exec app python scripts/benchmark/benchmark_indexes.py --iterations 100 --warmup 10 --keep-indexes
```

Representative benchmark result from local Docker execution:

```text
movie title exact lookup:
without indexes: 2.1290 ms
with indexes:    0.2195 ms
speedup:         9.70x

reviews by movie_id:
without indexes: 20.9431 ms
with indexes:    0.5396 ms
speedup:         38.81x

reviews by user_id:
without indexes: 20.3860 ms
with indexes:    0.4519 ms
speedup:         45.11x

movie detail aggregation with lookup:
without indexes: 21.0798 ms
with indexes:    0.6217 ms
speedup:         33.91x
```

The benchmark compares:

```text
movie title exact lookup
reviews by movie_id
reviews by user_id
movie detail aggregation with lookup
```

The benchmark is a lightweight local micro-benchmark for academic verification, not a production load test.