from flask import Blueprint, jsonify, request

from services.movie_service import get_movie_catalog, get_movie_detail
from utils.request_args import parse_positive_int


movie_bp = Blueprint("movies", __name__, url_prefix="/api/movies")


@movie_bp.route("", methods=["GET"])
def get_movies_endpoint():
    page = parse_positive_int(request.args.get("page"), default=1)
    limit = parse_positive_int(request.args.get("limit"), default=100, maximum=100)
    search = request.args.get("search", "").strip()
    sort_by = request.args.get("sort_by", "score").strip() or "score"

    result = get_movie_catalog(
        page=page,
        limit=limit,
        search=search,
        sort_by=sort_by,
    )

    return jsonify(
        {
            "status": "ok",
            **result,
        }
    )


@movie_bp.route("/<int:movie_id>", methods=["GET"])
def get_movie_detail_endpoint(movie_id: int):
    review_limit = parse_positive_int(
        request.args.get("review_limit"),
        default=20,
        maximum=100,
    )

    movie = get_movie_detail(movie_id=movie_id, review_limit=review_limit)

    if movie is None:
        return jsonify({"status": "error", "error": "Movie not found"}), 404

    return jsonify({"status": "ok", "movie": movie})