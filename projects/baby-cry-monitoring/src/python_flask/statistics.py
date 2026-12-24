import sqlite3

DB_PATH = "data/baby_monitor.db"


def get_today_count():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM monitoring
        WHERE DATE(timestamp) = DATE('now')
    """)

    total = cursor.fetchone()[0]

    conn.close()

    return total


def get_tenang_percentage():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM monitoring
    """)

    total = cursor.fetchone()[0]

    if total == 0:
        conn.close()
        return 0

    cursor.execute("""
        SELECT COUNT(*)
        FROM monitoring
        WHERE status = 'TENANG'
    """)

    tenang = cursor.fetchone()[0]

    conn.close()

    return int((tenang / total) * 100)