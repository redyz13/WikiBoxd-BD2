from flask import Blueprint, jsonify

from db import get_db_name, ping_database
from services.stats_service import get_collection_counts


health_bp = Blueprint("health", __name__)


@health_bp.route("/api/health")
def health():
    try:
        ping_database()

        return jsonify(
            {
                "status": "ok",
                "database": get_db_name(),
                "mongo_connected": True,
            }
        )

    except Exception as error:
        return (
            jsonify(
                {
                    "status": "error",
                    "database": get_db_name(),
                    "mongo_connected": False,
                    "error": str(error),
                }
            ),
            500,
        )


@health_bp.route("/api/stats")
def stats():
    try:
        return jsonify(
            {
                "status": "ok",
                "database": get_db_name(),
                "collections": get_collection_counts(),
            }
        )

    except Exception as error:
        return (
            jsonify(
                {
                    "status": "error",
                    "database": get_db_name(),
                    "error": str(error),
                }
            ),
            500,
        )