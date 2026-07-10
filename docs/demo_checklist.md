# WikiBoxd — Demo Checklist

This checklist can be used during the final project demo.

## 1. Start Environment

Run Docker Compose and verify that the application is available at `http://localhost:5000`.

## 2. Import and Seed Data

Run the MovieLens import script, then run the synthetic data seed script.

Expected final counts:

- `movies`: 9742
- `users`: 610
- `reviews`: 100836
- `watchlist`: 6100
- `lists`: 1220
- `list_movies`: 6100

## 3. Show Database Model

Open `docs/schema.md` and explain the six collections.

Main modeling choice: referencing between collections, with selective denormalization only where useful.

## 4. Show API

Demonstrate:

- movie catalog endpoint
- movie detail endpoint with `$lookup`
- review CRUD
- watchlist operations
- custom list operations

## 5. Show UI

Open:

- `/movies`
- `/movies/1251?user_id=1`
- `/users/1`

Show catalog search, movie details, review creation, watchlist actions and custom list actions.

## 6. Show Indexes

Run the index management script to create and list indexes.

Required indexes:

- `movies.title`
- `reviews.movie_id`
- `reviews.user_id`

## 7. Show Benchmark

Run the benchmark script and explain the comparison between queries with and without indexes.

The benchmark is a local micro-benchmark, not a production load test.

## 8. Explain Theory

Briefly discuss:

- BASE properties
- CAP theorem
- why CAP is mostly theoretical here because WikiBoxd uses a single-node MongoDB setup

## 9. Mention Limitations

Current limitations:

- no real movie posters
- no external metadata such as director or cast
- no full authentication system
- no distributed MongoDB topology

These are documented as future work.