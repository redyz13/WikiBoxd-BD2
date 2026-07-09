from flask import Blueprint, flash, redirect, render_template, request, url_for

from services.movie_service import get_movie_catalog, get_movie_detail
from services.review_service import ReviewAlreadyExistsError, create_review
from utils.request_args import parse_positive_int


ui_bp = Blueprint("ui", __name__)


@ui_bp.route("/movies")
def movies_page():
    page = parse_positive_int(request.args.get("page"), default=1)
    limit = parse_positive_int(request.args.get("limit"), default=20, maximum=100)
    search = request.args.get("search", "").strip()

    result = get_movie_catalog(page=page, limit=limit, search=search)

    return render_template(
        "movies.html",
        page=result["page"],
        limit=result["limit"],
        total=result["total"],
        movies=result["movies"],
        search=search,
    )


@ui_bp.route("/movies/<int:movie_id>")
def movie_detail_page(movie_id: int):
    movie = get_movie_detail(movie_id=movie_id, review_limit=20)

    if movie is None:
        return render_template("movie_detail.html", movie=None), 404

    return render_template("movie_detail.html", movie=movie)


@ui_bp.route("/movies/<int:movie_id>/reviews", methods=["POST"])
def create_review_from_ui(movie_id: int):
    try:
        user_id = int(request.form.get("user_id"))
        rating = request.form.get("rating")
        review_text = request.form.get("review_text", "")

        create_review(
            user_id=user_id,
            movie_id=movie_id,
            rating=rating,
            review_text=review_text,
        )

        flash("Review created successfully.", "success")

    except ReviewAlreadyExistsError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.movie_detail_page", movie_id=movie_id))