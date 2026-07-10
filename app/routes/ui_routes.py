from flask import Blueprint, flash, redirect, render_template, request, url_for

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
)
from services.movie_service import get_movie_catalog, get_movie_detail
from services.review_service import ReviewAlreadyExistsError, create_review
from services.watchlist_service import (
    WatchlistEntryAlreadyExistsError,
    WatchlistEntryNotFoundError,
    add_watchlist_entry,
    get_user_watchlist,
    remove_watchlist_entry,
)
from utils.request_args import parse_positive_int


ui_bp = Blueprint("ui", __name__)


@ui_bp.route("/movies")
def movies_page():
    user_id = parse_positive_int(request.args.get("user_id"), default=1)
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

    return render_template(
        "movies.html",
        user_id=user_id,
        page=result["page"],
        limit=result["limit"],
        total=result["total"],
        movies=result["movies"],
        search=search,
        sort_by=result["sort_by"],
    )


@ui_bp.route("/movies/<int:movie_id>")
def movie_detail_page(movie_id: int):
    user_id = parse_positive_int(request.args.get("user_id"), default=1)
    movie = get_movie_detail(movie_id=movie_id, review_limit=20)

    if movie is None:
        return render_template(
            "movie_detail.html",
            movie=None,
            user_id=user_id,
            user_lists=[],
        ), 404

    user_lists_result = get_user_lists(user_id=user_id)

    return render_template(
        "movie_detail.html",
        movie=movie,
        user_id=user_id,
        user_lists=user_lists_result["lists"],
    )


@ui_bp.route("/movies/<int:movie_id>/reviews", methods=["POST"])
def create_review_from_ui(movie_id: int):
    user_id = 1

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

    return redirect(url_for("ui.movie_detail_page", movie_id=movie_id, user_id=user_id))


@ui_bp.route("/movies/<int:movie_id>/watchlist", methods=["POST"])
def add_current_movie_to_watchlist_from_ui(movie_id: int):
    user_id = 1

    try:
        user_id = int(request.form.get("user_id", 1))

        add_watchlist_entry(user_id=user_id, movie_id=movie_id)

        flash("Movie added to watchlist.", "success")

    except WatchlistEntryAlreadyExistsError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.movie_detail_page", movie_id=movie_id, user_id=user_id))


@ui_bp.route("/movies/<int:movie_id>/lists", methods=["POST"])
def add_current_movie_to_list_from_ui(movie_id: int):
    user_id = 1

    try:
        user_id = int(request.form.get("user_id", 1))
        list_id = request.form.get("list_id", "").strip()

        if not list_id:
            raise ValueError("A custom list must be selected.")

        add_movie_to_list(list_id=list_id, movie_id=movie_id)

        flash("Movie added to custom list.", "success")

    except ListMovieAlreadyExistsError as error:
        flash(str(error), "warning")

    except CustomListNotFoundError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.movie_detail_page", movie_id=movie_id, user_id=user_id))


@ui_bp.route("/users/<int:user_id>")
def user_dashboard_page(user_id: int):
    watchlist = get_user_watchlist(user_id=user_id, page=1, limit=20)
    lists = get_user_lists(user_id=user_id)

    list_details = []

    for custom_list in lists["lists"]:
        list_details.append(get_list_movies(custom_list["_id"]))

    return render_template(
        "user_dashboard.html",
        user_id=user_id,
        watchlist=watchlist,
        lists=lists,
        list_details=list_details,
    )


@ui_bp.route("/users/<int:user_id>/watchlist", methods=["POST"])
def add_watchlist_from_ui(user_id: int):
    try:
        movie_id = int(request.form.get("movie_id"))

        add_watchlist_entry(user_id=user_id, movie_id=movie_id)

        flash("Movie added to watchlist.", "success")

    except WatchlistEntryAlreadyExistsError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.user_dashboard_page", user_id=user_id))


@ui_bp.route("/users/<int:user_id>/watchlist/<int:movie_id>/delete", methods=["POST"])
def remove_watchlist_from_ui(user_id: int, movie_id: int):
    try:
        remove_watchlist_entry(f"{user_id}_{movie_id}")

        flash("Movie removed from watchlist.", "success")

    except WatchlistEntryNotFoundError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.user_dashboard_page", user_id=user_id))


@ui_bp.route("/users/<int:user_id>/lists", methods=["POST"])
def create_list_from_ui(user_id: int):
    try:
        name = request.form.get("name", "")
        description = request.form.get("description", "")

        create_custom_list(user_id=user_id, name=name, description=description)

        flash("Custom list created.", "success")

    except CustomListAlreadyExistsError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.user_dashboard_page", user_id=user_id))


@ui_bp.route("/users/<int:user_id>/lists/<list_id>/delete", methods=["POST"])
def delete_list_from_ui(user_id: int, list_id: str):
    try:
        delete_custom_list(list_id)

        flash("Custom list deleted.", "success")

    except CustomListNotFoundError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.user_dashboard_page", user_id=user_id))


@ui_bp.route("/users/<int:user_id>/lists/<list_id>/movies", methods=["POST"])
def add_movie_to_list_from_ui(user_id: int, list_id: str):
    try:
        movie_id = int(request.form.get("movie_id"))

        add_movie_to_list(list_id=list_id, movie_id=movie_id)

        flash("Movie added to custom list.", "success")

    except ListMovieAlreadyExistsError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.user_dashboard_page", user_id=user_id))


@ui_bp.route("/users/<int:user_id>/lists/<list_id>/movies/<int:movie_id>/delete", methods=["POST"])
def remove_movie_from_list_from_ui(user_id: int, list_id: str, movie_id: int):
    try:
        remove_movie_from_list(list_id=list_id, movie_id=movie_id)

        flash("Movie removed from custom list.", "success")

    except ListMovieNotFoundError as error:
        flash(str(error), "warning")

    except Exception as error:
        flash(str(error), "danger")

    return redirect(url_for("ui.user_dashboard_page", user_id=user_id))