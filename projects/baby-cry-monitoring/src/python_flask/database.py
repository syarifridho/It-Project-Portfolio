import sqlite3
import os

DB_PATH = "data/baby_monitor.db"


def create_database():

    os.makedirs(
        "data",
        exist_ok=True
    )

    conn = sqlite3.connect(
        DB_PATH
    )

    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS monitoring (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        amplitude INTEGER,

        motion INTEGER,

        status TEXT,

        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP

    )
    """)

    conn.commit()

    conn.close()


def save_data(
        amplitude,
        motion,
        status
):

    conn = sqlite3.connect(
        DB_PATH
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO monitoring
        (
            amplitude,
            motion,
            status
        )
        VALUES
        (?, ?, ?)
        """,
        (
            amplitude,
            motion,
            status
        )
    )

    conn.commit()

    conn.close()