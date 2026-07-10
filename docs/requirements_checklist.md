# WikiBoxd — Requirements Checklist

This document summarizes how WikiBoxd satisfies the main requirements of the Basi di Dati II project.

## Requirements Coverage

| Requirement | Status | Evidence |
|---|---:|---|
| MongoDB database | Done | MongoDB Community runs through Docker Compose. |
| At least 5 collections | Done | `users`, `movies`, `reviews`, `watchlist`, `lists`, `list_movies`. |
| Relationships between collections | Done | Documents reference other documents through IDs. |
| CRUD operations | Done | Reviews, watchlist entries and custom lists are managed through API/UI operations. |
| Join-like operation | Done | `$lookup` is used for movie details, watchlists and custom lists. |
| Indexes | Done | Indexes are defined on `movies.title`, `reviews.movie_id`, `reviews.user_id`. |
| Benchmark | Done | A benchmark script compares queries with and without indexes. |
| Minimal UI | Done | Flask templates and Bootstrap provide catalog, detail and user dashboard pages. |
| Replicable setup | Done | The project runs locally with Docker Compose. |
| Public dataset | Done | MovieLens Latest Small is used as the base dataset. |

## Implemented Features

WikiBoxd currently supports movie import, synthetic data generation, movie browsing, movie search, reviews, watchlists, custom lists, MongoDB aggregations, index management, benchmarks and a minimal web UI.

## Notes

The project uses a local single-node MongoDB setup. It does not use sharding, replica sets or cloud deployment.

Authentication is not fully implemented in the current version. The UI uses a demo `user_id` selected through the URL. A stronger login/token flow is considered future work.