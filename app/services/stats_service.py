from db import get_database


COLLECTIONS = [
    "users",
    "movies",
    "reviews",
    "watchlist",
    "lists",
    "list_movies",
]


def get_collection_counts() -> dict:
    db = get_database()

    return {
        collection_name: db[collection_name].count_documents({})
        for collection_name in COLLECTIONS
    }