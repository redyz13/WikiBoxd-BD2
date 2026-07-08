import argparse
import hashlib
import os
import time
from typing import Iterable

from pymongo import MongoClient, ReplaceOne, UpdateOne


DEFAULT_MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017/")
DEFAULT_DB_NAME = os.getenv("MONGO_DB", "wikiboxd")

REVIEW_TEMPLATES = {
    "excellent": [
        "A memorable movie with strong direction and engaging scenes.",
        "One of the most enjoyable entries in my watch history.",
        "A very solid film with great pacing and memorable moments.",
    ],
    "good": [
        "A good movie with several interesting ideas.",
        "Enjoyable overall, with some scenes that work very well.",
        "A solid viewing experience and a movie worth recommending.",
    ],
    "average": [
        "An average movie with both strengths and weaknesses.",
        "Some parts are interesting, while others feel less effective.",
        "A decent film, although not especially memorable.",
    ],
    "weak": [
        "The movie has a few good ideas, but the execution is uneven.",
        "Not completely bad, but it did not fully work for me.",
        "A weak viewing experience with limited memorable moments.",
    ],
    "poor": [
        "This movie was difficult to enjoy and felt underwhelming.",
        "The film did not meet my expectations.",
        "A disappointing movie with few engaging elements.",
    ],
}

LIST_TEMPLATES = [
    {
        "suffix": "favorites",
        "name": "Personal favorites",
        "description": "A synthetic list of movies selected as personal favorites.",
    },
    {
        "suffix": "rewatch",
        "name": "Movies to rewatch",
        "description": "A synthetic list of movies that the user may want to revisit.",
    },
]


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


def chunked(items: Iterable, size: int):
    batch = []

    for item in items:
        batch.append(item)

        if len(batch) >= size:
            yield batch
            batch = []

    if batch:
        yield batch


def require_imported_data(db) -> None:
    users_count = db.users.count_documents({})
    movies_count = db.movies.count_documents({})
    reviews_count = db.reviews.count_documents({})

    if users_count == 0 or movies_count == 0 or reviews_count == 0:
        raise RuntimeError(
            "Seed failed: users, movies and reviews must be imported before generating synthetic data."
        )


def review_bucket(rating: float) -> str:
    if rating >= 4.5:
        return "excellent"

    if rating >= 3.5:
        return "good"

    if rating >= 2.5:
        return "average"

    if rating >= 1.5:
        return "weak"

    return "poor"


def generate_review_text(review_id: str, rating: float, seed: int) -> str:
    bucket = review_bucket(rating)
    templates = REVIEW_TEMPLATES[bucket]

    digest = hashlib.sha256(f"{seed}_{review_id}".encode("utf-8")).hexdigest()
    index = int(digest, 16) % len(templates)

    return templates[index]


def enrich_reviews(db, seed: int, batch_size: int = 1000) -> int:
    operations = []

    cursor = db.reviews.find(
        {},
        {
            "_id": 1,
            "rating": 1,
        },
    )

    updated = 0

    for review in cursor:
        review_id = review["_id"]
        rating = float(review["rating"])
        review_text = generate_review_text(review_id, rating, seed)

        operations.append(
            UpdateOne(
                {"_id": review_id},
                {"$set": {"review_text": review_text}},
            )
        )

        if len(operations) >= batch_size:
            result = db.reviews.bulk_write(operations, ordered=False)
            updated += result.modified_count
            operations.clear()

    if operations:
        result = db.reviews.bulk_write(operations, ordered=False)
        updated += result.modified_count

    return updated


def load_ids(db):
    user_ids = [user["_id"] for user in db.users.find({}, {"_id": 1}).sort("_id", 1)]
    movie_ids = [movie["_id"] for movie in db.movies.find({}, {"_id": 1}).sort("_id", 1)]

    if not user_ids or not movie_ids:
        raise RuntimeError("Seed failed: users and movies collections cannot be empty.")

    return user_ids, movie_ids


def deterministic_movie_selection(movie_ids, start: int, amount: int):
    selected = []
    total_movies = len(movie_ids)

    for offset in range(amount):
        selected.append(movie_ids[(start + offset) % total_movies])

    return selected


def seed_watchlist(db, user_ids, movie_ids, entries_per_user: int) -> int:
    operations = []

    for user_index, user_id in enumerate(user_ids):
        start = (user_index * entries_per_user) % len(movie_ids)
        selected_movies = deterministic_movie_selection(movie_ids, start, entries_per_user)

        for movie_id in selected_movies:
            document = {
                "_id": f"{user_id}_{movie_id}",
                "user_id": user_id,
                "movie_id": movie_id,
            }

            operations.append(
                ReplaceOne(
                    {"_id": document["_id"]},
                    document,
                    upsert=True,
                )
            )

    for batch in chunked(operations, 1000):
        db.watchlist.bulk_write(batch, ordered=False)

    return db.watchlist.count_documents({})


def seed_lists(db, user_ids, lists_per_user: int) -> int:
    operations = []

    for user_id in user_ids:
        for list_index in range(lists_per_user):
            template = LIST_TEMPLATES[list_index % len(LIST_TEMPLATES)]
            list_id = f"list_{user_id}_{template['suffix']}"

            document = {
                "_id": list_id,
                "user_id": user_id,
                "name": template["name"],
                "description": template["description"],
            }

            operations.append(
                ReplaceOne(
                    {"_id": list_id},
                    document,
                    upsert=True,
                )
            )

    for batch in chunked(operations, 1000):
        db.lists.bulk_write(batch, ordered=False)

    return db.lists.count_documents({})


def seed_list_movies(db, user_ids, movie_ids, lists_per_user: int, movies_per_list: int) -> int:
    operations = []

    for user_index, user_id in enumerate(user_ids):
        for list_index in range(lists_per_user):
            template = LIST_TEMPLATES[list_index % len(LIST_TEMPLATES)]
            list_id = f"list_{user_id}_{template['suffix']}"

            start = ((user_index * lists_per_user + list_index) * movies_per_list) % len(movie_ids)
            selected_movies = deterministic_movie_selection(movie_ids, start, movies_per_list)

            for movie_id in selected_movies:
                document = {
                    "_id": f"{list_id}_{movie_id}",
                    "list_id": list_id,
                    "movie_id": movie_id,
                }

                operations.append(
                    ReplaceOne(
                        {"_id": document["_id"]},
                        document,
                        upsert=True,
                    )
                )

    for batch in chunked(operations, 1000):
        db.list_movies.bulk_write(batch, ordered=False)

    return db.list_movies.count_documents({})


def validate_seed(db) -> None:
    reviews_with_text = db.reviews.count_documents({"review_text": {"$ne": ""}})
    watchlist_count = db.watchlist.count_documents({})
    lists_count = db.lists.count_documents({})
    list_movies_count = db.list_movies.count_documents({})

    print("Validation results:")
    print(f"reviews with text: {reviews_with_text}")
    print(f"watchlist: {watchlist_count}")
    print(f"lists: {lists_count}")
    print(f"list_movies: {list_movies_count}")

    if reviews_with_text == 0:
        raise RuntimeError("Validation failed: no reviews were enriched with synthetic text.")

    if watchlist_count == 0:
        raise RuntimeError("Validation failed: watchlist collection is empty.")

    if lists_count == 0:
        raise RuntimeError("Validation failed: lists collection is empty.")

    if list_movies_count == 0:
        raise RuntimeError("Validation failed: list_movies collection is empty.")

    print("Validation completed successfully.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic WikiBoxd data.")
    parser.add_argument("--mongo-uri", default=DEFAULT_MONGO_URI)
    parser.add_argument("--db-name", default=DEFAULT_DB_NAME)
    parser.add_argument("--drop", action="store_true", help="Drop generated collections before seeding.")
    parser.add_argument("--validate-only", action="store_true", help="Only validate generated synthetic data.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--watchlist-size", type=int, default=10)
    parser.add_argument("--lists-per-user", type=int, default=2)
    parser.add_argument("--movies-per-list", type=int, default=5)

    args = parser.parse_args()

    client = MongoClient(args.mongo_uri)
    wait_for_mongo(client)

    db = client[args.db_name]

    if args.validate_only:
        validate_seed(db)
        return

    require_imported_data(db)

    if args.drop:
        print("Dropping generated collections...")
        db.watchlist.drop()
        db.lists.drop()
        db.list_movies.drop()

    user_ids, movie_ids = load_ids(db)

    print("Enriching reviews with synthetic text...")
    enriched_reviews = enrich_reviews(db, args.seed)

    print("Generating watchlist entries...")
    watchlist_count = seed_watchlist(db, user_ids, movie_ids, args.watchlist_size)

    print("Generating custom lists...")
    lists_count = seed_lists(db, user_ids, args.lists_per_user)

    print("Generating list-movie relationships...")
    list_movies_count = seed_list_movies(
        db,
        user_ids,
        movie_ids,
        args.lists_per_user,
        args.movies_per_list,
    )

    print("Synthetic data generation completed.")
    print(f"reviews updated: {enriched_reviews}")
    print(f"watchlist: {watchlist_count}")
    print(f"lists: {lists_count}")
    print(f"list_movies: {list_movies_count}")

    validate_seed(db)


if __name__ == "__main__":
    main()