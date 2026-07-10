from .health_routes import health_bp
from .movie_routes import movie_bp
from .review_routes import review_bp
from .ui_routes import ui_bp


def register_routes(app):
    app.register_blueprint(health_bp)
    app.register_blueprint(movie_bp)
    app.register_blueprint(review_bp)
    app.register_blueprint(ui_bp)