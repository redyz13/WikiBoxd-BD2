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
├── app/                  # Flask application
│   ├── app.py
│   ├── Dockerfile
│   ├── db/
│   │   ├── __init__.py
│   │   └── connection.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── health_routes.py
│   │   └── movie_routes.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── movie_service.py
│   │   └── stats_service.py
│   └── utils/
│       ├── __init__.py
│       └── request_args.py
├── data/                 # Dataset folder; raw files are ignored by Git
├── docs/                 # Project documentation
│   └── schema.md
├── notebooks/            # Data exploration and prototyping
├── scripts/              # Import, seed, and utility scripts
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

### 1️⃣ Build and start the application

From the project root, run:

```bash
docker compose up --build
```

This command starts:

* `mongo` → MongoDB database
* `app` → WikiBoxd Flask application

The application will be available at:

```text
http://localhost:5000
```

---

### 2️⃣ Stop the application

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

The Flask backend exposes basic API endpoints for manual verification.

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

Verified response:

```json
{
  "limit": 5,
  "movies": [
    {
      "_id": 117867,
      "genres": [
        "Action",
        "Drama",
        "Thriller",
        "War"
      ],
      "title": "'71 (2014)"
    },
    {
      "_id": 97757,
      "genres": [
        "Action",
        "Adventure",
        "Comedy",
        "Documentary",
        "Fantasy"
      ],
      "title": "'Hellboy': The Seeds of Creation (2004)"
    },
    {
      "_id": 26564,
      "genres": [
        "Drama",
        "Musical"
      ],
      "title": "'Round Midnight (1986)"
    },
    {
      "_id": 27751,
      "genres": [
        "Drama",
        "Horror",
        "Mystery",
        "Thriller"
      ],
      "title": "'Salem's Lot (2004)"
    },
    {
      "_id": 779,
      "genres": [
        "Drama",
        "Romance"
      ],
      "title": "'Til There Was You (1997)"
    }
  ],
  "page": 1,
  "status": "ok",
  "total": 9742
}
```

### Movie search

```bash
curl "http://localhost:5000/api/movies?search=Toy&limit=5"
```

Verified response:

```json
{
  "limit": 5,
  "movies": [
    {
      "_id": 3086,
      "genres": [
        "Children",
        "Comedy",
        "Fantasy",
        "Musical"
      ],
      "title": "Babes in Toyland (1934)"
    },
    {
      "_id": 2017,
      "genres": [
        "Children",
        "Fantasy",
        "Musical"
      ],
      "title": "Babes in Toyland (1961)"
    },
    {
      "_id": 5843,
      "genres": [
        "Action",
        "Drama"
      ],
      "title": "Toy Soldiers (1991)"
    },
    {
      "_id": 1,
      "genres": [
        "Adventure",
        "Animation",
        "Children",
        "Comedy",
        "Fantasy"
      ],
      "title": "Toy Story (1995)"
    },
    {
      "_id": 3114,
      "genres": [
        "Adventure",
        "Animation",
        "Children",
        "Comedy",
        "Fantasy"
      ],
      "title": "Toy Story 2 (1999)"
    }
  ],
  "page": 1,
  "status": "ok",
  "total": 8
}
```

### Movie detail with reviews

```bash
curl "http://localhost:5000/api/movies/1?review_limit=3"
```

This endpoint uses MongoDB `$lookup` to combine a movie with related reviews.

Verified response:

```json
{
  "movie": {
    "_id": 1,
    "average_rating": 3.9209302325581397,
    "genres": [
      "Adventure",
      "Animation",
      "Children",
      "Comedy",
      "Fantasy"
    ],
    "review_count": 215,
    "reviews": [
      {
        "_id": "1_1",
        "rating": 4.0,
        "review_text": "Enjoyable overall, with some scenes that work very well.",
        "timestamp": 964982703,
        "user_id": 1
      },
      {
        "_id": "5_1",
        "rating": 4.0,
        "review_text": "A solid viewing experience and a movie worth recommending.",
        "timestamp": 847434962,
        "user_id": 5
      },
      {
        "_id": "7_1",
        "rating": 4.5,
        "review_text": "One of the most enjoyable entries in my watch history.",
        "timestamp": 1106635946,
        "user_id": 7
      }
    ],
    "title": "Toy Story (1995)"
  },
  "status": "ok"
}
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