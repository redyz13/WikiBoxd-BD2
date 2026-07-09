from db import get_database


def get_movie_catalog(page: int, limit: int, search: str = "") -> dict:
    db = get_database()

    query = {}

    if search:
        query["title"] = {"$regex": search, "$options": "i"}

    skip = (page - 1) * limit

    total = db.movies.count_documents(query)

    movies = list(
        db.movies.find(
            query,
            {
                "_id": 1,
                "title": 1,
                "genres": 1,
            },
        )
        .sort("title", 1)
        .skip(skip)
        .limit(limit)
    )

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "movies": movies,
    }


def get_movie_detail(movie_id: int, review_limit: int = 10):
    db = get_database()

    pipeline = [
        {
            "$match": {
                "_id": movie_id,
            }
        },
        {
            "$lookup": {
                "from": "reviews",
                "localField": "_id",
                "foreignField": "movie_id",
                "as": "reviews",
            }
        },
        {
            "$addFields": {
                "review_count": {
                    "$size": "$reviews",
                },
                "average_rating": {
                    "$avg": "$reviews.rating",
                },
                "reviews": {
                    "$map": {
                        "input": {
                            "$slice": ["$reviews", review_limit],
                        },
                        "as": "review",
                        "in": {
                            "_id": "$$review._id",
                            "user_id": "$$review.user_id",
                            "rating": "$$review.rating",
                            "review_text": "$$review.review_text",
                            "timestamp": "$$review.timestamp",
                        },
                    }
                },
            }
        },
        {
            "$project": {
                "_id": 1,
                "title": 1,
                "genres": 1,
                "review_count": 1,
                "average_rating": 1,
                "reviews": 1,
            }
        },
    ]

    results = list(db.movies.aggregate(pipeline))

    if not results:
        return None

    return results[0]