import time

from pymongo.errors import DuplicateKeyError

from db import get_database


class ReviewAlreadyExistsError(Exception):
    pass


class ReviewNotFoundError(Exception):
    pass


def build_review_id(user_id: int, movie_id: int) -> str:
    return f"{user_id}_{movie_id}"


def validate_rating(rating) -> float:
    try:
        parsed_rating = float(rating)
    except (TypeError, ValueError):
        raise ValueError("Rating must be a number.")

    if parsed_rating < 0.5 or parsed_rating > 5.0:
        raise ValueError("Rating must be between 0.5 and 5.0.")

    return parsed_rating


def validate_user_and_movie(db, user_id: int, movie_id: int) -> None:
    user_exists = db.users.count_documents({"_id": user_id}, limit=1) > 0
    movie_exists = db.movies.count_documents({"_id": movie_id}, limit=1) > 0

    if not user_exists:
        raise ValueError("User does not exist.")

    if not movie_exists:
        raise ValueError("Movie does not exist.")


def get_reviews(movie_id=None, user_id=None, page: int = 1, limit: int = 20) -> dict:
    db = get_database()

    query = {}

    if movie_id is not None:
        query["movie_id"] = movie_id

    if user_id is not None:
        query["user_id"] = user_id

    skip = (page - 1) * limit
    total = db.reviews.count_documents(query)

    reviews = list(
        db.reviews.find(
            query,
            {
                "_id": 1,
                "user_id": 1,
                "movie_id": 1,
                "rating": 1,
                "review_text": 1,
                "timestamp": 1,
            },
        )
        .sort("timestamp", -1)
        .skip(skip)
        .limit(limit)
    )

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "reviews": reviews,
    }


def get_review_by_id(review_id: str):
    db = get_database()

    return db.reviews.find_one(
        {"_id": review_id},
        {
            "_id": 1,
            "user_id": 1,
            "movie_id": 1,
            "rating": 1,
            "review_text": 1,
            "timestamp": 1,
        },
    )


def create_review(user_id: int, movie_id: int, rating, review_text: str) -> dict:
    db = get_database()

    validate_user_and_movie(db, user_id, movie_id)

    parsed_rating = validate_rating(rating)
    review_id = build_review_id(user_id, movie_id)

    document = {
        "_id": review_id,
        "user_id": user_id,
        "movie_id": movie_id,
        "rating": parsed_rating,
        "review_text": review_text.strip(),
        "timestamp": int(time.time()),
    }

    try:
        db.reviews.insert_one(document)
    except DuplicateKeyError:
        raise ReviewAlreadyExistsError("Review already exists for this user and movie.")

    return document


def update_review(review_id: str, rating=None, review_text=None) -> dict:
    db = get_database()

    update_fields = {}

    if rating is not None:
        update_fields["rating"] = validate_rating(rating)

    if review_text is not None:
        update_fields["review_text"] = review_text.strip()

    if not update_fields:
        raise ValueError("At least one field must be provided for update.")

    result = db.reviews.update_one(
        {"_id": review_id},
        {"$set": update_fields},
    )

    if result.matched_count == 0:
        raise ReviewNotFoundError("Review not found.")

    return get_review_by_id(review_id)


def delete_review(review_id: str) -> bool:
    db = get_database()

    result = db.reviews.delete_one({"_id": review_id})

    if result.deleted_count == 0:
        raise ReviewNotFoundError("Review not found.")

    return True