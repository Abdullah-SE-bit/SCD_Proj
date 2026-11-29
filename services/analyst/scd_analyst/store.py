"""M7's tables in the knowledge database (niches, niche_stats), and a read of M6's cards."""

import importlib
import json
from collections.abc import Callable, Generator
from contextlib import contextmanager
from typing import Any
from urllib.parse import quote, unquote, urlsplit

TABLES = (
    "CREATE TABLE IF NOT EXISTS niches (name TEXT PRIMARY KEY, label TEXT NOT NULL, document TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS niche_stats (niche TEXT NOT NULL, month TEXT NOT NULL, count INTEGER NOT NULL, "
    "PRIMARY KEY (niche, month))",
    "CREATE TABLE IF NOT EXISTS niche_map (id INTEGER PRIMARY KEY, document TEXT NOT NULL)",  # as_of and totals
)


class Unavailable(Exception):
    """The database could not be used."""


def database_url(env: Any) -> str | None:
    if env.get("DATABASE_URL"):
        return env["DATABASE_URL"]
    names = ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_HOST", "POSTGRES_DB")
    if not all(env.get(name) for name in names):
        return None
    user, password, host, database = (env[name] for name in names)
    return f"postgresql://{quote(user, safe='')}:{quote(password, safe='')}@{host}:5432/{database}"


class Store:
    def __init__(self, connect: Callable[[], Any]) -> None:
        self.connect = connect

    @classmethod
    def from_url(cls, url: str) -> "Store":
        parts = urlsplit(url)
        settings = {"user": unquote(parts.username or ""), "password": unquote(parts.password or ""),
                    "host": parts.hostname, "port": parts.port or 5432, "database": parts.path.lstrip("/")}
        return cls(lambda: importlib.import_module("pg8000.dbapi").connect(**settings))

    @contextmanager
    def transaction(self) -> Generator[Any]:
        try:
            connection = self.connect()
            try:
                yield connection.cursor()
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
            finally:
                connection.close()
        except Exception as error:  # any driver or network error
            raise Unavailable(f"knowledge database: {type(error).__name__}") from error

    def cards(self) -> list[dict[str, Any]]:
        with self.transaction() as cursor:
            cursor.execute("SELECT document FROM cards ORDER BY id")
            return [json.loads(row[0]) for row in cursor.fetchall()]

    def save(self, found: dict[str, Any]) -> None:
        """Replace the stored map in one transaction, so a rerun is safe and a reader sees one run."""
        with self.transaction() as cursor:
            for statement in TABLES:
                cursor.execute(statement)
            for table in ("niches", "niche_stats", "niche_map"):
                cursor.execute(f"DELETE FROM {table}")  # nosec B608 - fixed names
            header = {**found, "niches": [n["name"] for n in found["niches"]]}  # keeps the order
            cursor.execute("INSERT INTO niche_map (id, document) VALUES (1, %s)", (json.dumps(header),))
            for niche in found["niches"]:
                cursor.execute("INSERT INTO niches (name, label, document) VALUES (%s, %s, %s)",
                               (niche["name"], niche["label"], json.dumps(niche)))
                for point in niche["series"]:
                    cursor.execute("INSERT INTO niche_stats (niche, month, count) VALUES (%s, %s, %s)",
                                   (niche["name"], point["month"], point["count"]))

    def load(self) -> dict[str, Any] | None:
        """The stored map, or None before the first run."""
        with self.transaction() as cursor:
            for statement in TABLES:
                cursor.execute(statement)
            cursor.execute("SELECT document FROM niche_map WHERE id = 1")
            row = cursor.fetchone()
            if row is None:
                return None
            header = json.loads(row[0])
            cursor.execute("SELECT name, document FROM niches")
            documents = {name: json.loads(document) for name, document in cursor.fetchall()}
        return {**header, "niches": [documents[name] for name in header["niches"]]}
