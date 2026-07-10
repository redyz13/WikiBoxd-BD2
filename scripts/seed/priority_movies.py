import argparse
import csv
import os
import re
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from pymongo import MongoClient, UpdateOne


DATABASE_NAME = os.getenv("MONGO_DATABASE", "wikiboxd")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017/")

DEMO_USER_START = 900000
DEFAULT_FILMS_CSV = "data/local/films.csv"
DEFAULT_REVIEW_TEXT = "Synthetic high-rating review generated for local demo sorting."

ARTICLES = {
    "the",
    "a",
    "an",
    "le",
    "la",
    "les",
    "il",
    "lo",
    "gli",
    "i",
    "el",
    "los",
    "las",
    "un",
    "una",
    "une",
}


def get_database():
    client = MongoClient(MONGO_URI)
    return client[DATABASE_NAME]


def strip_accents(value):
    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(character for character in normalized if not unicodedata.combining(character))


def normalize_special_characters(value):
    value = value or ""
    value = value.replace("½", " 1 2 ")
    value = value.replace("¼", " 1 4 ")
    value = value.replace("¾", " 3 4 ")
    value = value.replace("&", " and ")
    return value


def remove_release_year(title):
    return re.sub(r"\(\d{4}\)\s*$", "", title or "").strip()


def move_trailing_article_to_front(title):
    value = title or ""
    match = re.match(r"^(.*),\s*([A-Za-zÀ-ÿ]+)$", value)

    if not match:
        return value

    main_title = match.group(1).strip()
    article = match.group(2).strip()

    if article.lower() in ARTICLES:
        return f"{article} {main_title}"

    return value


def remove_parenthetical_parts(title):
    return re.sub(r"\([^)]*\)", " ", title or "")


def normalize_title(title, keep_parenthetical=True):
    value = remove_release_year(title)
    value = move_trailing_article_to_front(value)

    if not keep_parenthetical:
        value = remove_parenthetical_parts(value)

    value = strip_accents(value)
    value = normalize_special_characters(value)
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()

    return value


def compact_title(value):
    return re.sub(r"\s+", "", value or "")


def title_aliases(title):
    aliases = set()

    base_with_extra = normalize_title(title, keep_parenthetical=True)
    base_without_extra = normalize_title(title, keep_parenthetical=False)

    for alias in [base_with_extra, base_without_extra]:
        if alias:
            aliases.add(alias)
            aliases.add(compact_title(alias))

    return {alias for alias in aliases if alias}


def parse_release_year(title):
    match = re.search(r"\((\d{4})\)\s*$", title or "")

    if match:
        return int(match.group(1))

    return None


def parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def build_movie_records(db):
    records = []

    cursor = db.movies.find(
        {},
        {
            "_id": 1,
            "title": 1,
            "release_year": 1,
        },
    )

    for movie in cursor:
        title = movie.get("title", "")
        year = movie.get("release_year") or parse_release_year(title)

        if not title or not year:
            continue

        records.append(
            {
                "movie": movie,
                "year": int(year),
                "aliases": title_aliases(title),
            }
        )

    return records


def read_film_rows(films_csv, title_column, year_column):
    path = Path(films_csv)

    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {films_csv}")

    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    parsed_rows = []

    for row in rows:
        title = (row.get(title_column) or "").strip()
        year = parse_int(row.get(year_column))

        if not title or not year:
            continue

        parsed_rows.append(
            {
                "title": title,
                "year": year,
            }
        )

    return parsed_rows


def years_are_compatible(csv_year, movie_year, tolerance):
    return abs(int(csv_year) - int(movie_year)) <= tolerance


def exact_alias_match(csv_aliases, movie_aliases):
    return bool(csv_aliases.intersection(movie_aliases))


def containment_match(csv_aliases, movie_aliases):
    for csv_alias in csv_aliases:
        if len(csv_alias) < 4:
            continue

        for movie_alias in movie_aliases:
            if len(movie_alias) < 4:
                continue

            if csv_alias in movie_alias or movie_alias in csv_alias:
                return True

    return False


def fuzzy_score(csv_aliases, movie_aliases):
    best_score = 0.0

    for csv_alias in csv_aliases:
        if len(csv_alias) < 4:
            continue

        for movie_alias in movie_aliases:
            if len(movie_alias) < 4:
                continue

            score = SequenceMatcher(None, csv_alias, movie_alias).ratio()
            best_score = max(best_score, score)

    return best_score


def find_best_match(row, movie_records, year_tolerance, fuzzy_threshold):
    csv_aliases = title_aliases(row["title"])
    csv_year = row["year"]

    compatible_records = [
        record
        for record in movie_records
        if years_are_compatible(csv_year, record["year"], year_tolerance)
    ]

    for record in compatible_records:
        if record["year"] == csv_year and exact_alias_match(csv_aliases, record["aliases"]):
            return record["movie"], "exact"

    for record in compatible_records:
        if exact_alias_match(csv_aliases, record["aliases"]):
            return record["movie"], "exact-year-tolerance"

    for record in compatible_records:
        if containment_match(csv_aliases, record["aliases"]):
            return record["movie"], "contains"

    best_record = None
    best_score = 0.0

    for record in compatible_records:
        score = fuzzy_score(csv_aliases, record["aliases"])

        if score > best_score:
            best_score = score
            best_record = record

    if best_record and best_score >= fuzzy_threshold:
        return best_record["movie"], f"fuzzy-{best_score:.2f}"

    return None, None


def match_movies(db, films_csv, title_column, year_column, year_tolerance, fuzzy_threshold):
    movie_records = build_movie_records(db)
    rows = read_film_rows(films_csv, title_column, year_column)

    matched = []
    unmatched = []

    seen_movie_ids = set()

    for row in rows:
        movie, match_method = find_best_match(
            row=row,
            movie_records=movie_records,
            year_tolerance=year_tolerance,
            fuzzy_threshold=fuzzy_threshold,
        )

        if not movie:
            unmatched.append(f'{row["title"]} ({row["year"]})')
            continue

        movie_id = movie["_id"]

        if movie_id in seen_movie_ids:
            continue

        seen_movie_ids.add(movie_id)

        matched.append(
            {
                "movie": movie,
                "source_title": row["title"],
                "source_year": row["year"],
                "match_method": match_method,
            }
        )

    return matched, unmatched


def ensure_demo_users(db, reviews_per_movie):
    operations = []

    for index in range(reviews_per_movie):
        user_id = DEMO_USER_START + index

        operations.append(
            UpdateOne(
                {"_id": user_id},
                {
                    "$setOnInsert": {
                        "_id": user_id,
                        "username": f"demo_boost_user_{index + 1}",
                        "demo_boost": True,
                    }
                },
                upsert=True,
            )
        )

    if operations:
        db.users.bulk_write(operations, ordered=False)


def apply_boost_reviews(db, matched_movies, reviews_per_movie, rating, review_text):
    ensure_demo_users(db, reviews_per_movie)

    timestamp = int(time.time())
    operations = []

    for match in matched_movies:
        movie = match["movie"]
        movie_id = movie["_id"]

        for index in range(reviews_per_movie):
            user_id = DEMO_USER_START + index
            review_id = f"{user_id}_{movie_id}"

            operations.append(
                UpdateOne(
                    {"_id": review_id},
                    {
                        "$set": {
                            "_id": review_id,
                            "user_id": user_id,
                            "movie_id": movie_id,
                            "rating": rating,
                            "review_text": review_text,
                            "timestamp": timestamp,
                            "demo_boost": True,
                        }
                    },
                    upsert=True,
                )
            )

    if not operations:
        return 0, 0

    upserted = 0
    modified = 0
    batch_size = 5000

    for start in range(0, len(operations), batch_size):
        batch = operations[start:start + batch_size]
        result = db.reviews.bulk_write(batch, ordered=False)
        upserted += result.upserted_count
        modified += result.modified_count

    return upserted, modified


def restore_boost_reviews(db):
    review_result = db.reviews.delete_many({"demo_boost": True})
    user_result = db.users.delete_many({"demo_boost": True})

    print("Demo boost restored.")
    print(f"deleted reviews: {review_result.deleted_count}")
    print(f"deleted demo users: {user_result.deleted_count}")


def print_matches(matched, unmatched):
    print(f"matched movies: {len(matched)}")
    print(f"unmatched movies: {len(unmatched)}")

    if matched:
        print("\nMatched sample:")
        for match in matched[:40]:
            movie = match["movie"]
            print(
                f'- {movie["_id"]}: {movie["title"]} '
                f'<= {match["source_title"]} ({match["source_year"]}) '
                f'[{match["match_method"]}]'
            )

    if unmatched:
        print("\nUnmatched sample:")
        for item in unmatched[:40]:
            print(f"- {item}")

        if len(unmatched) > 40:
            print(f"... and {len(unmatched) - 40} more")


def main():
    parser = argparse.ArgumentParser(
        description="Add synthetic high-rating reviews to selected movies for local demo sorting."
    )

    parser.add_argument("--films-csv", default=DEFAULT_FILMS_CSV)
    parser.add_argument("--title-column", default="Name")
    parser.add_argument("--year-column", default="Year")
    parser.add_argument("--reviews-per-movie", type=int, default=300)
    parser.add_argument("--rating", type=float, default=5.0)
    parser.add_argument("--review-text", default=DEFAULT_REVIEW_TEXT)
    parser.add_argument("--year-tolerance", type=int, default=1)
    parser.add_argument("--fuzzy-threshold", type=float, default=0.88)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--restore", action="store_true")

    args = parser.parse_args()

    db = get_database()

    if args.restore:
        restore_boost_reviews(db)
        return

    matched, unmatched = match_movies(
        db=db,
        films_csv=args.films_csv,
        title_column=args.title_column,
        year_column=args.year_column,
        year_tolerance=args.year_tolerance,
        fuzzy_threshold=args.fuzzy_threshold,
    )

    print_matches(matched, unmatched)

    if args.dry_run:
        print("\nDry run completed. No reviews were inserted.")
        return

    upserted, modified = apply_boost_reviews(
        db=db,
        matched_movies=matched,
        reviews_per_movie=args.reviews_per_movie,
        rating=args.rating,
        review_text=args.review_text,
    )

    print("\nDemo boost completed.")
    print(f"target movies: {len(matched)}")
    print(f"reviews per movie: {args.reviews_per_movie}")
    print(f"rating: {args.rating}")
    print(f"reviews inserted: {upserted}")
    print(f"reviews updated: {modified}")


if __name__ == "__main__":
    main()