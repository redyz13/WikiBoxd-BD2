import argparse
import csv
import os
import time
import urllib.request
import zipfile
from pathlib import Path

from pymongo import MongoClient, ReplaceOne


DATASET_URL = os.getenv(
    "MOVIELENS_URL",
    "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip",
)

RAW_DIR = Path("data/raw")
DATASET_DIR = RAW_DIR / "ml-latest-small"
ZIP_PATH = RAW_DIR / "ml-latest-small.zip"

DEFAULT_MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017/")
DEFAULT_DB_NAME = os.getenv("MONGO_DB", "wikiboxd")


def wait_for_mongo(client: MongoClient, retries: int = 20, delay: float = 1.0) -> None:
    for attempt in range(1, retries + 1):
        try:
            client.admin.command("ping")
            return
        except Exception:
            if attempt == retries:
                raise
            print(f"Waiting for MongoDB... attempt {attempt}/{retries}")
            time.sleep(delay)


def ensure_dataset() -> None:
    movies_path = DATASET_DIR / "movies.csv"
    ratings_path = DATASET_DIR / "ratings.csv"

    if movies_path.exists() and ratings_path.exists():
        print("MovieLens dataset already available.")
        return

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    print("Downloading MovieLens Latest Small dataset...")
    urllib.request.urlretrieve(DATASET_URL, ZIP_PATH)

    print("Extracting dataset...")
    with zipfile.ZipFile(ZIP_PATH, "r") as zip_ref:
        zip_ref.extractall(RAW_DIR)

    print("Dataset ready.")


def read_csv(path: Path):
    with path.open("r", encoding="utf-8") as file:
        yield from csv.DictReader(file)


def bulk_upsert(collection, operations, batch_size: int = 1000) -> None:
    batch = []

    for operation in operations:
        batch.append(operation)

        if len(batch) >= batch_size:
            collection.bulk_write(batch, ordered=False)
            batch.clear()

    if batch:
        collection.bulk_write(batch, ordered=False)


def import_movies(db) -> int:
    def operations():
        for row in read_csv(DATASET_DIR / "movies.csv"):
            movie_id = int(row["movieId"])
            genres = [] if row["genres"] == "(no genres listed)" else row["genres"].split("|")

            document = {
                "_id": movie_id,
                "title": row["title"],
                "genres": genres,
            }

            yield ReplaceOne({"_id": movie_id}, document, upsert=True)

    bulk_upsert(db.movies, operations())
    return db.movies.count_documents({})


def import_users(db) -> int:
    user_ids = set()

    for row in read_csv(DATASET_DIR / "ratings.csv"):
        user_ids.add(int(row["userId"]))

    tags_path = DATASET_DIR / "tags.csv"
    if tags_path.exists():
        for row in read_csv(tags_path):
            user_ids.add(int(row["userId"]))

    def operations():
        for user_id in sorted(user_ids):
            document = {
                "_id": user_id,
                "username": f"user_{user_id}",
            }

            yield ReplaceOne({"_id": user_id}, document, upsert=True)

    bulk_upsert(db.users, operations())
    return db.users.count_documents({})


def import_reviews(db) -> int:
    def operations():
        for row in read_csv(DATASET_DIR / "ratings.csv"):
            user_id = int(row["userId"])
            movie_id = int(row["movieId"])
            review_id = f"{user_id}_{movie_id}"

            document = {
                "_id": review_id,
                "user_id": user_id,
                "movie_id": movie_id,
                "rating": float(row["rating"]),
                "review_text": "",
                "timestamp": int(row["timestamp"]),
            }

            yield ReplaceOne({"_id": review_id}, document, upsert=True)

    bulk_upsert(db.reviews, operations())
    return db.reviews.count_documents({})


def validate_import(db) -> None:
    movies_count = db.movies.count_documents({})
    users_count = db.users.count_documents({})
    reviews_count = db.reviews.count_documents({})

    print("Validation results:")
    print(f"movies: {movies_count}")
    print(f"users: {users_count}")
    print(f"reviews: {reviews_count}")

    if movies_count == 0 or users_count == 0 or reviews_count == 0:
        raise RuntimeError("Validation failed: one or more imported collections are empty.")

    print("Validation completed successfully.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Import MovieLens data into MongoDB.")
    parser.add_argument("--drop", action="store_true", help="Drop imported collections before loading data.")
    parser.add_argument("--validate-only", action="store_true", help="Only validate imported collection counts.")
    parser.add_argument("--mongo-uri", default=DEFAULT_MONGO_URI)
    parser.add_argument("--db-name", default=DEFAULT_DB_NAME)

    args = parser.parse_args()

    client = MongoClient(args.mongo_uri)
    wait_for_mongo(client)

    db = client[args.db_name]

    if args.validate_only:
        validate_import(db)
        return

    ensure_dataset()

    if args.drop:
        print("Dropping existing imported collections...")
        db.movies.drop()
        db.users.drop()
        db.reviews.drop()

    print("Importing movies...")
    movies_count = import_movies(db)

    print("Importing users...")
    users_count = import_users(db)

    print("Importing reviews...")
    reviews_count = import_reviews(db)

    print("Import completed.")
    print(f"movies: {movies_count}")
    print(f"users: {users_count}")
    print(f"reviews: {reviews_count}")

    validate_import(db)


if __name__ == "__main__":
    main()