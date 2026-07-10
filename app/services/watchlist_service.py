from db import get_database


class WatchlistEntryAlreadyExistsError(Exception):
    pass


class WatchlistEntryNotFoundError(Exception):
    pass


def build_watchlist_id(user_id: int, movie_id: int) -> str:
    return f"{user_id}_{movie_id}"


def validate_user_and_movie(db, user_id: int, movie_id: int) -> None:
    user_exists = db.users.count_documents({"_id": user_id}, limit=1) > 0
    movie_exists = db.movies.count_documents({"_id": movie_id}, limit=1) > 0

    if not user_exists:
        raise ValueError("User does not exist.")

    if not movie_exists:
        raise ValueError("Movie does not exist.")


def get_user_watchlist(user_id: int, page: int = 1, limit: int = 20) -> dict:
    db = get_database()

    skip = (page - 1) * limit
    total = db.watchlist.count_documents({"user_id": user_id})

    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$sort": {"_id": 1}},
        {"$skip": skip},
        {"$limit": limit},
        {
            "$lookup": {
                "from": "movies",
                "localField": "movie_id",
                "foreignField": "_id",
                "as": "movie",
            }
        },
        {"$unwind": "$movie"},
        {
            "$project": {
                "_id": 1,
                "user_id": 1,
                "movie_id": 1,
                "movie": {
                    "_id": "$movie._id",
                    "title": "$movie.title",
                    "genres": "$movie.genres",
                },
            }
        },
    ]

    entries = list(db.watchlist.aggregate(pipeline))

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "watchlist": entries,
    }


def add_watchlist_entry(user_id: int, movie_id: int) -> dict:
    db = get_database()

    validate_user_and_movie(db, user_id, movie_id)

    entry_id = build_watchlist_id(user_id, movie_id)

    document = {
        "_id": entry_id,
        "user_id": user_id,
        "movie_id": movie_id,
    }

    result = db.watchlist.update_one(
        {"_id": entry_id},
        {"$setOnInsert": document},
        upsert=True,
    )

    if result.matched_count > 0:
        raise WatchlistEntryAlreadyExistsError("Movie is already in this user's watchlist.")

    return document


def remove_watchlist_entry(entry_id: str) -> bool:
    db = get_database()

    result = db.watchlist.delete_one({"_id": entry_id})

    if result.deleted_count == 0:
        raise WatchlistEntryNotFoundError("Watchlist entry not found.")

    return True