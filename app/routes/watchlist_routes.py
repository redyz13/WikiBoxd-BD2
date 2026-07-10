from flask import Blueprint, jsonify, request

from services.watchlist_service import (
    WatchlistEntryAlreadyExistsError,
    WatchlistEntryNotFoundError,
    add_watchlist_entry,
    get_user_watchlist,
    remove_watchlist_entry,
)
from utils.request_args import parse_positive_int


watchlist_bp = Blueprint("watchlist", __name__, url_prefix="/api/watchlist")


@watchlist_bp.route("", methods=["GET"])
def get_watchlist_endpoint():
    try:
        user_id = int(request.args.get("user_id"))
        page = parse_positive_int(request.args.get("page"), default=1)
        limit = parse_positive_int(request.args.get("limit"), default=20, maximum=100)

        result = get_user_watchlist(user_id=user_id, page=page, limit=limit)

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


@watchlist_bp.route("", methods=["POST"])
def add_watchlist_entry_endpoint():
    try:
        payload = request.get_json(silent=True) or {}

        user_id = int(payload["user_id"])
        movie_id = int(payload["movie_id"])

        entry = add_watchlist_entry(user_id=user_id, movie_id=movie_id)

        return jsonify({"status": "ok", "watchlist_entry": entry}), 201

    except KeyError as error:
        return jsonify({"status": "error", "error": f"Missing field: {error.args[0]}"}), 400

    except WatchlistEntryAlreadyExistsError as error:
        return jsonify({"status": "error", "error": str(error)}), 409

    except ValueError as error:
        return jsonify({"status": "error", "error": str(error)}), 400

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500


@watchlist_bp.route("/<entry_id>", methods=["DELETE"])
def remove_watchlist_entry_endpoint(entry_id: str):
    try:
        remove_watchlist_entry(entry_id)

        return jsonify(
            {
                "status": "ok",
                "deleted": True,
                "watchlist_entry_id": entry_id,
            }
        )

    except WatchlistEntryNotFoundError as error:
        return jsonify({"status": "error", "error": str(error)}), 404

    except Exception as error:
        return jsonify({"status": "error", "error": str(error)}), 500