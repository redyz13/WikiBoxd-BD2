import re
import time

from db import get_database


class CustomListAlreadyExistsError(Exception):
    pass


class CustomListNotFoundError(Exception):
    pass


class ListMovieAlreadyExistsError(Exception):
    pass


class ListMovieNotFoundError(Exception):
    pass


def slugify(value: str) -> str:
    slug = value.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")

    if not slug:
        slug = f"list-{int(time.time())}"

    return slug


def build_list_id(user_id: int, name: str) -> str:
    return f"list_{user_id}_{slugify(name)}"


def build_list_movie_id(list_id: str, movie_id: int) -> str:
    return f"{list_id}_{movie_id}"


def validate_user(db, user_id: int) -> None:
    if db.users.count_documents({"_id": user_id}, limit=1) == 0:
        raise ValueError("User does not exist.")


def validate_movie(db, movie_id: int) -> None:
    if db.movies.count_documents({"_id": movie_id}, limit=1) == 0:
        raise ValueError("Movie does not exist.")


def validate_list(db, list_id: str) -> dict:
    custom_list = db.lists.find_one({"_id": list_id})

    if custom_list is None:
        raise CustomListNotFoundError("Custom list not found.")

    return custom_list


def create_custom_list(user_id: int, name: str, description: str = "") -> dict:
    db = get_database()

    validate_user(db, user_id)

    clean_name = name.strip()

    if not clean_name:
        raise ValueError("List name cannot be empty.")

    list_id = build_list_id(user_id, clean_name)

    document = {
        "_id": list_id,
        "user_id": user_id,
        "name": clean_name,
        "description": description.strip(),
    }

    result = db.lists.update_one(
        {"_id": list_id},
        {"$setOnInsert": document},
        upsert=True,
    )

    if result.matched_count > 0:
        raise CustomListAlreadyExistsError("A list with this name already exists for this user.")

    return document


def get_user_lists(user_id: int) -> dict:
    db = get_database()

    pipeline = [
        {"$match": {"user_id": user_id}},
        {"$sort": {"name": 1}},
        {
            "$lookup": {
                "from": "list_movies",
                "localField": "_id",
                "foreignField": "list_id",
                "as": "movies",
            }
        },
        {
            "$addFields": {
                "movie_count": {"$size": "$movies"},
            }
        },
        {
            "$project": {
                "_id": 1,
                "user_id": 1,
                "name": 1,
                "description": 1,
                "movie_count": 1,
            }
        },
    ]

    lists = list(db.lists.aggregate(pipeline))

    return {
        "user_id": user_id,
        "total": len(lists),
        "lists": lists,
    }


def update_custom_list(list_id: str, name=None, description=None) -> dict:
    db = get_database()

    validate_list(db, list_id)

    update_fields = {}

    if name is not None:
        clean_name = name.strip()

        if not clean_name:
            raise ValueError("List name cannot be empty.")

        update_fields["name"] = clean_name

    if description is not None:
        update_fields["description"] = description.strip()

    if not update_fields:
        raise ValueError("At least one field must be provided for update.")

    db.lists.update_one(
        {"_id": list_id},
        {"$set": update_fields},
    )

    return db.lists.find_one({"_id": list_id})


def delete_custom_list(list_id: str) -> bool:
    db = get_database()

    validate_list(db, list_id)

    db.list_movies.delete_many({"list_id": list_id})
    db.lists.delete_one({"_id": list_id})

    return True


def get_list_movies(list_id: str) -> dict:
    db = get_database()

    custom_list = validate_list(db, list_id)

    pipeline = [
        {"$match": {"list_id": list_id}},
        {"$sort": {"movie_id": 1}},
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
                "list_id": 1,
                "movie_id": 1,
                "movie": {
                    "_id": "$movie._id",
                    "title": "$movie.title",
                    "genres": "$movie.genres",
                },
            }
        },
    ]

    movies = list(db.list_movies.aggregate(pipeline))

    return {
        "list": custom_list,
        "total": len(movies),
        "movies": movies,
    }


def add_movie_to_list(list_id: str, movie_id: int) -> dict:
    db = get_database()

    validate_list(db, list_id)
    validate_movie(db, movie_id)

    relation_id = build_list_movie_id(list_id, movie_id)

    document = {
        "_id": relation_id,
        "list_id": list_id,
        "movie_id": movie_id,
    }

    result = db.list_movies.update_one(
        {"_id": relation_id},
        {"$setOnInsert": document},
        upsert=True,
    )

    if result.matched_count > 0:
        raise ListMovieAlreadyExistsError("Movie is already in this list.")

    return document


def remove_movie_from_list(list_id: str, movie_id: int) -> bool:
    db = get_database()

    relation_id = build_list_movie_id(list_id, movie_id)

    result = db.list_movies.delete_one({"_id": relation_id})

    if result.deleted_count == 0:
        raise ListMovieNotFoundError("Movie is not present in this list.")

    return True