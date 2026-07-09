from .health_routes import health_bp
from .movie_routes import movie_bp


def register_routes(app):
    app.register_blueprint(health_bp)
    app.register_blueprint(movie_bp)