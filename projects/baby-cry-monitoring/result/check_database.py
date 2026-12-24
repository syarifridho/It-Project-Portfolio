import sqlite3

conn = sqlite3.connect(
    "data/baby_monitor.db"
)

cursor = conn.cursor()

print("\n===== TOTAL DATA =====")

cursor.execute("""
SELECT COUNT(*)
FROM monitoring
""")

print(
    cursor.fetchone()[0]
)

print("\n===== STATUS =====")

cursor.execute("""
SELECT status,
COUNT(*)
FROM monitoring
GROUP BY status
""")

for row in cursor.fetchall():

    print(row)

print("\n===== DATA TERAKHIR =====")

cursor.execute("""
SELECT *
FROM monitoring
ORDER BY id DESC
LIMIT 10
""")

for row in cursor.fetchall():

    print(row)

conn.close()