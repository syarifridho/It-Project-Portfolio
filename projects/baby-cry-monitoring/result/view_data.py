import sqlite3

conn = sqlite3.connect(
    "data/baby_monitor.db"
)

cursor = conn.cursor()

cursor.execute("""
    SELECT *
    FROM monitoring
    ORDER BY id DESC
    LIMIT 20
""")

rows = cursor.fetchall()

print("\n===== DATA TERAKHIR =====\n")

for row in rows:
    print(row)

conn.close()