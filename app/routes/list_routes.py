from flask import Blueprint, jsonify, request

from services.list_service import (
    CustomListAlreadyExistsError,
    CustomListNotFoundError,
    ListMovieAlreadyExistsError,
    ListMovieNotFoundError,
    add_movie_to_list,
    create_custom_list,
    delete_custom_list,
    get_list_movies,
    get_user_lists,
    remove_movie_from_list,
    update_custom_list,
)


list_bp = Blueprint("lists", __name__, url_prefix="/api/lists")


@list_bp.route("", methods=["GET"])
def get_user_lists_endpoint():
    try:
        user_id = int(request.args.get("user_id"))

        result = get_user_lists(user_id=user_id)

        return jsonify(
            {
                "status": "ok",
                **result,
            }
        )

    except TypeError:
        return jsonify({"status": "error", "error": "Missing user_id."}), 400

    except ValueError:
        return jsonify({"status": "error", "error": "user_id must be an integer."}), 400

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@list_bp.route("", methods=["POST"])
def create_custom_list_endpoint():
    try:
        payload = request.get_json(silent=True) or {}

        user_id = int(payload["user_id"])
        name = payload["name"]
        description = payload.get("description", "")

        custom_list = create_custom_list(
            user_id=user_id,
            name=name,
            description=description,
        )

        return jsonify({"status": "ok", "list": custom_list}), 201

    except KeyError as error:
        return jsonify({"status": "error", "error": f"Missing field: {error.args[0]}"}), 400

    except CustomListAlreadyExistsError as error:
        return jsonify({"status": "error", "error": str(error)}), 409

    except ValueError as error:
        return jsonify({"status": "error", "error": str(error)}), 400

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@list_bp.route("/<list_id>", methods=["PUT"])
def update_custom_list_endpoint(list_id: str):
    try:
        payload = request.get_json(silent=True) or {}

        custom_list = update_custom_list(
            list_id=list_id,
            name=payload.get("name"),
            description=payload.get("description"),
        )

        return jsonify({"status": "ok", "list": custom_list})

    except CustomListNotFoundError as error:
        return jsonify({"status": "error", "error": str(error)}), 404

    except ValueError as error:
        return jsonify({"status": "error", "error": str(error)}), 400

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@list_bp.route("/<list_id>", methods=["DELETE"])
def delete_custom_list_endpoint(list_id: str):
    try:
        delete_custom_list(list_id)

        return jsonify(
            {
                "status": "ok",
                "deleted": True,
                "list_id": list_id,
            }
        )

    except CustomListNotFoundError as error:
        return jsonify({"status": "error", "error": str(error)}), 404

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@list_bp.route("/<list_id>/movies", methods=["GET"])
def get_list_movies_endpoint(list_id: str):
    try:
        result = get_list_movies(list_id=list_id)

        return jsonify(
            {
                "status": "ok",
                **result,
            }
        )

    except CustomListNotFoundError as error:
        return jsonify({"status": "error", "error": str(error)}), 404

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@list_bp.route("/<list_id>/movies", methods=["POST"])
def add_movie_to_list_endpoint(list_id: str):
    try:
        payload = request.get_json(silent=True) or {}

        movie_id = int(payload["movie_id"])

        relation = add_movie_to_list(list_id=list_id, movie_id=movie_id)

        return jsonify({"status": "ok", "list_movie": relation}), 201

    except KeyError as error:
        return jsonify({"status": "error", "error": f"Missing field: {error.args[0]}"}), 400

    except CustomListNotFoundError as error:
        return jsonify({"status": "error", "error": str(error)}), 404

    except ListMovieAlreadyExistsError as error:
        return jsonify({"status": "error", "error": str(error)}), 409

    except ValueError as error:
        return jsonify({"status": "error", "error": str(error)}), 400

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@list_bp.route("/<list_id>/movies/<int:movie_id>", methods=["DELETE"])
def remove_movie_from_list_endpoint(list_id: str, movie_id: int):
    try:
        remove_movie_from_list(list_id=list_id, movie_id=movie_id)

        return jsonify(
            {
                "status": "ok",
                "deleted": True,
                "list_id": list_id,
                "movie_id": movie_id,
            }
        )

    except ListMovieNotFoundError as error:
        return jsonify({"status": "error", "error": str(error)}), 404

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500