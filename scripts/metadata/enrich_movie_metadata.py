import argparse
import csv
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from pymongo import MongoClient


DATABASE_NAME = os.getenv("MONGO_DATABASE", "wikiboxd")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017/")

MOVIELENS_URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"

TMDB_API_KEY = os.getenv("TMDB_API_KEY")
TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")

TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"


def get_database():
    client = MongoClient(MONGO_URI)
    return client[DATABASE_NAME]


def download_movielens_links_csv():
    raw_dir = Path("data/raw")
    dataset_dir = raw_dir / "ml-latest-small"
    zip_path = raw_dir / "ml-latest-small.zip"
    links_path = dataset_dir / "links.csv"

    raw_dir.mkdir(parents=True, exist_ok=True)

    print("links.csv not found locally.")
    print(f"Downloading MovieLens Latest Small from {MOVIELENS_URL}...")

    urllib.request.urlretrieve(MOVIELENS_URL, zip_path)

    print("Extracting links.csv...")

    with zipfile.ZipFile(zip_path, "r") as archive:
        archive.extract("ml-latest-small/links.csv", raw_dir)

    if not links_path.exists():
        raise FileNotFoundError("links.csv download/extraction failed.")

    return links_path


def find_links_csv(custom_path=None):
    if custom_path:
        path = Path(custom_path)

        if path.exists():
            return path

        raise FileNotFoundError(f"links.csv not found at {custom_path}")

    candidates = [
        Path("data/raw/ml-latest-small/links.csv"),
        Path("/app/data/raw/ml-latest-small/links.csv"),
        Path("data/raw/links.csv"),
        Path("/app/data/raw/links.csv"),
    ]

    for candidate in candidates:
        if candidate.exists():
            return candidate

    return download_movielens_links_csv()


def parse_release_year(title):
    match = re.search(r"\((\d{4})\)\s*$", title or "")

    if match:
        return int(match.group(1))

    return None


def format_imdb_id(raw_imdb_id):
    if raw_imdb_id is None or raw_imdb_id == "":
        return None

    return f"tt{str(raw_imdb_id).zfill(7)}"


def parse_tmdb_id(raw_tmdb_id):
    if raw_tmdb_id is None or raw_tmdb_id == "":
        return None

    try:
        return int(raw_tmdb_id)
    except ValueError:
        return None


def import_links(db, links_path):
    print(f"Importing MovieLens external identifiers from {links_path}...")

    matched = 0
    modified = 0

    with open(links_path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            movie_id = int(row["movieId"])
            movie = db.movies.find_one({"_id": movie_id}, {"title": 1})

            if not movie:
                continue

            update = {
                "imdb_id": format_imdb_id(row.get("imdbId")),
                "tmdb_id": parse_tmdb_id(row.get("tmdbId")),
                "release_year": parse_release_year(movie.get("title")),
            }

            result = db.movies.update_one(
                {"_id": movie_id},
                {"$set": update},
            )

            matched += result.matched_count
            modified += result.modified_count

    print(f"movies matched: {matched}")
    print(f"movies modified with external ids/year: {modified}")


def build_tmdb_url(tmdb_id, language):
    query = {
        "append_to_response": "credits",
        "language": language,
    }

    if TMDB_API_KEY:
        query["api_key"] = TMDB_API_KEY

    return f"{TMDB_BASE_URL}/movie/{tmdb_id}?{urllib.parse.urlencode(query)}"


def build_tmdb_headers():
    headers = {
        "Accept": "application/json",
    }

    if TMDB_ACCESS_TOKEN:
        headers["Authorization"] = f"Bearer {TMDB_ACCESS_TOKEN}"

    return headers


def fetch_tmdb_movie(tmdb_id, language):
    if not TMDB_API_KEY and not TMDB_ACCESS_TOKEN:
        raise RuntimeError(
            "TMDB_API_KEY or TMDB_ACCESS_TOKEN is required for full metadata enrichment. "
            "Use --links-only to import only MovieLens identifiers."
        )

    request = urllib.request.Request(
        build_tmdb_url(tmdb_id, language),
        headers=build_tmdb_headers(),
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def extract_director(credits):
    for crew_member in credits.get("crew", []):
        if crew_member.get("job") == "Director":
            return crew_member.get("name")

    return None


def extract_cast(credits, limit=6):
    cast = credits.get("cast", [])
    return [member.get("name") for member in cast[:limit] if member.get("name")]


def build_metadata_update(tmdb_data):
    poster_path = tmdb_data.get("poster_path")
    release_date = tmdb_data.get("release_date") or ""
    release_year = None

    if len(release_date) >= 4 and release_date[:4].isdigit():
        release_year = int(release_date[:4])

    credits = tmdb_data.get("credits", {})

    update = {
        "metadata_source": "TMDb",
        "tmdb_title": tmdb_data.get("title"),
        "overview": tmdb_data.get("overview"),
        "runtime": tmdb_data.get("runtime"),
        "director": extract_director(credits),
        "cast": extract_cast(credits),
        "metadata_updated_at": int(time.time()),
    }

    if poster_path:
        update["poster_url"] = f"{TMDB_IMAGE_BASE_URL}{poster_path}"

    if release_year:
        update["release_year"] = release_year

    return {
        key: value
        for key, value in update.items()
        if value not in [None, "", []]
    }


def get_boosted_movie_ids(db):
    return db.reviews.distinct(
        "movie_id",
        {
            "demo_boost": True,
        },
    )


def build_enrichment_query(db, overwrite, boosted_only):
    query = {
        "tmdb_id": {
            "$exists": True,
            "$ne": None,
        },
    }

    if boosted_only:
        boosted_movie_ids = get_boosted_movie_ids(db)

        print(f"boosted movie ids found: {len(boosted_movie_ids)}")

        query["_id"] = {
            "$in": boosted_movie_ids,
        }

    if not overwrite:
        query["metadata_source"] = {
            "$exists": False,
        }

    return query


def enrich_metadata(db, limit, delay, language, overwrite, boosted_only):
    query = build_enrichment_query(
        db=db,
        overwrite=overwrite,
        boosted_only=boosted_only,
    )

    cursor = db.movies.find(
        query,
        {
            "_id": 1,
            "title": 1,
            "tmdb_id": 1,
        },
    ).sort("_id", 1)

    if limit:
        cursor = cursor.limit(limit)

    updated = 0
    skipped = 0
    failed = 0

    for movie in cursor:
        movie_id = movie["_id"]
        tmdb_id = movie.get("tmdb_id")

        try:
            tmdb_data = fetch_tmdb_movie(tmdb_id, language)
            update = build_metadata_update(tmdb_data)

            if not update:
                skipped += 1
                print(f"skipped {movie_id}: no metadata")
                continue

            db.movies.update_one(
                {"_id": movie_id},
                {"$set": update},
            )

            updated += 1
            print(f"updated {movie_id}: {movie.get('title')}")

        except urllib.error.HTTPError as error:
            failed += 1
            print(f"failed {movie_id}: HTTP {error.code}")

        except Exception as error:
            failed += 1
            print(f"failed {movie_id}: {error}")

        time.sleep(delay)

    print("Metadata enrichment completed.")
    print(f"updated: {updated}")
    print(f"skipped: {skipped}")
    print(f"failed: {failed}")


def print_coverage(db):
    total = db.movies.count_documents({})
    posters = db.movies.count_documents(
        {
            "poster_url": {
                "$exists": True,
                "$ne": None,
            }
        }
    )
    tmdb_metadata = db.movies.count_documents(
        {
            "metadata_source": "TMDb",
        }
    )

    boosted_movie_ids = get_boosted_movie_ids(db)

    boosted_posters = 0
    boosted_metadata = 0

    if boosted_movie_ids:
        boosted_posters = db.movies.count_documents(
            {
                "_id": {
                    "$in": boosted_movie_ids,
                },
                "poster_url": {
                    "$exists": True,
                    "$ne": None,
                },
            }
        )

        boosted_metadata = db.movies.count_documents(
            {
                "_id": {
                    "$in": boosted_movie_ids,
                },
                "metadata_source": "TMDb",
            }
        )

    print("Coverage summary:")
    print(f"movies: {total}")
    print(f"movies with posters: {posters}")
    print(f"movies with TMDb metadata: {tmdb_metadata}")
    print(f"boosted movies: {len(boosted_movie_ids)}")
    print(f"boosted movies with posters: {boosted_posters}")
    print(f"boosted movies with TMDb metadata: {boosted_metadata}")

    if total:
        print(f"poster coverage: {round((posters / total) * 100, 2)}%")

    if boosted_movie_ids:
        print(
            "boosted poster coverage: "
            f"{round((boosted_posters / len(boosted_movie_ids)) * 100, 2)}%"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Enrich WikiBoxd movies with MovieLens links and optional TMDb metadata."
    )

    parser.add_argument("--links-path", default=None)
    parser.add_argument("--links-only", action="store_true")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--delay", type=float, default=0.25)
    parser.add_argument("--language", default="en-US")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--boosted-only", action="store_true")
    parser.add_argument("--coverage", action="store_true")

    args = parser.parse_args()

    db = get_database()
    links_path = find_links_csv(args.links_path)

    import_links(db, links_path)

    if args.coverage:
        print_coverage(db)

    if args.links_only:
        print("Links-only mode completed.")
        return

    enrich_metadata(
        db=db,
        limit=args.limit,
        delay=args.delay,
        language=args.language,
        overwrite=args.overwrite,
        boosted_only=args.boosted_only,
    )

    print_coverage(db)


if __name__ == "__main__":
    main()