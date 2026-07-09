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
│   └── db/
│       ├── __init__.py
│       └── connection.py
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