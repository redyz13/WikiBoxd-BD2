from db import get_database


MOVIE_METADATA_FIELDS = {
    "imdb_id": 1,
    "tmdb_id": 1,
    "poster_url": 1,
    "overview": 1,
    "runtime": 1,
    "director": 1,
    "cast": 1,
    "release_year": 1,
    "metadata_source": 1,
}


def get_sort_spec(sort_by: str) -> dict:
    if sort_by == "title":
        return {
            "title": 1,
        }

    if sort_by == "year":
        return {
            "release_year": -1,
            "title": 1,
        }

    if sort_by == "movie_id":
        return {
            "_id": 1,
        }

    if sort_by == "rating":
        return {
            "average_rating": -1,
            "review_count": -1,
            "title": 1,
        }

    return {
        "score": -1,
        "average_rating": -1,
        "review_count": -1,
        "title": 1,
    }


def get_movie_catalog(
    page: int = 1,
    limit: int = 100,
    search: str = "",
    sort_by: str = "score",
) -> dict:
    db = get_database()

    skip = (page - 1) * limit
    query = {}

    if search:
        query["title"] = {"$regex": search, "$options": "i"}

    total = db.movies.count_documents(query)

    pipeline = [
        {"$match": query},
        {
            "$lookup": {
                "from": "reviews",
                "let": {"movie_id": "$_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$eq": ["$movie_id", "$$movie_id"]
                            }
                        }
                    },
                    {
                        "$group": {
                            "_id": None,
                            "review_count": {"$sum": 1},
                            "average_rating": {"$avg": "$rating"},
                        }
                    },
                ],
                "as": "review_stats",
            }
        },
        {
            "$addFields": {
                "review_count": {
                    "$ifNull": [
                        {"$arrayElemAt": ["$review_stats.review_count", 0]},
                        0,
                    ]
                },
                "average_rating": {
                    "$ifNull": [
                        {"$arrayElemAt": ["$review_stats.average_rating", 0]},
                        0,
                    ]
                },
            }
        },
        {
            "$addFields": {
                "score": {
                    "$multiply": [
                        "$average_rating",
                        {
                            "$log10": {
                                "$add": ["$review_count", 1]
                            }
                        },
                    ]
                }
            }
        },
        {
            "$project": {
                "_id": 1,
                "title": 1,
                "genres": 1,
                "review_count": 1,
                "average_rating": 1,
                "score": 1,
                **MOVIE_METADATA_FIELDS,
            }
        },
        {"$sort": get_sort_spec(sort_by)},
        {"$skip": skip},
        {"$limit": limit},
    ]

    movies = list(db.movies.aggregate(pipeline))

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "sort_by": sort_by,
        "movies": movies,
    }


def get_movie_detail(movie_id: int, review_limit: int = 20):
    db = get_database()

    pipeline = [
        {"$match": {"_id": movie_id}},
        {
            "$lookup": {
                "from": "reviews",
                "let": {"movie_id": "$_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$eq": ["$movie_id", "$$movie_id"]
                            }
                        }
                    },
                    {"$sort": {"timestamp": -1}},
                ],
                "as": "reviews",
            }
        },
        {
            "$addFields": {
                "review_count": {"$size": "$reviews"},
                "average_rating": {
                    "$ifNull": [
                        {"$avg": "$reviews.rating"},
                        0,
                    ]
                },
            }
        },
        {
            "$addFields": {
                "score": {
                    "$multiply": [
                        "$average_rating",
                        {
                            "$log10": {
                                "$add": ["$review_count", 1]
                            }
                        },
                    ]
                }
            }
        },
        {
            "$project": {
                "_id": 1,
                "title": 1,
                "genres": 1,
                "review_count": 1,
                "average_rating": 1,
                "score": 1,
                "reviews": {"$slice": ["$reviews", review_limit]},
                **MOVIE_METADATA_FIELDS,
            }
        },
    ]

    result = list(db.movies.aggregate(pipeline))

    if not result:
        return None

    return result[0]