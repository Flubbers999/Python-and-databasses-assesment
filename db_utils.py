import sqlite3
from contextlib import contextmanager

DATABASE_PATH = "C:\\Users\\GeorgeHeathcote\\Desktop\\DB folder resturaunt\\Restaurant_DB.db"


@contextmanager
def database_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    try:
        yield connection
    finally:
        connection.close()


def fetch_one(query, parameters=()):
    with database_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(query, parameters)
        return cursor.fetchone()


def fetch_all(query, parameters=()):
    with database_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(query, parameters)
        return cursor.fetchall()


def next_prefixed_id(existing_ids, prefix, first_number=1, width=0):
    numbers = []
    for existing_id in existing_ids:
        if existing_id and existing_id.startswith(prefix):
            suffix = existing_id[len(prefix):]
            if suffix.isdigit():
                numbers.append(int(suffix))

    next_number = max(numbers, default=first_number - 1) + 1
    return f"{prefix}{next_number:0{width}d}" if width else f"{prefix}{next_number}"
