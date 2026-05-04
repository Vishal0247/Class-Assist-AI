import os
import psycopg2
from psycopg2 import pool

_pg_pool = None

def init_pool():
    global _pg_pool
    if _pg_pool is None:
        db_url = os.getenv("DATABASE_URL")
        if db_url:
            _pg_pool = pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=20,
                dsn=db_url,
                connect_timeout=5
            )
        else:
            _pg_pool = pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=20,
                host=os.getenv("DB_HOST", "localhost"),
                database=os.getenv("DB_NAME", "College_AI"),
                user=os.getenv("DB_USER", "postgres"),
                password=os.getenv("DB_PASSWORD", "postgres"),
                port=os.getenv("DB_PORT", "5432"),
                connect_timeout=5
            )
    return _pg_pool

class PooledConnWrapper:
    def __init__(self):
        self.pool = init_pool()
        self.conn = self.pool.getconn()

    def cursor(self, *args, **kwargs):
        return self.conn.cursor(*args, **kwargs)

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.pool.putconn(self.conn)

    def __enter__(self):
        self.conn.__enter__()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return self.conn.__exit__(exc_type, exc_val, exc_tb)

def get_connection():
    return PooledConnWrapper()

def init_db() -> None:
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS teachers (
                        id SERIAL PRIMARY KEY,
                        section VARCHAR(50) NOT NULL,
                        subject VARCHAR(100) NOT NULL,
                        course_code VARCHAR(50) NOT NULL DEFAULT '',
                        teacher VARCHAR(150) NOT NULL
                    )
                    """
                )
                # Add course_code column to existing tables that don't have it
                cursor.execute(
                    """
                    ALTER TABLE teachers
                    ADD COLUMN IF NOT EXISTS course_code VARCHAR(50) NOT NULL DEFAULT '',
                    ADD COLUMN IF NOT EXISTS cabin VARCHAR(50) DEFAULT '',
                    ADD COLUMN IF NOT EXISTS lectures SMALLINT DEFAULT 0,
                    ADD COLUMN IF NOT EXISTS tutorials SMALLINT DEFAULT 0,
                    ADD COLUMN IF NOT EXISTS practicals SMALLINT DEFAULT 0,
                    ADD COLUMN IF NOT EXISTS credits SMALLINT DEFAULT 0
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS reviews (
                        id SERIAL PRIMARY KEY,
                        section VARCHAR(50) NOT NULL,
                        subject VARCHAR(100) NOT NULL,
                        teacher VARCHAR(150) NOT NULL,
                        rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
                        review_text TEXT,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS timetables (
                        id SERIAL PRIMARY KEY,
                        section VARCHAR(50) UNIQUE NOT NULL,
                        content_text TEXT NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS syllabi (
                        id SERIAL PRIMARY KEY,
                        subject VARCHAR(100) UNIQUE NOT NULL,
                        content_text TEXT NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                # Add unique constraint to prevent duplicates
                cursor.execute(
                    """
                    DO $$ 
                    BEGIN 
                        IF NOT EXISTS (
                            SELECT 1 FROM pg_constraint WHERE conname = 'unique_teacher_assignment'
                        ) THEN 
                            ALTER TABLE teachers ADD CONSTRAINT unique_teacher_assignment UNIQUE (section, subject, course_code, teacher); 
                        END IF; 
                    END $$;
                    """
                )

                # Rebuild FTS index to include course_code
                cursor.execute("DROP INDEX IF EXISTS idx_teachers_search")
                cursor.execute(
                    """
                    CREATE INDEX idx_teachers_search ON teachers
                    USING GIN (
                        (
                            setweight(to_tsvector('simple', COALESCE(section, '')), 'A') ||
                            setweight(to_tsvector('simple', COALESCE(subject, '')), 'B') ||
                            setweight(to_tsvector('simple', COALESCE(course_code, '')), 'B') ||
                            setweight(to_tsvector('simple', COALESCE(teacher, '')), 'C')
                        )
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_reviews_teacher_created
                    ON reviews (teacher, created_at DESC)
                    """
                )

    finally:
        conn.close()


def add_teacher(section, subject, course_code, teacher, cabin="", lectures=0, tutorials=0, practicals=0, credits=0) -> None:
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO teachers (section, subject, course_code, teacher, cabin, lectures, tutorials, practicals, credits)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT ON CONSTRAINT unique_teacher_assignment DO NOTHING
                    """,
                    (section.strip().upper(), subject.strip().upper(), course_code.strip().upper(), teacher.strip(), cabin.strip(), lectures, tutorials, practicals, credits)
                )
    finally:
        conn.close()


def bulk_add_teachers(teacher_list) -> int:
    """
    Adds multiple teachers in a single transaction.
    teacher_list should be a list of dicts: [{'section': '...', 'subject': '...', 'course_code': '...', 'teacher': '...'}]
    Returns the number of rows successfully inserted.
    """
    conn = get_connection()
    count = 0
    try:
        with conn:
            with conn.cursor() as cursor:
                for item in teacher_list:
                    sec = item.get("section", "").strip().upper()
                    subj = item.get("subject", "").strip().upper()
                    code = item.get("course_code", "").strip().upper()
                    teacher = item.get("teacher", "").strip()
                    cabin = item.get("cabin", "").strip()
                    lectures = item.get("lectures", 0)
                    tutorials = item.get("tutorials", 0)
                    practicals = item.get("practicals", 0)
                    credits = item.get("credits", 0)

                    # Extract cabin from teacher name if it was somehow appended (e.g., "Dr. Swapnil Srivastava ( 27-203-CH16 )")
                    if not cabin and '(' in teacher and ')' in teacher:
                        import re
                        match = re.search(r'\((.*?)\)', teacher)
                        if match:
                            cabin = match.group(1).strip()
                            teacher = re.sub(r'\(.*?\)', '', teacher).strip()

                    if not (sec and subj and teacher):
                        continue

                    cursor.execute(
                        """
                        INSERT INTO teachers (section, subject, course_code, teacher, cabin, lectures, tutorials, practicals, credits)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT ON CONSTRAINT unique_teacher_assignment DO NOTHING
                        """,
                        (sec, subj, code, teacher, cabin, lectures, tutorials, practicals, credits),
                    )
                    count += cursor.rowcount
        return count
    finally:
        conn.close()

def update_teacher(old_section, old_subject, old_teacher, new_section, new_subject, new_course_code, new_teacher, cabin="", lectures=0, tutorials=0, practicals=0, credits=0) -> None:
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE teachers
                    SET section = %s, subject = %s, course_code = %s, teacher = %s, cabin = %s, lectures = %s, tutorials = %s, practicals = %s, credits = %s
                    WHERE section = %s AND subject = %s AND teacher = %s
                    """,
                    (
                        new_section.strip().upper(), new_subject.strip().upper(), new_course_code.strip().upper(), new_teacher.strip(), cabin.strip(), lectures, tutorials, practicals, credits,
                        old_section.strip().upper(), old_subject.strip().upper(), old_teacher.strip()
                    )
                )
    finally:
        conn.close()

def remove_teacher(section, subject, teacher) -> None:
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM teachers
                    WHERE section = %s AND subject = %s AND teacher = %s
                    """,
                    (section.strip().upper(), subject.strip().upper(), teacher.strip())
                )
    finally:
        conn.close()


def get_all_teachers():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT DISTINCT ON (UPPER(section), UPPER(subject), UPPER(teacher), UPPER(course_code)) section, subject, teacher, course_code, cabin, lectures, tutorials, practicals, credits FROM teachers ORDER BY UPPER(section), UPPER(subject), UPPER(teacher), UPPER(course_code)"
            )
            return cursor.fetchall()
    finally:
        conn.close()


def find_teacher(section, subject):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT teacher FROM teachers WHERE section = %s AND subject = %s LIMIT 1",
                (section.strip().upper(), subject.strip().upper())
            )
            row = cursor.fetchone()
            return row[0] if row else None
    finally:
        conn.close()


def search_teachers_full_text(query, limit=20):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    section,
                    subject,
                    teacher,
                    ts_rank(
                        (
                            setweight(to_tsvector('simple', COALESCE(section, '')), 'A') ||
                            setweight(to_tsvector('simple', COALESCE(subject, '')), 'B') ||
                            setweight(to_tsvector('simple', COALESCE(teacher, '')), 'C')
                        ),
                        plainto_tsquery('simple', %s)
                    ) AS rank
                FROM teachers
                WHERE (
                    setweight(to_tsvector('simple', COALESCE(section, '')), 'A') ||
                    setweight(to_tsvector('simple', COALESCE(subject, '')), 'B') ||
                    setweight(to_tsvector('simple', COALESCE(teacher, '')), 'C')
                ) @@ plainto_tsquery('simple', %s)
                ORDER BY rank DESC, section, subject, teacher
                LIMIT %s
                """,
                (query, query, limit)
            )
            return cursor.fetchall()
    finally:
        conn.close()


def add_review(section, subject, teacher, rating, review_text="") -> None:
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO reviews (section, subject, teacher, rating, review_text)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        section.strip().upper(),
                        subject.strip().upper(),
                        teacher.strip(),
                        int(rating),
                        review_text.strip()
                    )
                )
    finally:
        conn.close()


def get_recent_reviews(limit=10):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT section, subject, teacher, rating, review_text, created_at
                FROM reviews
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (limit,)
            )
            return cursor.fetchall()
    finally:
        conn.close()


def get_rating_summary():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT teacher, ROUND(AVG(rating)::numeric, 2) AS avg_rating, COUNT(*) AS total_reviews
                FROM reviews
                GROUP BY teacher
                ORDER BY avg_rating DESC, total_reviews DESC, teacher ASC
                """
            )
            return cursor.fetchall()
    finally:
        conn.close()


def get_teacher_feedback(teacher, limit=5):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT ROUND(AVG(rating)::numeric, 2) AS avg_rating, COUNT(*) AS total_reviews
                FROM reviews
                WHERE UPPER(teacher) = UPPER(%s)
                """,
                (teacher.strip(),)
            )
            avg_rating, total_reviews = cursor.fetchone()

            cursor.execute(
                """
                SELECT rating, review_text, created_at
                FROM reviews
                WHERE UPPER(teacher) = UPPER(%s)
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (teacher.strip(), limit)
            )
            recent_reviews = cursor.fetchall()

            return {
                "average_rating": float(avg_rating) if avg_rating is not None else None,
                "total_reviews": int(total_reviews or 0),
                "recent_reviews": recent_reviews,
            }
    finally:
        conn.close()


def get_teacher_sections(teacher_name):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT section
                FROM teachers
                WHERE UPPER(teacher) = UPPER(%s)
                ORDER BY section
                """,
                (teacher_name.strip(),)
            )
            return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


def get_teacher_subjects(teacher_name):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT subject
                FROM teachers
                WHERE UPPER(teacher) = UPPER(%s)
                ORDER BY subject
                """,
                (teacher_name.strip(),)
            )
            return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


def get_teacher_rating(teacher_name):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT ROUND(AVG(rating)::numeric, 2) AS avg_rating, COUNT(*) AS total_reviews
                FROM reviews
                WHERE UPPER(teacher) = UPPER(%s)
                """,
                (teacher_name.strip(),)
            )
            avg_rating, total_reviews = cursor.fetchone()
            return {
                "average_rating": float(avg_rating) if avg_rating is not None else None,
                "total_reviews": int(total_reviews or 0),
            }
    finally:
        conn.close()


def get_teacher_reviews(teacher_name, limit=5):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT rating, review_text, created_at
                FROM reviews
                WHERE UPPER(teacher) = UPPER(%s)
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (teacher_name.strip(), limit)
            )
            return cursor.fetchall()
    finally:
        conn.close()


def get_teachers_by_section(section):
    """Find all teachers teaching in a specific section"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT teacher
                FROM teachers
                WHERE UPPER(section) = UPPER(%s)
                ORDER BY teacher
                """,
                (section.strip(),)
            )
            return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


def get_teachers_by_subject(subject):
    """Find all teachers teaching a specific subject"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT teacher
                FROM teachers
                WHERE UPPER(subject) = UPPER(%s)
                ORDER BY teacher
                """,
                (subject.strip(),)
            )
            return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


def get_teachers_by_course_code(course_code):
    """Find all teachers whose course_code matches the given code"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT teacher
                FROM teachers
                WHERE UPPER(course_code) = UPPER(%s)
                ORDER BY teacher
                """,
                (course_code.strip(),)
            )
            return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


def get_subject_by_course_code(course_code):
    """Get the subject name for a course code"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT subject
                FROM teachers
                WHERE UPPER(course_code) = UPPER(%s)
                LIMIT 1
                """,
                (course_code.strip(),)
            )
            row = cursor.fetchone()
            return row[0] if row else None
    finally:
        conn.close()

import math
from collections import Counter
import re

def text_to_vector(text: str):
    words = re.findall(r'\w+', text.lower())
    return Counter(words)

def get_cosine(vec1, vec2):
    intersection = set(vec1.keys()) & set(vec2.keys())
    numerator = sum([vec1[x] * vec2[x] for x in intersection])
    sum1 = sum([val**2 for val in vec1.values()])
    sum2 = sum([val**2 for val in vec2.values()])
    denominator = math.sqrt(sum1) * math.sqrt(sum2)
    return float(numerator) / denominator if denominator else 0.0

def get_all_reviews():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT section, subject, teacher, rating, review_text FROM reviews")
            return cursor.fetchall()
    except Exception:
        return []
    finally:
        conn.close()

def semantic_search_reviews(query: str, limit: int = 5):
    all_reviews = get_all_reviews()
        
    query_vec = text_to_vector(query)
    results = []
    
    for rev in all_reviews:
        text = rev[4]
        if not text: continue
        rev_vec = text_to_vector(text)
        sim = get_cosine(query_vec, rev_vec)
        if sim > 0:
            results.append({
                "similarity": sim,
                "teacher": rev[2],
                "subject": rev[1],
                "rating": rev[3],
                "review_text": text
            })
            
    results.sort(key=lambda x: x["similarity"], reverse=True)
    return results[:limit]

def add_timetable(section: str, content: str):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
            INSERT INTO timetables (section, content_text) 
            VALUES (%s, %s)
            ON CONFLICT (section) DO UPDATE SET content_text = EXCLUDED.content_text, updated_at = CURRENT_TIMESTAMP
            """, (section.strip().upper(), content.strip()))
        conn.commit()
    finally:
        conn.close()

def get_timetable(section: str):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT content_text FROM timetables WHERE section = %s", (section.strip().upper(),))
            row = cursor.fetchone()
            return row[0] if row else None
    finally:
        conn.close()
        
def add_syllabus(subject: str, content: str):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
            INSERT INTO syllabi (subject, content_text) 
            VALUES (%s, %s)
            ON CONFLICT (subject) DO UPDATE SET content_text = EXCLUDED.content_text, updated_at = CURRENT_TIMESTAMP
            """, (subject.strip().upper(), content.strip()))
        conn.commit()
    finally:
        conn.close()

def get_syllabus(subject: str):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT content_text FROM syllabi WHERE UPPER(subject) = %s", (subject.strip().upper(),))
            row = cursor.fetchone()
            return row[0] if row else None
    finally:
        conn.close()