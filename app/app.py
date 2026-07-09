import os

from flask import Flask

from routes import register_routes


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "wikiboxd-dev-secret-key")

    @app.route("/")
    def home():
        return "WikiBoxd is running."

    register_routes(app)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)