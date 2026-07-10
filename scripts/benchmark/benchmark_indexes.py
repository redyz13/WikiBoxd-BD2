import argparse
import os
import statistics
import time

from pymongo import ASCENDING, MongoClient


DATABASE_NAME = os.getenv("MONGO_DATABASE", "wikiboxd")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017/")


PROJECT_INDEXES = [
    {
        "collection": "movies",
        "keys": [("title", ASCENDING)],
        "name": "idx_movies_title",
    },
    {
        "collection": "reviews",
        "keys": [("movie_id", ASCENDING)],
        "name": "idx_reviews_movie_id",
    },
    {
        "collection": "reviews",
        "keys": [("user_id", ASCENDING)],
        "name": "idx_reviews_user_id",
    },
]


def get_database():
    client = MongoClient(MONGO_URI)
    return client[DATABASE_NAME]


def create_indexes(db):
    for index in PROJECT_INDEXES:
        db[index["collection"]].create_index(index["keys"], name=index["name"])


def drop_indexes(db):
    for index in PROJECT_INDEXES:
        collection = db[index["collection"]]

        if index["name"] in collection.index_information():
            collection.drop_index(index["name"])


def benchmark_operation(name, operation, iterations, warmup):
    for _ in range(warmup):
        operation()

    measurements = []

    for _ in range(iterations):
        start = time.perf_counter()
        operation()
        end = time.perf_counter()
        measurements.append((end - start) * 1000)

    return {
        "query": name,
        "iterations": iterations,
        "avg_ms": statistics.mean(measurements),
        "min_ms": min(measurements),
        "max_ms": max(measurements),
        "median_ms": statistics.median(measurements),
    }


def build_operations(db):
    return [
        (
            "movie title exact lookup",
            lambda: list(db.movies.find({"title": "Toy Story (1995)"})),
        ),
        (
            "reviews by movie_id",
            lambda: list(
                db.reviews.find({"movie_id": 1})
                .sort("timestamp", -1)
                .limit(20)
            ),
        ),
        (
            "reviews by user_id",
            lambda: list(
                db.reviews.find({"user_id": 1})
                .sort("timestamp", -1)
                .limit(20)
            ),
        ),
        (
            "movie detail aggregation with lookup",
            lambda: list(
                db.movies.aggregate(
                    [
                        {"$match": {"_id": 1}},
                        {
                            "$lookup": {
                                "from": "reviews",
                                "localField": "_id",
                                "foreignField": "movie_id",
                                "as": "reviews",
                            }
                        },
                        {
                            "$project": {
                                "_id": 1,
                                "title": 1,
                                "genres": 1,
                                "review_count": {"$size": "$reviews"},
                                "average_rating": {"$avg": "$reviews.rating"},
                            }
                        },
                    ]
                )
            ),
        ),
    ]


def run_suite(db, label, iterations, warmup):
    print(f"\n=== Benchmark: {label} ===")

    results = []

    for name, operation in build_operations(db):
        result = benchmark_operation(
            name=name,
            operation=operation,
            iterations=iterations,
            warmup=warmup,
        )
        results.append(result)

        print(
            f"{result['query']}: "
            f"avg={result['avg_ms']:.4f} ms | "
            f"median={result['median_ms']:.4f} ms | "
            f"min={result['min_ms']:.4f} ms | "
            f"max={result['max_ms']:.4f} ms"
        )

    return results


def print_comparison(without_indexes, with_indexes):
    print("\n=== Comparison ===")

    indexed_by_query = {result["query"]: result for result in with_indexes}

    for result_without in without_indexes:
        result_with = indexed_by_query[result_without["query"]]

        if result_with["avg_ms"] == 0:
            speedup = 0
        else:
            speedup = result_without["avg_ms"] / result_with["avg_ms"]

        print(
            f"{result_without['query']}: "
            f"without={result_without['avg_ms']:.4f} ms | "
            f"with={result_with['avg_ms']:.4f} ms | "
            f"speedup={speedup:.2f}x"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Run WikiBoxd micro-benchmarks with and without MongoDB indexes."
    )
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument(
        "--keep-indexes",
        action="store_true",
        help="Keep project indexes after benchmark execution.",
    )

    args = parser.parse_args()
    db = get_database()

    print("Preparing benchmark without project indexes...")
    drop_indexes(db)
    without_indexes = run_suite(
        db=db,
        label="without indexes",
        iterations=args.iterations,
        warmup=args.warmup,
    )

    print("\nCreating project indexes...")
    create_indexes(db)
    with_indexes = run_suite(
        db=db,
        label="with indexes",
        iterations=args.iterations,
        warmup=args.warmup,
    )

    print_comparison(without_indexes, with_indexes)

    if not args.keep_indexes:
        print("\nDropping project indexes after benchmark...")
        drop_indexes(db)
    else:
        print("\nKeeping project indexes.")


if __name__ == "__main__":
    main()