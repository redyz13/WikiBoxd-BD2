from flask import Blueprint, jsonify, request

from services.movie_service import get_movie_catalog, get_movie_detail
from utils.request_args import parse_positive_int


movie_bp = Blueprint("movies", __name__, url_prefix="/api/movies")


@movie_bp.route("")
def movies_catalog():
    try:
        page = parse_positive_int(request.args.get("page"), default=1)
        limit = parse_positive_int(request.args.get("limit"), default=20, maximum=100)
        search = request.args.get("search", "").strip()

        result = get_movie_catalog(page=page, limit=limit, search=search)

        return jsonify(
            {
                "status": "ok",
                **result,
            }
        )

    except Exception as error:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": str(error),
                }
            ),
            500,
        )


@movie_bp.route("/<int:movie_id>")
def movie_detail(movie_id: int):
    try:
        review_limit = parse_positive_int(
            request.args.get("review_limit"),
            default=10,
            maximum=50,
        )

        movie = get_movie_detail(movie_id=movie_id, review_limit=review_limit)

        if movie is None:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error": "Movie not found",
                    }
                ),
                404,
            )

        return jsonify(
            {
                "status": "ok",
                "movie": movie,
            }
        )

    except Exception as error:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": str(error),
                }
            ),
            500,
        )