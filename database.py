import sqlite3
from pathlib import Path

import streamlit as st
from supabase import create_client

DB_PATH = Path(__file__).parent / "weatherwise.db"


# ---------------- DATABASE CONNECTION ----------------

def _connect():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# ---------------- SUPABASE CONNECTION ----------------

def _cloud_client():
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]

        if not url or not key:
            return None

        return create_client(url, key)

    except Exception:
        return None


def get_storage_mode():
    return "Supabase Cloud" if _cloud_client() else "Local SQLite"


# ---------------- INITIALIZE DATABASE ----------------

def init_db():
    with _connect() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city TEXT NOT NULL,
                searched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                city TEXT NOT NULL UNIQUE,
                added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


# ---------------- ADD SEARCH HISTORY ----------------

def add_history(city):

    city = city.strip()

    if not city:
        return

    client = _cloud_client()

    if client:
        try:
            client.table("search_history").insert(
                {"city": city}
            ).execute()

            return

        except Exception as error:
            raise RuntimeError(
                f"Supabase history insert failed: {error}"
            ) from error

    with _connect() as connection:
        connection.execute(
            "INSERT INTO search_history(city) VALUES (?)",
            (city,)
        )


# ---------------- GET SEARCH HISTORY ----------------

def get_history(limit=10):

    client = _cloud_client()

    if client:
        try:
            response = (
                client.table("search_history")
                .select("city")
                .order("searched_at", desc=True)
                .limit(limit)
                .execute()
            )

            rows = response.data or []

            seen = set()
            result = []

            for row in rows:

                city = row["city"]

                if city not in seen:
                    seen.add(city)
                    result.append(city)

            return result

        except Exception as error:
            raise RuntimeError(
                f"Supabase history retrieval failed: {error}"
            ) from error

    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT city
            FROM search_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    seen = set()
    result = []

    for (city,) in rows:

        if city not in seen:
            seen.add(city)
            result.append(city)

    return result


# ---------------- CLEAR SEARCH HISTORY ----------------

def clear_history():

    client = _cloud_client()

    if client:
        try:
            client.table("search_history").delete().gte(
                "id", 0
            ).execute()

            return

        except Exception as error:
            raise RuntimeError(
                f"Supabase history deletion failed: {error}"
            ) from error

    with _connect() as connection:
        connection.execute("DELETE FROM search_history")


# ---------------- ADD FAVORITE CITY ----------------

def add_favorite(city):

    city = city.strip()

    if not city:
        return

    client = _cloud_client()

    if client:
        try:
            client.table("favorites").upsert(
                {"city": city},
                on_conflict="city"
            ).execute()

            return

        except Exception as error:
            raise RuntimeError(
                f"Supabase favorite insert failed: {error}"
            ) from error

    with _connect() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO favorites(city) VALUES (?)",
            (city,)
        )


# ---------------- REMOVE FAVORITE CITY ----------------

def remove_favorite(city):

    client = _cloud_client()

    if client:
        try:
            client.table("favorites").delete().eq(
                "city", city
            ).execute()

            return

        except Exception as error:
            raise RuntimeError(
                f"Supabase favorite deletion failed: {error}"
            ) from error

    with _connect() as connection:
        connection.execute(
            "DELETE FROM favorites WHERE city = ?",
            (city,)
        )


# ---------------- GET FAVORITES ----------------

def get_favorites():

    client = _cloud_client()

    if client:
        try:
            response = (
                client.table("favorites")
                .select("city")
                .order("city")
                .execute()
            )

            return [
                row["city"]
                for row in (response.data or [])
            ]

        except Exception as error:
            raise RuntimeError(
                f"Supabase favorites retrieval failed: {error}"
            ) from error

    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT city
            FROM favorites
            ORDER BY city COLLATE NOCASE
            """
        ).fetchall()

    return [row[0] for row in rows]