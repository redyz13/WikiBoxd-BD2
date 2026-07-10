# 🎬 WikiBoxd — NoSQL Movie Platform

## 📌 Overview

**WikiBoxd** is a NoSQL web application inspired by *Letterboxd*, developed for the *Basi di Dati II* course.

The project focuses on modeling and implementing a movie-oriented platform with **MongoDB**, using the public **MovieLens Latest Small** dataset and extending it with synthetic application data.

WikiBoxd supports:

* movie catalog browsing and search
* movie detail pages with reviews
* review CRUD operations
* user watchlists
* custom movie lists
* REST APIs
* a minimal Bootstrap-based UI
* MongoDB indexes and lightweight query benchmarks

---

## 🧠 Dataset

The project uses the **MovieLens Latest Small dataset** by GroupLens:

https://grouplens.org/datasets/movielens/latest/

MovieLens provides:

* users
* movies
* ratings
* tags
* external movie identifiers

Since MovieLens does not provide full cinematic metadata such as posters, directors, cast or plot summaries, WikiBoxd extends the dataset with synthetic data for:

* textual reviews
* watchlists
* custom lists
* movie-list relationships

Posters and richer movie metadata are considered optional future work.

---

## 🗄️ Database Design

WikiBoxd uses MongoDB with a document-oriented model.

Main collections:

* `users`
* `movies`
* `reviews`
* `watchlist`
* `lists`
* `list_movies`

The main modeling approach is **referencing**. Documents store identifiers that reference documents in other collections.

Main references:

* `reviews.user_id` → `users._id`
* `reviews.movie_id` → `movies._id`
* `watchlist.user_id` → `users._id`
* `watchlist.movie_id` → `movies._id`
* `lists.user_id` → `users._id`
* `list_movies.list_id` → `lists._id`
* `list_movies.movie_id` → `movies._id`

Selective denormalization is used only where useful for simplifying reads or improving performance.

The full schema is documented in:

```text
docs/schema.md
```

---

## 🔗 Queries and Aggregations

The project uses MongoDB aggregation pipelines to build composite views.

Implemented examples include:

* movie detail with related reviews
* user watchlist with movie information
* custom lists with movie counts
* custom list details with movie information

The movie detail query uses `$lookup`, satisfying the required join-like operation between collections.

Golden query outputs for manual verification are documented in:

```text
docs/query_outputs.md
```

---

## 🖥️ Stack

* **Database:** MongoDB Community
* **Backend:** Python + Flask
* **Frontend:** HTML, CSS, Bootstrap
* **Environment:** Docker Compose
* **Architecture:** local single-node MongoDB setup
* **Benchmarking:** Python scripts over representative MongoDB queries

The project does not use sharding, replica sets, cloud clusters or secondary databases.

---

## 🐳 Running the Project

Start the application:

```bash
docker compose up -d --build
```

The application is available at:

```text
http://localhost:5000
```

Stop the environment:

```bash
docker compose down
```

Remove containers and database volume:

```bash
docker compose down -v
```

---

## 📥 Data Import and Seed

Import MovieLens data:

```bash
docker compose exec app python scripts/import/import_movielens.py --drop
```

Validate imported data:

```bash
docker compose exec app python scripts/import/import_movielens.py --validate-only
```

Generate synthetic WikiBoxd data:

```bash
docker compose exec app python scripts/seed/seed_synthetic_data.py --drop
```

Validate generated data:

```bash
docker compose exec app python scripts/seed/seed_synthetic_data.py --validate-only
```

Expected dataset size after import and seed:

* `movies`: 9742
* `users`: 610
* `reviews`: 100836
* `watchlist`: 6100
* `lists`: 1220
* `list_movies`: 6100

Raw and processed dataset files are ignored by Git.

---

## 🔌 REST API

Base endpoints:

```text
GET /api/health
GET /api/stats
```

Movie endpoints:

```text
GET /api/movies
GET /api/movies?search=Toy
GET /api/movies/<movie_id>
```

Review endpoints:

```text
GET    /api/reviews
POST   /api/reviews
PUT    /api/reviews/<review_id>
DELETE /api/reviews/<review_id>
```

Watchlist endpoints:

```text
GET    /api/watchlist?user_id=<user_id>
POST   /api/watchlist
DELETE /api/watchlist/<entry_id>
```

Custom list endpoints:

```text
GET    /api/lists?user_id=<user_id>
POST   /api/lists
PUT    /api/lists/<list_id>
DELETE /api/lists/<list_id>

GET    /api/lists/<list_id>/movies
POST   /api/lists/<list_id>/movies
DELETE /api/lists/<list_id>/movies/<movie_id>
```

Example review creation:

```powershell
curl.exe -X POST "http://localhost:5000/api/reviews" `
  -H "Content-Type: application/json" `
  -d '{ "user_id": 1, "movie_id": 117867, "rating": 4.5, "review_text": "Manual API test review." }'
```

Example watchlist insertion:

```powershell
curl.exe -X POST "http://localhost:5000/api/watchlist" `
  -H "Content-Type: application/json" `
  -d '{ "user_id": 1, "movie_id": 117867 }'
```

Example custom list creation:

```powershell
curl.exe -X POST "http://localhost:5000/api/lists" `
  -H "Content-Type: application/json" `
  -d '{ "user_id": 1, "name": "Manual Test List", "description": "Created from API test." }'
```

---

## 🖼️ Web UI

WikiBoxd includes a minimal Bootstrap UI.

Main pages:

```text
/movies
/movies/1251?user_id=1
/users/1
```

The movie catalog supports:

* browsing movies
* live title search
* navigation to movie detail pages

The movie detail page supports:

* viewing movie information
* viewing reviews
* creating a review
* adding the movie to the current user's watchlist
* adding the movie to a custom list

The user dashboard supports:

* viewing and editing the watchlist
* viewing custom lists
* creating and deleting custom lists
* adding and removing movies from custom lists

The UI currently uses a demo user selected through the URL:

```text
/movies/1251?user_id=1
/movies/1251?user_id=2
/users/1
/users/2
```

A full login/token authentication flow is not implemented in the current version and is documented as future work.

---

## ⚙️ Indexes and Benchmark

WikiBoxd defines MongoDB indexes on the required fields:

* `movies.title`
* `reviews.movie_id`
* `reviews.user_id`

Manage indexes:

```bash
docker compose exec app python scripts/indexes/manage_indexes.py create
docker compose exec app python scripts/indexes/manage_indexes.py list
docker compose exec app python scripts/indexes/manage_indexes.py drop
```

Run the benchmark with and without indexes:

```bash
docker compose exec app python scripts/benchmark/benchmark_indexes.py --iterations 100 --warmup 10 --keep-indexes
```

The benchmark compares representative queries:

* movie title lookup
* reviews by movie
* reviews by user
* movie detail aggregation with `$lookup`

The benchmark is intended as a lightweight local micro-benchmark for academic verification, not as a production load test.

---

## 📚 Additional Documentation

Additional project documentation is available in:

* `docs/schema.md`
* `docs/query_outputs.md`
* `docs/requirements_checklist.md`
* `docs/theoretical_notes.md`
* `docs/demo_checklist.md`
* `docs/ai_usage.md`

These files cover the database schema, golden query outputs, requirement coverage, BASE/CAP notes, demo flow and AI usage note.

---

## 🧪 Verification

The project has been manually verified through Docker Compose using API calls and browser interactions.

Verified areas:

* Docker startup
* MongoDB connection
* MovieLens import
* synthetic data generation
* movie catalog and search
* movie detail aggregation with `$lookup`
* review CRUD
* watchlist operations
* custom list operations
* index creation, listing and removal
* benchmark execution with and without indexes
* movie catalog UI
* movie detail UI
* user dashboard UI

---

## 🚧 Future Work

Possible future extensions:

* full login/token authentication flow
* real movie posters
* external metadata from TMDb or IMDb
* director, cast, runtime and overview fields
* extended automated tests
* advanced performance experiments

---

## 👥 Credits

WikiBoxd was developed as a university project for the *Basi di Dati II* course.

The project uses the public MovieLens dataset by GroupLens and extends it with synthetic data for educational purposes.