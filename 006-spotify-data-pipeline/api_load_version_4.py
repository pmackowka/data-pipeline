"""
Step 4 of 4: the full pipeline. Extracts yesterday's recently-played tracks
from the Spotify API, validates them, and appends new rows to a local
SQLite database (played_at is the primary key, so re-runs are idempotent).
"""

import datetime
import os
import sqlite3

import pandas as pd
import requests

USER_ID = os.getenv("SPOTIFY_USER_ID")
TOKEN = os.getenv("SPOTIFY_TOKEN")


def check_if_valid_data(df: pd.DataFrame) -> bool:
    if df.empty:
        print("No songs downloaded. Finishing execution")
        return False

    if not pd.Series(df['played_at']).is_unique:
        raise Exception("Primary Key check is violated")

    if df.isnull().values.any():
        raise Exception("Null values found")

    yesterday = (datetime.datetime.now() - datetime.timedelta(days=1)).date()

    timestamps = df["timestamp"].tolist()
    for timestamp in timestamps:
        timestamp_date = datetime.datetime.strptime(timestamp, '%Y-%m-%d').date()
        if timestamp_date != yesterday:
            print(f"Warning: A song with timestamp {timestamp} is not from yesterday.")

    return True


if __name__ == "__main__":

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {TOKEN}",
    }

    today = datetime.datetime.now()
    yesterday = today - datetime.timedelta(days=1)
    yesterday_unix_timestamp = int(yesterday.timestamp()) * 1000

    r = requests.get(
        "https://api.spotify.com/v1/me/player/recently-played",
        headers=headers,
        params={"after": yesterday_unix_timestamp, "limit": 50},  # 50 = maksimum API, domyślnie 20
        timeout=30,
    )

    r.raise_for_status()
    data = r.json()

    song_names = []
    artist_names = []
    played_at_list = []
    timestamps = []

    for song in data["items"]:
        song_names.append(song["track"]["name"])
        artist_names.append(song["track"]["artists"][0]["name"])
        played_at_list.append(song["played_at"])
        timestamps.append(song["played_at"][0:10])

    song_dict = {
        "song_name": song_names,
        "artist_name": artist_names,
        "played_at": played_at_list,
        "timestamp": timestamps,
    }

    song_df = pd.DataFrame(song_dict, columns=["song_name", "artist_name", "played_at", "timestamp"])

    if not check_if_valid_data(song_df):
        exit(1)

    print("Data is valid, proceeding to the Load step")

    conn = sqlite3.connect('my_played_tracks.sqlite')
    cursor = conn.cursor()

    sql_query = """
    CREATE TABLE IF NOT EXISTS my_played_tracks(
        song_name VARCHAR(200),
        artist_name VARCHAR(200),
        played_at VARCHAR(200),
        timestamp VARCHAR(200),
        CONSTRAINT primary_key_constraint PRIMARY KEY (played_at)
    )
    """

    cursor.execute(sql_query)
    print("Database connection opened successfully")

    # OR IGNORE pomija tylko wiersze z istniejącym played_at. Zwykły INSERT całej paczki przy jednym
    # duplikacie wycofuje wszystko, więc nowe utwory z tego samego pobrania by przepadły.
    cursor.executemany(
        "INSERT OR IGNORE INTO my_played_tracks (song_name, artist_name, played_at, timestamp) VALUES (?, ?, ?, ?)",
        song_df.itertuples(index=False, name=None),
    )
    conn.commit()
    print(f"New rows added: {cursor.rowcount}")

    conn.close()
    print("Database connection closed successfully")
