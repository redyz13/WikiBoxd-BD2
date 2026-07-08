import os
from functools import lru_cache

from pymongo import MongoClient


DEFAULT_MONGO_URI = "mongodb://mongo:27017/"
DEFAULT_DB_NAME = "wikiboxd"


def get_mongo_uri() -> str:
    return os.getenv("MONGO_URI", DEFAULT_MONGO_URI)


def get_db_name() -> str:
    return os.getenv("MONGO_DB", DEFAULT_DB_NAME)


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(get_mongo_uri())


def get_database():
    return get_client()[get_db_name()]


def get_collection(collection_name: str):
    return get_database()[collection_name]


def ping_database() -> bool:
    get_client().admin.command("ping")
    return True