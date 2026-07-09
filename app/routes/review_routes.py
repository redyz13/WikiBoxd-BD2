from flask import Blueprint, jsonify, request

from services.review_service import (
    ReviewAlreadyExistsError,
    ReviewNotFoundError,
    create_review,
    delete_review,
    get_reviews,
    update_review,
)
from utils.request_args import parse_positive_int


review_bp = Blueprint("reviews", __name__, url_prefix="/api/reviews")


def parse_optional_int(value, field_name: str):
    if value is None or value == "":
        return None

    try:
        return int(value)
    except ValueError:
        raise ValueError(f"{field_name} must be an integer.")


@review_bp.route("", methods=["GET"])
def list_reviews():
    try:
        page = parse_positive_int(request.args.get("page"), default=1)
        limit = parse_positive_int(request.args.get("limit"), default=20, maximum=100)
        movie_id = parse_optional_int(request.args.get("movie_id"), "movie_id")
        user_id = parse_optional_int(request.args.get("user_id"), "user_id")

        result = get_reviews(
            movie_id=movie_id,
            user_id=user_id,
            page=page,
            limit=limit,
        )

        return jsonify(
            {
                "status": "ok",
                **result,
            }
        )

    except ValueError as error:
        return jsonify({"status": "error", "error": str(error)}), 400

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@review_bp.route("", methods=["POST"])
def create_review_endpoint():
    try:
        payload = request.get_json(silent=True) or {}

        user_id = int(payload["user_id"])
        movie_id = int(payload["movie_id"])
        rating = payload["rating"]
        review_text = payload.get("review_text", "")

        review = create_review(
            user_id=user_id,
            movie_id=movie_id,
            rating=rating,
            review_text=review_text,
        )

        return jsonify({"status": "ok", "review": review}), 201

    except KeyError as error:
        return jsonify({"status": "error", "error": f"Missing field: {error.args[0]}"}), 400

    except ReviewAlreadyExistsError as error:
        return jsonify({"status": "error", "error": str(error)}), 409

    except ValueError as error:
        return jsonify({"status": "error", "error": str(error)}), 400

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@review_bp.route("/<review_id>", methods=["PUT"])
def update_review_endpoint(review_id: str):
    try:
        payload = request.get_json(silent=True) or {}

        review = update_review(
            review_id=review_id,
            rating=payload.get("rating"),
            review_text=payload.get("review_text"),
        )

        return jsonify({"status": "ok", "review": review})

    except ReviewNotFoundError as error:
        return jsonify({"status": "error", "error": str(error)}), 404

    except ValueError as error:
        return jsonify({"status": "error", "error": str(error)}), 400

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@review_bp.route("/<review_id>", methods=["DELETE"])
def delete_review_endpoint(review_id: str):
    try:
        delete_review(review_id)

        return jsonify(
            {
                "status": "ok",
                "deleted": True,
                "review_id": review_id,
            }
        )

    except ReviewNotFoundError as error:
        return jsonify({"status": "error", "error": str(error)}), 404

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500