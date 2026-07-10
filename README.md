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
* optional movie metadata and poster enrichment
* review-based catalog sorting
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

WikiBoxd uses MovieLens as the base dataset and extends it with synthetic application data for:

* textual reviews
* watchlists
* custom lists
* movie-list relationships

MovieLens external identifiers are also used to optionally enrich movies with metadata from TMDb, such as:

* posters
* director
* cast
* runtime
* overview
* release year

The TMDb enrichment is optional and used only to improve the visual quality of the local demo. MovieLens remains the base dataset of the project.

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

Optional TMDb enrichment adds metadata fields to documents in the `movies` collection, such as `poster_url`, `director`, `cast`, `runtime`, `overview`, `tmdb_id` and `imdb_id`. These fields do not replace the MovieLens data model; they only enrich the movie catalog for the demo.

The full schema is documented in:

```text
docs/schema.md
```

---

## 🔗 Queries and Aggregations

The project uses MongoDB aggregation pipelines to build composite views.

Implemented examples include:

* movie detail with related reviews
* movie catalog with review-based score
* user watchlist with movie information
* custom lists with movie counts
* custom list details with movie information

The movie detail query uses `$lookup`, satisfying the required join-like operation between collections.

The catalog also supports review-based sorting. The default `score` is computed from review statistics:

```text
score = average_rating * log10(review_count + 1)
```

This ranking considers both the average rating and the number of reviews, avoiding a ranking based only on isolated high ratings.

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
* **Optional metadata source:** TMDb API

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

## 🔐 Environment Variables

WikiBoxd can optionally load local environment variables from a `.env` file.

Example `.env`:

```env
TMDB_ACCESS_TOKEN=
TMDB_API_KEY=
```

The recommended TMDb authentication method is the long **API Read Access Token**:

```env
TMDB_ACCESS_TOKEN=your_tmdb_read_access_token
TMDB_API_KEY=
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

## 🖼️ Optional Movie Metadata Enrichment

WikiBoxd includes an optional script to enrich MovieLens movies using external identifiers and TMDb metadata.

Import MovieLens external identifiers only:

```bash
docker compose exec app python scripts/metadata/enrich_movie_metadata.py --links-only
```

Enrich a limited number of movies with TMDb metadata:

```bash
docker compose exec app python scripts/metadata/enrich_movie_metadata.py --limit 100 --delay 0.25
```

Enrich only movies selected for the local boosted demo:

```bash
docker compose exec app python scripts/metadata/enrich_movie_metadata.py --boosted-only --limit 100 --delay 0.25
```

Force refresh of already enriched movies:

```bash
docker compose exec app python scripts/metadata/enrich_movie_metadata.py --boosted-only --limit 100 --delay 0.25 --overwrite
```

Check metadata and poster coverage:

```bash
docker compose exec app python scripts/metadata/enrich_movie_metadata.py --links-only --coverage
```

The enrichment script can store optional fields such as:

* `imdb_id`
* `tmdb_id`
* `poster_url`
* `overview`
* `runtime`
* `director`
* `cast`
* `release_year`
* `metadata_source`

This enrichment is optional and intended to improve the local demo UI.

---

## 🌱 Optional Demo Review Boost

WikiBoxd includes an optional local seed script for demo purposes:

```text
scripts/seed/priority_movies.py
```

The script reads a local CSV file containing selected movies and adds synthetic high-rating reviews to matching MovieLens movies.

This is used to make selected demo movies appear near the top of the default review-based score ranking.

The local CSV should be placed in:

```text
data/local/films.csv
```

The `data/local/` folder is ignored by Git.

Dry-run matching without inserting reviews:

```bash
docker compose exec app python scripts/seed/priority_movies.py --dry-run
```

Apply demo boost:

```bash
docker compose exec app python scripts/seed/priority_movies.py --reviews-per-movie 1000 --rating 5.0
```

Restore the database by removing synthetic demo boost reviews and demo users:

```bash
docker compose exec app python scripts/seed/priority_movies.py --restore
```

The boost script only modifies the `reviews` and `users` collections using documents marked with:

```json
{
  "demo_boost": true
}
```

It does not add artificial priority fields to the `movies` collection.

For official golden outputs or benchmark verification, the boost can be removed with `--restore`.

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
GET /api/movies?sort_by=score
GET /api/movies?sort_by=rating
GET /api/movies?sort_by=title
GET /api/movies?sort_by=year
GET /api/movies?sort_by=movie_id
GET /api/movies/<movie_id>
```

Supported movie catalog sorting options:

* `score` — default ranking based on average rating and review count
* `rating` — average rating first
* `title` — alphabetical order
* `year` — newest release year first
* `movie_id` — MovieLens ID order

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

Example movie sorting:

```powershell
curl.exe "http://localhost:5000/api/movies?limit=5&sort_by=score"
curl.exe "http://localhost:5000/api/movies?limit=5&sort_by=rating"
curl.exe "http://localhost:5000/api/movies?limit=5&sort_by=title"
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

## 🖥️ Web UI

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
* sorting by score, rating, title, year or MovieLens ID
* navigation to movie detail pages
* poster-based cards when metadata is available

The movie detail page supports:

* viewing movie information
* viewing TMDb metadata when available
* viewing posters when available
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
* movie catalog sorting
* movie detail aggregation with `$lookup`
* review CRUD
* watchlist operations
* custom list operations
* optional TMDb metadata enrichment
* optional local demo review boost
* index creation, listing and removal
* benchmark execution with and without indexes
* movie catalog UI
* movie detail UI
* user dashboard UI

---

## 🚧 Future Work

Possible future extensions:

* full login/token authentication flow
* stronger authentication and authorization
* extended automated tests
* advanced performance experiments
* richer user profiles
* improved recommendation features
* production-oriented error handling and logging

---

## 👥 Credits

WikiBoxd was developed as a university project for the *Basi di Dati II* course.

The project uses the public MovieLens dataset by GroupLens and extends it with synthetic data for educational purposes.

Optional poster and metadata enrichment uses TMDb identifiers for local demo purposes.