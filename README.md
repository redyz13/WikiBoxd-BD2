# 🎬 WikiBoxd — NoSQL Movie Platform

## 📌 Overview

**WikiBoxd** is a NoSQL-based web application inspired by platforms like *Letterboxd*, designed for managing and exploring movie-related content.

The project is developed as part of the *Basi di Dati II* course and focuses on modeling and implementing a data-intensive system using **MongoDB**.

The application allows users to interact with a movie catalog and associated data, supporting typical operations found in content management platforms.

---

## 🧠 Dataset

The project is based on the **MovieLens Latest Small dataset**, provided by the GroupLens Research Group:  
https://grouplens.org/datasets/movielens/latest/

The dataset includes:

* users (`userId`)
* movies (`movieId`, `title`, `genres`)
* ratings (`userId`, `movieId`, `rating`, `timestamp`)
* tags (`userId`, `movieId`, `tag`, `timestamp`)

To better simulate a real-world scenario, the dataset is extended with additional synthetic data.

---

## 🗄️ Database Design

The system follows a **document-oriented model** using MongoDB.

### Collections

* **Users**
* **Movies**
* **Reviews**
* **Watchlist**
* **Lists**
* **List_Movies**

### Design Approach

* Relationships between collections are handled through referencing
* Selective denormalization is applied when beneficial for performance
* Aggregation pipelines (`$lookup`) are used to combine data across collections

---

## 📑 Schema Documentation

The MongoDB collection model is documented in:

```text
docs/schema.md
```

The schema documentation describes collections, fields, references, identifier mappings and modeling choices.

---

## 🔗 Queries & Data Access

The system supports operations that combine data from multiple collections, enabling the construction of composite views and aggregated results.

The movie detail endpoint uses a MongoDB aggregation pipeline with `$lookup` to combine movie documents with related reviews.

---

## 🖥️ Application Stack

* **Database:** MongoDB
* **Backend:** Flask (Python)
* **Frontend:** HTML + CSS + Bootstrap
* **Containerization:** Docker Compose
* **Data Processing:** Jupyter Notebook + Python scripts

---

## 📂 Project Structure

```text
WikiBoxd-BD2/
├── app/
│   ├── app.py
│   ├── Dockerfile
│   ├── db/
│   │   ├── __init__.py
│   │   └── connection.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── health_routes.py
│   │   ├── movie_routes.py
│   │   ├── review_routes.py
│   │   └── ui_routes.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── movie_service.py
│   │   ├── review_service.py
│   │   └── stats_service.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── movies.html
│   │   └── movie_detail.html
│   └── utils/
│       ├── __init__.py
│       └── request_args.py
├── data/
├── docs/
│   └── schema.md
├── notebooks/
├── scripts/
│   ├── import/
│   │   └── import_movielens.py
│   └── seed/
│       └── seed_synthetic_data.py
├── docker-compose.yml
├── README.md
└── requirements.txt
```

---

## 🔄 Development Workflow

The project follows a Git-based workflow using issues, branches, pull requests, and reviews, as required by the course.

Each change is developed on a dedicated branch and delivered through a pull request linked to an issue.

---

## 🐳 Running WikiBoxd with Docker

### Build and start the application

From the project root, run:

```bash
docker compose up --build
```

This command starts:

* `mongo` → MongoDB database
* `app` → WikiBoxd Flask application

The application is available at:

```text
http://localhost:5000
```

### Stop the application

```bash
docker compose down
```

To remove containers and volumes:

```bash
docker compose down -v
```

---

## 📥 Importing MovieLens Data

After starting the Docker environment, run:

```bash
docker compose exec app python scripts/import/import_movielens.py --drop
```

This command downloads the MovieLens Latest Small dataset and imports the initial MovieLens data into MongoDB.

Imported collections:

* `movies`
* `users`
* `reviews`

To validate the imported data, run:

```bash
docker compose exec app python scripts/import/import_movielens.py --validate-only
```

Verified imported collection counts:

```text
movies: 9742
users: 610
reviews: 100836
```

Raw dataset files are ignored by Git through:

```text
data/raw/
data/processed/
```

---

## 🌱 Generating Synthetic WikiBoxd Data

After importing the MovieLens dataset, generate synthetic WikiBoxd data with:

```bash
docker compose exec app python scripts/seed/seed_synthetic_data.py --drop
```

This command enriches the imported dataset with application-specific data.

Generated data:

* synthetic `review_text` values for imported reviews
* `watchlist` entries
* custom `lists`
* `list_movies` relationships

To validate the generated synthetic data, run:

```bash
docker compose exec app python scripts/seed/seed_synthetic_data.py --validate-only
```

Verified generated data counts:

```text
reviews with text: 100836
watchlist: 6100
lists: 1220
list_movies: 6100
```

---

## 🔌 Base API Endpoints

### Health check

```bash
curl http://localhost:5000/api/health
```

Verified response:

```json
{
  "database": "wikiboxd",
  "mongo_connected": true,
  "status": "ok"
}
```

### Collection statistics

```bash
curl http://localhost:5000/api/stats
```

Verified response after MovieLens import and synthetic seed:

```json
{
  "collections": {
    "list_movies": 6100,
    "lists": 1220,
    "movies": 9742,
    "reviews": 100836,
    "users": 610,
    "watchlist": 6100
  },
  "database": "wikiboxd",
  "status": "ok"
}
```

---

## 🎞️ Movie API Endpoints

### Movie catalog

```bash
curl "http://localhost:5000/api/movies?page=1&limit=5"
```

This endpoint returns a paginated movie catalog.

### Movie search

```bash
curl "http://localhost:5000/api/movies?search=Toy&limit=5"
```

Verified search result count for `Toy`:

```text
total: 8
```

### Movie detail with reviews

```bash
curl "http://localhost:5000/api/movies/1?review_limit=3"
```

This endpoint uses MongoDB `$lookup` to combine a movie with related reviews.

Verified response includes:

```text
title: Toy Story (1995)
review_count: 215
average_rating: 3.9209302325581397
reviews: 3 returned with review_limit=3
```

### Movie not found

```bash
curl "http://localhost:5000/api/movies/999999999"
```

Verified response:

```json
{
  "error": "Movie not found",
  "status": "error"
}
```

---

## ✍️ Review API Endpoints

The backend exposes CRUD operations for reviews.

### Read reviews

```bash
curl "http://localhost:5000/api/reviews?movie_id=1&limit=3"
```

Verified response includes:

```text
status: ok
total: 215
reviews returned: 3
```

### Create review

PowerShell example:

```powershell
curl.exe -X POST "http://localhost:5000/api/reviews" `
  -H "Content-Type: application/json" `
  -d '{ "user_id": 1, "movie_id": 117867, "rating": 4.5, "review_text": "Manual API test review." }'
```

Verified response:

```json
{
  "review": {
    "_id": "1_117867",
    "movie_id": 117867,
    "rating": 4.5,
    "review_text": "Manual API test review.",
    "user_id": 1
  },
  "status": "ok"
}
```

### Update review

```powershell
curl.exe -X PUT "http://localhost:5000/api/reviews/1_117867" `
  -H "Content-Type: application/json" `
  -d '{ "rating": 4.0, "review_text": "Updated manual API test review." }'
```

Verified response:

```json
{
  "review": {
    "_id": "1_117867",
    "movie_id": 117867,
    "rating": 4.0,
    "review_text": "Updated manual API test review.",
    "user_id": 1
  },
  "status": "ok"
}
```

### Delete review

```bash
curl.exe -X DELETE "http://localhost:5000/api/reviews/1_117867"
```

Verified response:

```json
{
  "deleted": true,
  "review_id": "1_117867",
  "status": "ok"
}
```

---

## 🖼️ Minimal Web UI

WikiBoxd includes a minimal Bootstrap-based UI for manual interaction with the database.

### Movie catalog page

```text
http://localhost:5000/movies
```

The page supports:

* movie browsing
* title search
* limit selection
* navigation to movie detail pages

### Movie detail page

```text
http://localhost:5000/movies/117867
```

The page shows:

* movie title
* genres
* average rating
* review count
* existing reviews
* a form to create a new review

Verified UI operation:

```text
Created a review for user_id=1 and movie_id=117867 from the movie detail page.
```

The test review was removed after verification through the review delete API.

---