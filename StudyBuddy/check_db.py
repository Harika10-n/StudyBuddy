import sqlite3
from app import init_db, DATABASE

init_db()

connection = sqlite3.connect(DATABASE)

tables = connection.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
""").fetchall()

print("\n========== STUDYBUDDY DATABASE REPORT ==========\n")

for table in tables:
    table_name = table[0]

    count = connection.execute(
        f'SELECT COUNT(*) FROM "{table_name}"'
    ).fetchone()[0]

    print(f"{table_name}: {count} records")

print("\n========== COURSE SUBJECT MAPPING ==========\n")

courses = connection.execute("""
    SELECT courses.course_name, subjects.name
    FROM courses
    LEFT JOIN subjects
    ON courses.subject_id = subjects.id
""").fetchall()

for course in courses:
    print(course)

connection.close()

print("\nDatabase check completed!")