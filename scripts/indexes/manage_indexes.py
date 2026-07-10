import argparse
import os

from pymongo import ASCENDING, MongoClient


DATABASE_NAME = os.getenv("MONGO_DATABASE", "wikiboxd")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017/")


PROJECT_INDEXES = [
    {
        "collection": "movies",
        "keys": [("title", ASCENDING)],
        "name": "idx_movies_title",
    },
    {
        "collection": "reviews",
        "keys": [("movie_id", ASCENDING)],
        "name": "idx_reviews_movie_id",
    },
    {
        "collection": "reviews",
        "keys": [("user_id", ASCENDING)],
        "name": "idx_reviews_user_id",
    },
]


def get_database():
    client = MongoClient(MONGO_URI)
    return client[DATABASE_NAME]


def create_indexes(db):
    print("Creating WikiBoxd indexes...")

    for index in PROJECT_INDEXES:
        collection = db[index["collection"]]
        created_name = collection.create_index(index["keys"], name=index["name"])
        print(f"created: {index['collection']}.{created_name}")

    print("Index creation completed.")


def drop_indexes(db):
    print("Dropping WikiBoxd project indexes...")

    for index in PROJECT_INDEXES:
        collection = db[index["collection"]]

        if index["name"] in collection.index_information():
            collection.drop_index(index["name"])
            print(f"dropped: {index['collection']}.{index['name']}")
        else:
            print(f"missing: {index['collection']}.{index['name']}")

    print("Index drop completed.")


def list_indexes(db):
    print("Current indexes:")

    for collection_name in ["movies", "reviews", "watchlist", "lists", "list_movies"]:
        print(f"\n{collection_name}")

        for index in db[collection_name].list_indexes():
            print(f"- {index['name']}: {index['key']}")


def main():
    parser = argparse.ArgumentParser(description="Manage WikiBoxd MongoDB indexes.")
    parser.add_argument(
        "action",
        choices=["create", "drop", "list"],
        help="Index action to execute.",
    )

    args = parser.parse_args()
    db = get_database()

    if args.action == "create":
        create_indexes(db)
    elif args.action == "drop":
        drop_indexes(db)
    elif args.action == "list":
        list_indexes(db)


if __name__ == "__main__":
    main()