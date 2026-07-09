from flask import Flask, jsonify

from db import get_database, get_db_name, ping_database


app = Flask(__name__)

COLLECTIONS = [
    "users",
    "movies",
    "reviews",
    "watchlist",
    "lists",
    "list_movies",
]


@app.route("/")
def home():
    return "WikiBoxd is running."


@app.route("/api/health")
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


@app.route("/api/stats")
def stats():
    try:
        db = get_database()

        collection_counts = {
            collection_name: db[collection_name].count_documents({})
            for collection_name in COLLECTIONS
        }

        return jsonify(
            {
                "status": "ok",
                "database": get_db_name(),
                "collections": collection_counts,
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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)