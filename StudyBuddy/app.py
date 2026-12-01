import os
import sqlite3
import secrets
import hashlib
import time
import requests
import markdown

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# ==========================================
# 1. APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "studybuddy-local-development-key"
)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "studybuddy.db")


# ==========================================
# 2. DATABASE CONNECTION
# ==========================================

def get_db_connection():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ==========================================
# 3. INITIALIZE DATABASE
# ==========================================

def init_db():

    connection = get_db_connection()

    # USERS TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    user_columns = connection.execute(
        "PRAGMA table_info(users)"
    ).fetchall()

    column_names = [column["name"] for column in user_columns]

    if "role" not in column_names:
        connection.execute(
            "ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'student'"
        )

    connection.execute("""
        UPDATE users
        SET role = 'student'
        WHERE role IS NULL
    """)

    admin_email = "1sj24cs039@gmail.com"

    connection.execute(
        "UPDATE users SET role = 'admin' WHERE email = ?",
        (admin_email,)
    )

    # PASSWORD RESET TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS password_resets (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            used INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # SUBJECTS TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL
        )
    """)

    # QUESTIONS TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            explanation TEXT NOT NULL,
            FOREIGN KEY (subject_id) REFERENCES subjects(id)
        )
    """)

    # QUIZ ATTEMPTS TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (subject_id) REFERENCES subjects(id)
        )
    """)

    # QUIZ ANSWERS TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS quiz_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            selected_option TEXT,
            is_correct INTEGER NOT NULL,
            FOREIGN KEY (attempt_id) REFERENCES quiz_attempts(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    """)

    # AI CHAT HISTORY TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS ai_chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # COURSES TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL
        )
    """)

    # COURSE ENROLLMENTS TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS course_enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Enrolled',
            enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (course_id) REFERENCES courses(id),
            UNIQUE(user_id, course_id)
        )
    """)

    # INSERT SAMPLE COURSES
    course_count = connection.execute(
        "SELECT COUNT(*) FROM courses"
    ).fetchone()[0]

    if course_count == 0:

        courses_data = [
            (
                "Python Programming",
                "Learn Python programming fundamentals."
            ),
            (
                "Web Development",
                "Learn HTML, CSS and JavaScript."
            ),
            (
                "Database Management",
                "Learn SQL and DBMS concepts."
            ),
            (
                "Data Structures",
                "Learn important data structures and algorithms."
            )
        ]

        connection.executemany(
            """
            INSERT INTO courses (course_name, description)
            VALUES (?, ?)
            """,
            courses_data
        )

    # INSERT SAMPLE SUBJECTS AND QUESTIONS
    subject_count = connection.execute(
        "SELECT COUNT(*) FROM subjects"
    ).fetchone()[0]

    if subject_count == 0:

        subjects_data = [

            (
                "Python Basics",
                "Practise Python fundamentals.",
                [
                    (
                        "Variables and Data Types",
                        "Which symbol assigns a value to a variable in Python?",
                        "==", "=", "!=", "->", "B",
                        "A single equals sign assigns a value."
                    ),
                    (
                        "Variables and Data Types",
                        "Which Python data type represents True or False?",
                        "str", "int", "bool", "list", "C",
                        "The bool data type represents True or False."
                    ),
                    (
                        "Control Flow",
                        "Which keyword starts a conditional statement in Python?",
                        "for", "def", "if", "return", "C",
                        "The if keyword starts a conditional statement."
                    ),
                    (
                        "Control Flow",
                        "Which operator checks whether two values are equal in Python?",
                        "=", "==", "!=", "+", "B",
                        "The double equals operator compares two values."
                    ),
                    (
                        "Functions",
                        "Which keyword is used to define a function in Python?",
                        "function", "def", "define", "fun", "B",
                        "The def keyword defines a Python function."
                    ),
                    (
                        "Functions",
                        "Which keyword sends a value back from a Python function?",
                        "print", "input", "break", "return", "D",
                        "The return keyword sends a result back to the caller."
                    )
                ]
            ),

            (
                "Data Structures",
                "Practise common data structures and their operations.",
                [
                    (
                        "Lists",
                        "What is the index of the first element in a Python list?",
                        "0", "1", "-1", "2", "A",
                        "Python list indexing starts at zero."
                    ),
                    (
                        "Lists",
                        "Which method adds an element to the end of a Python list?",
                        "remove()", "append()", "sort()", "clear()", "B",
                        "The append() method adds an element to the end."
                    ),
                    (
                        "Stacks and Queues",
                        "Which data structure follows the FIFO principle?",
                        "Stack", "Queue", "Tree", "Graph", "B",
                        "A queue follows First In, First Out."
                    ),
                    (
                        "Stacks and Queues",
                        "Which data structure follows the LIFO principle?",
                        "Queue", "Graph", "Stack", "Tree", "C",
                        "A stack follows Last In, First Out."
                    ),
                    (
                        "Linked Lists",
                        "What does a node in a singly linked list usually contain?",
                        "Only an index",
                        "Data and a reference to the next node",
                        "Only a file name",
                        "Only a loop",
                        "B",
                        "A node stores data and a reference to the next node."
                    ),
                    (
                        "Linked Lists",
                        "In a singly linked list, what does the next reference of the last node usually contain?",
                        "The first node",
                        "The previous node",
                        "A random node",
                        "None",
                        "D",
                        "The last node's next reference is usually None."
                    )
                ]
            ),

            (
                "DBMS",
                "Practise database fundamentals and SQL.",
                [
                    (
                        "Database Keys",
                        "Which key uniquely identifies each row in a table?",
                        "Foreign key",
                        "Primary key",
                        "Duplicate key",
                        "Temporary key",
                        "B",
                        "A primary key uniquely identifies each row."
                    ),
                    (
                        "Database Keys",
                        "What is the main purpose of a foreign key?",
                        "To format a table",
                        "To delete every row",
                        "To reference a key in another table",
                        "To rename a database",
                        "C",
                        "A foreign key establishes a relationship between tables."
                    ),
                    (
                        "SQL Queries",
                        "Which SQL command retrieves records from a table?",
                        "SELECT", "REMOVE", "CHANGE", "OPEN", "A",
                        "SELECT retrieves data from database tables."
                    ),
                    (
                        "SQL Queries",
                        "Which SQL clause filters rows using a condition?",
                        "ORDER BY", "WHERE", "GROUP BY", "CREATE", "B",
                        "WHERE selects rows that satisfy a condition."
                    ),
                    (
                        "Normalization",
                        "What is a main purpose of database normalization?",
                        "To increase duplicate data",
                        "To remove all keys",
                        "To reduce unnecessary data redundancy",
                        "To remove all relationships",
                        "C",
                        "Normalization helps reduce redundancy and update anomalies."
                    ),
                    (
                        "Normalization",
                        "Which normal form requires each field to contain an atomic value?",
                        "First Normal Form",
                        "Second Normal Form",
                        "Third Normal Form",
                        "Fourth Normal Form",
                        "A",
                        "First Normal Form requires atomic values in each field."
                    )
                ]
            ),

            (
                "Web Development",
                "Practise HTML, CSS and JavaScript fundamentals.",
                [
                    (
                        "HTML Basics",
                        "Which HTML tag is used to create a hyperlink?",
                        "<link>", "<a>", "<href>", "<url>",
                        "B",
                        "The <a> tag creates hyperlinks in HTML."
                    ),
                    (
                        "HTML Basics",
                        "Which tag is used to display an image in HTML?",
                        "<image>", "<picture>", "<img>", "<src>",
                        "C",
                        "The <img> tag displays images."
                    ),
                    (
                        "HTML Forms",
                        "Which HTML element is used to create a text input?",
                        "<input>", "<text>", "<textbox>", "<formtext>",
                        "A",
                        "The input element creates input fields."
                    ),
                    (
                        "CSS Basics",
                        "Which CSS property changes the text color?",
                        "background", "font-size", "color", "text-style",
                        "C",
                        "The color property changes text color."
                    ),
                    (
                        "CSS Basics",
                        "Which CSS property changes the background color?",
                        "color", "background-color", "font-style", "border",
                        "B",
                        "The background-color property changes the background."
                    ),
                    (
                        "JavaScript Basics",
                        "Which keyword declares a variable in JavaScript?",
                        "int", "var", "define", "string",
                        "B",
                        "The var keyword declares a JavaScript variable."
                    ),
                    (
                        "JavaScript Basics",
                        "Which symbol is used for strict equality in JavaScript?",
                        "=", "==", "===", "!=",
                        "C",
                        "The === operator checks strict equality."
                    ),
                    (
                        "JavaScript Basics",
                        "Which method displays a message in the browser console?",
                        "console.log()", "print()", "display()", "write()",
                        "A",
                        "console.log() displays messages in the browser console."
                    )
                ]
            )
        ]

        for subject_name, description, questions in subjects_data:

            cursor = connection.execute(
                """
                INSERT INTO subjects (name, description)
                VALUES (?, ?)
                """,
                (subject_name, description)
            )

            subject_id = cursor.lastrowid

            for question in questions:

                connection.execute(
                    """
                    INSERT INTO questions (
                        subject_id,
                        topic,
                        question_text,
                        option_a,
                        option_b,
                        option_c,
                        option_d,
                        correct_option,
                        explanation
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (subject_id, *question)
                )

    # CONNECT COURSES WITH QUIZ SUBJECTS
    course_columns = connection.execute(
        "PRAGMA table_info(courses)"
    ).fetchall()

    course_column_names = [
        column["name"] for column in course_columns
    ]

    if "subject_id" not in course_column_names:

        connection.execute(
            "ALTER TABLE courses ADD COLUMN subject_id INTEGER"
        )

    # ENSURE WEB DEVELOPMENT SUBJECT EXISTS
    web_subject = connection.execute(
        "SELECT id FROM subjects WHERE name = ?",
        ("Web Development",)
    ).fetchone()

    if web_subject is None:

        cursor = connection.execute(
            """
            INSERT INTO subjects (name, description)
            VALUES (?, ?)
            """,
            (
                "Web Development",
                "Practise HTML, CSS and JavaScript fundamentals."
            )
        )

        web_subject_id = cursor.lastrowid

    else:

        web_subject_id = web_subject["id"]

    # INSERT WEB DEVELOPMENT QUESTIONS IF NONE EXIST
    existing_questions = connection.execute(
        """
        SELECT COUNT(*)
        FROM questions
        WHERE subject_id = ?
        """,
        (web_subject_id,)
    ).fetchone()[0]

    if existing_questions == 0:

        web_questions = [
            (
                "HTML Basics",
                "Which HTML tag creates a hyperlink?",
                "<link>", "<a>", "<href>", "<url>",
                "B",
                "The <a> tag creates hyperlinks."
            ),
            (
                "HTML Basics",
                "Which tag displays an image in HTML?",
                "<image>", "<picture>", "<img>", "<src>",
                "C",
                "The <img> tag displays images."
            ),
            (
                "HTML Forms",
                "Which element creates a text input?",
                "<input>", "<text>", "<textbox>", "<formtext>",
                "A",
                "The input element creates input fields."
            ),
            (
                "CSS Basics",
                "Which CSS property changes text color?",
                "background", "font-size", "color", "text-style",
                "C",
                "The color property changes text color."
            ),
            (
                "CSS Basics",
                "Which CSS property changes background color?",
                "color", "background-color", "font-style", "border",
                "B",
                "The background-color property changes the background."
            ),
            (
                "JavaScript Basics",
                "Which keyword declares a variable in JavaScript?",
                "int", "var", "define", "string",
                "B",
                "The var keyword declares a JavaScript variable."
            ),
            (
                "JavaScript Basics",
                "Which operator checks strict equality in JavaScript?",
                "=", "==", "===", "!=",
                "C",
                "The === operator checks strict equality."
            ),
            (
                "JavaScript Basics",
                "Which method displays a message in the browser console?",
                "console.log()", "print()", "display()", "write()",
                "A",
                "console.log() displays messages in the console."
            )
        ]

        for question in web_questions:

            connection.execute(
                """
                INSERT INTO questions (
                    subject_id,
                    topic,
                    question_text,
                    option_a,
                    option_b,
                    option_c,
                    option_d,
                    correct_option,
                    explanation
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (web_subject_id, *question)
            )

    # CONNECT WEB DEVELOPMENT COURSE
    connection.execute(
        """
        UPDATE courses
        SET subject_id = ?
        WHERE course_name = ?
        """,
        (web_subject_id, "Web Development")
    )

    course_subject_mapping = [
        ("Python Programming", "Python Basics"),
        ("Database Management", "DBMS"),
        ("Data Structures", "Data Structures")
    ]

    for course_name, subject_name in course_subject_mapping:

        connection.execute(
            """
            UPDATE courses
            SET subject_id = (
                SELECT id
                FROM subjects
                WHERE name = ?
            )
            WHERE course_name = ?
            AND subject_id IS NULL
            """,
            (subject_name, course_name)
        )

    connection.commit()
    connection.close()


# ==========================================
# 4. HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# 5. STUDENT REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:

            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        if len(password) < 8:

            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        password_hash = generate_password_hash(password)

        connection = get_db_connection()

        try:

            connection.execute(
                """
                INSERT INTO users (name, email, password_hash)
                VALUES (?, ?, ?)
                """,
                (name, email, password_hash)
            )

            connection.commit()

        except sqlite3.IntegrityError:

            flash("An account with this email already exists.")
            return redirect(url_for("register"))

        finally:

            connection.close()

        flash("Account created successfully. Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


# ==========================================
# 6. STUDENT LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        selected_role = request.form.get("role", "").strip()

        if selected_role not in ["student", "admin"]:

            flash("Please select Student or Admin.")
            return redirect(url_for("login"))

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if not user or not check_password_hash(
            user["password_hash"], password
        ):

            flash("Invalid email or password.")
            return redirect(url_for("login"))

        if user["role"] != selected_role:

            flash("You are not authorized to use this login type.")
            return redirect(url_for("login"))

        session.clear()

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["role"] = user["role"]

        if user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))

        return redirect(url_for("dashboard"))

    return render_template("login.html")


# ==========================================
# 7. FORGOT PASSWORD
# ==========================================

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()

        connection = get_db_connection()

        try:

            user = connection.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,)
            ).fetchone()

            if user:

                token = secrets.token_urlsafe(32)

                token_hash = hashlib.sha256(
                    token.encode()
                ).hexdigest()

                expires_at = int(time.time()) + 900

                connection.execute(
                    """
                    INSERT INTO password_resets
                    (token_hash, user_id, expires_at, used)
                    VALUES (?, ?, ?, 0)
                    """,
                    (token_hash, user["id"], expires_at)
                )

                connection.commit()

                reset_link = url_for(
                    "reset_password",
                    token=token,
                    _external=True
                )

                app.logger.warning(
                    "LOCAL DEMO PASSWORD RESET LINK: %s",
                    reset_link
                )

        finally:

            connection.close()

        flash(
            "If the account exists, a reset link has been generated. "
            "For this local demo, check the VS Code terminal."
        )

    return render_template("forgot_password.html")


# ==========================================
# 8. RESET PASSWORD
# ==========================================

@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    connection = get_db_connection()

    reset = connection.execute(
        """
        SELECT *
        FROM password_resets
        WHERE token_hash = ?
        AND used = 0
        AND expires_at > ?
        """,
        (token_hash, int(time.time()))
    ).fetchone()

    connection.close()

    if not reset:

        flash("This reset link is invalid or has expired.")
        return redirect(url_for("forgot_password"))

    if request.method == "POST":

        password = request.form.get("password", "")

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if len(password) < 8:

            flash("Password must contain at least 8 characters.")

            return redirect(
                url_for("reset_password", token=token)
            )

        if password != confirm_password:

            flash("Passwords do not match.")

            return redirect(
                url_for("reset_password", token=token)
            )

        connection = get_db_connection()

        try:

            current_reset = connection.execute(
                """
                SELECT *
                FROM password_resets
                WHERE token_hash = ?
                AND used = 0
                AND expires_at > ?
                """,
                (token_hash, int(time.time()))
            ).fetchone()

            if not current_reset:

                flash("This reset link is invalid or has expired.")
                return redirect(url_for("forgot_password"))

            password_hash = generate_password_hash(password)

            connection.execute(
                """
                UPDATE users
                SET password_hash = ?
                WHERE id = ?
                """,
                (password_hash, current_reset["user_id"])
            )

            connection.execute(
                """
                UPDATE password_resets
                SET used = 1
                WHERE user_id = ?
                """,
                (current_reset["user_id"],)
            )

            connection.commit()

        finally:

            connection.close()

        flash("Password changed successfully. Please log in.")
        return redirect(url_for("login"))

    return render_template("reset_password.html")


# ==========================================
# 9. STUDENT DASHBOARD
# ==========================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:

        flash("Please log in to continue.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    # OVERALL QUIZ STATISTICS
    stats_row = connection.execute(
        """
        SELECT
            COUNT(*) AS total_attempts,
            COALESCE(SUM(score), 0) AS total_score,
            COALESCE(SUM(total_questions), 0) AS total_questions
        FROM quiz_attempts
        WHERE user_id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    stats = dict(stats_row)

    if stats["total_questions"] > 0:

        stats["average_percentage"] = round(
            stats["total_score"] * 100 /
            stats["total_questions"]
        )

    else:

        stats["average_percentage"] = 0

    # RECENT QUIZ ATTEMPTS
    recent_attempts = connection.execute(
        """
        SELECT
            quiz_attempts.*,
            subjects.name AS subject_name
        FROM quiz_attempts
        JOIN subjects
            ON quiz_attempts.subject_id = subjects.id
        WHERE quiz_attempts.user_id = ?
        ORDER BY quiz_attempts.id DESC
        LIMIT 5
        """,
        (session["user_id"],)
    ).fetchall()

    recent_attempts = [dict(row) for row in recent_attempts]

    for attempt in recent_attempts:

        attempt["percentage"] = round(
            attempt["score"] * 100 /
            attempt["total_questions"]
        ) if attempt["total_questions"] else 0

    # WEAKEST TOPICS
    weakest_topics = connection.execute(
        """
        SELECT
            subjects.name AS subject_name,
            questions.topic,
            COUNT(*) AS total,
            SUM(quiz_answers.is_correct) AS correct
        FROM quiz_answers
        JOIN quiz_attempts
            ON quiz_answers.attempt_id = quiz_attempts.id
        JOIN questions
            ON quiz_answers.question_id = questions.id
        JOIN subjects
            ON quiz_attempts.subject_id = subjects.id
        WHERE quiz_attempts.user_id = ?
        GROUP BY subjects.id, questions.topic
        ORDER BY
            CAST(SUM(quiz_answers.is_correct) AS REAL) / COUNT(*)
        LIMIT 3
        """,
        (session["user_id"],)
    ).fetchall()

    weakest_topics = [dict(row) for row in weakest_topics]

    for topic in weakest_topics:

        topic["percentage"] = round(
            topic["correct"] * 100 / topic["total"]
        )

    # DAILY STUDY PLAN
    daily_plan = []

    if weakest_topics:

        for topic in weakest_topics:

            daily_plan.append({
                "subject": topic["subject_name"],
                "topic": topic["topic"],
                "duration": "30 minutes",
                "task": "Revise this topic and practise quiz questions."
            })

    else:

        available_subjects = connection.execute(
            """
            SELECT name
            FROM subjects
            ORDER BY id
            LIMIT 3
            """
        ).fetchall()

        for subject in available_subjects:

            daily_plan.append({
                "subject": subject["name"],
                "topic": "Basic concepts",
                "duration": "30 minutes",
                "task": "Study the basic concepts and practise questions."
            })

    connection.close()

    return render_template(
        "dashboard.html",
        name=session["user_name"],
        stats=stats,
        recent_attempts=recent_attempts,
        weakest_topics=weakest_topics,
        daily_plan=daily_plan
    )


# ==========================================
# 10. SUBJECT SELECTION
# ==========================================

@app.route("/subjects")
def subjects():

    if "user_id" not in session:

        flash("Please log in to continue.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    subject_list = connection.execute(
        """
        SELECT
            subjects.*,
            COUNT(questions.id) AS question_count
        FROM subjects
        LEFT JOIN questions
            ON subjects.id = questions.subject_id
        GROUP BY subjects.id
        ORDER BY subjects.name
        """
    ).fetchall()

    connection.close()

    return render_template(
        "subjects.html",
        subjects=subject_list
    )


# ==========================================
# 11. TAKE A QUIZ
# ==========================================

@app.route("/quiz/<int:subject_id>", methods=["GET", "POST"])
def take_quiz(subject_id):

    if "user_id" not in session:

        flash("Please log in to continue.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    subject = connection.execute(
        "SELECT * FROM subjects WHERE id = ?",
        (subject_id,)
    ).fetchone()

    if subject is None:

        connection.close()
        flash("Subject not found.")

        return redirect(url_for("subjects"))

    questions = connection.execute(
        """
        SELECT *
        FROM questions
        WHERE subject_id = ?
        ORDER BY id
        """,
        (subject_id,)
    ).fetchall()

    if request.method == "POST":

        score = 0
        answers = []

        for question in questions:

            selected = request.form.get(
                f"question_{question['id']}", ""
            )

            if selected not in {"A", "B", "C", "D"}:
                selected = ""

            correct = int(
                selected == question["correct_option"]
            )

            score += correct

            answers.append(
                (question["id"], selected, correct)
            )

        cursor = connection.execute(
            """
            INSERT INTO quiz_attempts
            (user_id, subject_id, score, total_questions)
            VALUES (?, ?, ?, ?)
            """,
            (
                session["user_id"],
                subject_id,
                score,
                len(questions)
            )
        )

        attempt_id = cursor.lastrowid

        for question_id, selected, correct in answers:

            connection.execute(
                """
                INSERT INTO quiz_answers
                (attempt_id, question_id, selected_option, is_correct)
                VALUES (?, ?, ?, ?)
                """,
                (attempt_id, question_id, selected, correct)
            )

        connection.commit()
        connection.close()

        return redirect(
            url_for("quiz_result", attempt_id=attempt_id)
        )

    connection.close()

    return render_template(
        "quiz.html",
        subject=subject,
        questions=questions
    )


# ==========================================
# 12. QUIZ RESULTS
# ==========================================

@app.route("/quiz-result/<int:attempt_id>")
def quiz_result(attempt_id):

    if "user_id" not in session:

        flash("Please log in to continue.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    attempt = connection.execute(
        """
        SELECT
            quiz_attempts.*,
            subjects.name AS subject_name
        FROM quiz_attempts
        JOIN subjects
            ON quiz_attempts.subject_id = subjects.id
        WHERE quiz_attempts.id = ?
        AND quiz_attempts.user_id = ?
        """,
        (attempt_id, session["user_id"])
    ).fetchone()

    if attempt is None:

        connection.close()
        flash("Quiz result not found.")

        return redirect(url_for("subjects"))

    attempt = dict(attempt)

    if attempt["total_questions"] > 0:

        attempt["percentage"] = round(
            attempt["score"] * 100 /
            attempt["total_questions"]
        )

    else:

        attempt["percentage"] = 0

    topic_rows = connection.execute(
        """
        SELECT
            questions.topic,
            COUNT(*) AS total,
            SUM(quiz_answers.is_correct) AS correct
        FROM quiz_answers
        JOIN questions
            ON quiz_answers.question_id = questions.id
        WHERE quiz_answers.attempt_id = ?
        GROUP BY questions.topic
        ORDER BY questions.topic
        """,
        (attempt_id,)
    ).fetchall()

    connection.close()

    topic_results = []

    for row in topic_rows:

        topic_results.append({
            "topic": row["topic"],
            "correct": row["correct"],
            "total": row["total"],
            "percentage": round(
                row["correct"] * 100 / row["total"]
            )
        })

    return render_template(
        "quiz_result.html",
        attempt=attempt,
        topic_results=topic_results
    )


# ==========================================
# 13. WEAK-TOPIC TRACKER
# ==========================================

@app.route("/weak-topics")
def weak_topics():

    if "user_id" not in session:

        flash("Please log in to continue.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    rows = connection.execute(
        """
        SELECT
            subjects.name AS subject_name,
            questions.topic,
            COUNT(*) AS total,
            SUM(quiz_answers.is_correct) AS correct
        FROM quiz_answers
        JOIN quiz_attempts
            ON quiz_answers.attempt_id = quiz_attempts.id
        JOIN questions
            ON quiz_answers.question_id = questions.id
        JOIN subjects
            ON quiz_attempts.subject_id = subjects.id
        WHERE quiz_attempts.user_id = ?
        GROUP BY subjects.id, questions.topic
        ORDER BY
            CAST(SUM(quiz_answers.is_correct) AS REAL) / COUNT(*),
            subjects.name,
            questions.topic
        """,
        (session["user_id"],)
    ).fetchall()

    connection.close()

    topic_results = []

    for row in rows:

        topic_results.append({
            "subject_name": row["subject_name"],
            "topic": row["topic"],
            "correct": row["correct"],
            "total": row["total"],
            "percentage": round(
                row["correct"] * 100 / row["total"]
            )
        })

    return render_template(
        "weak_topics.html",
        topic_results=topic_results
    )


# ==========================================
# 14. AI TUTOR USING OLLAMA
# ==========================================

@app.route("/ai-tutor", methods=["GET", "POST"])
def ai_tutor():

    if "user_id" not in session:

        flash("Please log in to continue.")
        return redirect(url_for("login"))

    answer = None
    error = None
    topic = ""
    question = ""

    if request.method == "POST":

        topic = request.form.get("topic", "").strip()
        question = request.form.get("question", "").strip()

        if not topic or not question:

            error = "Please enter both topic and question."

        elif len(topic) > 100 or len(question) > 1000:

            error = "Please enter a shorter question."

        else:

            try:

                response = requests.post(
                    "http://localhost:11434/api/chat",
                    json={
                        "model": "qwen3.5:4b",
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "You are StudyBuddy, an intelligent and friendly AI tutor. "
                                    "Explain concepts clearly, accurately and naturally, like ChatGPT. "
                                    "Use simple English that students can easily understand. "
                                    "Organize answers using meaningful headings and subheadings. "
                                    "Use numbered lists for steps and bullet points for key points. "
                                    "Highlight important terms using Markdown bold formatting. "
                                    "Explain concepts point by point without unnecessary repetition. "
                                    "Include practical examples wherever useful. "
                                    "For programming questions, provide properly formatted code "
                                    "and explain how the code works. "
                                    "For comparison questions, use tables where appropriate. "
                                    "For definition questions, give a clear definition first. "
                                    "Adjust the answer length according to the question. "
                                    "End with a short summary when appropriate."
                                )
                            },
                            {
                                "role": "user",
                                "content": (
                                    f"Topic: {topic}\n"
                                    f"Question: {question}"
                                )
                            }
                        ],
                        "stream": False,
                        "think": False,
                        "keep_alive": "10m",
                        "options": {
                            "temperature": 0.5,
                            "num_predict": 400
                        }
                    },
                    timeout=180
                )

                response.raise_for_status()

                result = response.json()
                raw_answer = result["message"]["content"]

                print("AI ANSWER:", raw_answer)

                connection = get_db_connection()

                connection.execute(
                    """
                    INSERT INTO ai_chat_history
                    (user_id, topic, question, answer)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        session["user_id"],
                        topic,
                        question,
                        raw_answer
                    )
                )

                connection.commit()
                connection.close()

                answer = markdown.markdown(
                    raw_answer,
                    extensions=["fenced_code", "tables"]
                )

            except requests.exceptions.ConnectionError:

                error = "Ollama is not running. Please start Ollama."

            except requests.exceptions.Timeout:

                error = "The AI response took too long. Try again."

            except Exception:

                app.logger.exception("AI Tutor error")
                error = "Unable to generate a response. Please try again."

    return render_template(
        "ai_tutor.html",
        answer=answer,
        error=error,
        topic=topic,
        question=question
    )


# ==========================================
# 15. AI TUTOR CHAT HISTORY
# ==========================================

@app.route("/chat-history")
def chat_history():

    if "user_id" not in session:

        flash("Please log in to continue.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    chats = connection.execute(
        """
        SELECT id, topic, question, answer, created_at
        FROM ai_chat_history
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    connection.close()

    chats = [
        {
            **dict(chat),
            "answer": markdown.markdown(
                chat["answer"],
                extensions=["fenced_code", "tables"]
            )
        }
        for chat in chats
    ]

    return render_template(
        "chat_history.html",
        chats=chats
    )


# ==========================================
# 16. STUDENT PROFILE
# ==========================================

@app.route("/profile")
def profile():

    if "user_id" not in session:

        flash("Please log in to view your profile.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    user = connection.execute(
        """
        SELECT id, name, email, created_at
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    connection.close()

    if not user:

        session.clear()
        flash("Please log in again.")

        return redirect(url_for("login"))

    return render_template(
        "profile.html",
        user=user
    )


# ==========================================
# 17. LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    flash("You have logged out successfully.")

    return redirect(url_for("home"))


# ==========================================
# 18. STUDENT COURSES
# ==========================================

@app.route("/courses")
def courses():

    if "user_id" not in session:

        flash("Please log in to continue.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    course_list = connection.execute(
        """
        SELECT
            courses.id,
            courses.course_name,
            courses.description,
            courses.subject_id,
            course_enrollments.status,
            (
                SELECT COUNT(*)
                FROM course_enrollments AS all_enrollments
                WHERE all_enrollments.course_id = courses.id
            ) AS enrolled_count
        FROM courses
        LEFT JOIN course_enrollments
            ON courses.id = course_enrollments.course_id
            AND course_enrollments.user_id = ?
        ORDER BY courses.course_name
        """,
        (session["user_id"],)
    ).fetchall()

    connection.close()

    return render_template(
        "courses.html",
        courses=course_list
    )


# ==========================================
# 19. STUDENT COURSE REGISTRATION
# ==========================================

@app.route("/enroll/<int:course_id>", methods=["POST"])
def enroll_course(course_id):

    if "user_id" not in session:

        flash("Please log in to register for a course.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    course = connection.execute(
        "SELECT id FROM courses WHERE id = ?",
        (course_id,)
    ).fetchone()

    if not course:

        connection.close()
        flash("Course not found.")

        return redirect(url_for("courses"))

    existing_enrollment = connection.execute(
        """
        SELECT id FROM course_enrollments
        WHERE user_id = ? AND course_id = ?
        """,
        (session["user_id"], course_id)
    ).fetchone()

    if existing_enrollment:

        flash("You are already registered for this course.")

    else:

        connection.execute(
            """
            INSERT INTO course_enrollments
            (user_id, course_id, status)
            VALUES (?, ?, 'Enrolled')
            """,
            (session["user_id"], course_id)
        )

        connection.commit()

        flash("Successfully registered for the course!")

    connection.close()

    return redirect(url_for("courses"))


# ==========================================
# 20. ADMIN DASHBOARD
# ==========================================

@app.route("/admin-dashboard")
def admin_dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":

        flash("Access denied. Admin login required.")
        return redirect(url_for("dashboard"))

    connection = get_db_connection()

    # TOTAL STUDENTS
    total_students = connection.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'student'"
    ).fetchone()[0]

    # TOTAL SUBJECTS
    total_subjects = connection.execute(
        "SELECT COUNT(*) FROM subjects"
    ).fetchone()[0]

    # TOTAL QUIZ ATTEMPTS
    total_quiz_attempts = connection.execute(
        "SELECT COUNT(*) FROM quiz_attempts"
    ).fetchone()[0]

    # AVERAGE QUIZ SCORE
    average_result = connection.execute(
        """
        SELECT AVG(
            CASE
                WHEN total_questions > 0
                THEN (score * 100.0 / total_questions)
            END
        )
        FROM quiz_attempts
        """
    ).fetchone()[0]

    average_score = round(average_result or 0, 1)

    # SUBJECT-WISE PARTICIPATION
    subject_stats = connection.execute(
        """
        SELECT
            s.name AS subject_name,
            COUNT(DISTINCT CASE
                WHEN u.role = 'student' THEN qa.user_id
            END) AS student_count,
            COUNT(CASE
                WHEN u.role = 'student' THEN qa.id
            END) AS attempt_count
        FROM subjects s
        LEFT JOIN quiz_attempts qa
            ON s.id = qa.subject_id
        LEFT JOIN users u
            ON qa.user_id = u.id
        GROUP BY s.id, s.name
        ORDER BY s.name
        """
    ).fetchall()

    # STUDENT PERFORMANCE
    student_performance = connection.execute(
        """
        SELECT
            u.name,
            u.email,
            COUNT(qa.id) AS attempt_count,
            ROUND(
                AVG(
                    CASE
                        WHEN qa.total_questions > 0
                        THEN qa.score * 100.0 / qa.total_questions
                    END
                ), 1
            ) AS average_score
        FROM users u
        LEFT JOIN quiz_attempts qa
            ON u.id = qa.user_id
        WHERE u.role = 'student'
        GROUP BY u.id, u.name, u.email
        ORDER BY attempt_count DESC
        """
    ).fetchall()

    # COURSE-WISE ENROLMENT STATISTICS
    course_stats = connection.execute(
        """
        SELECT
            c.course_name,
            COUNT(DISTINCT ce.user_id) AS enrolled_students,
            COUNT(DISTINCT CASE
                WHEN ce.status = 'Completed' THEN ce.user_id
            END) AS completed_students
        FROM courses c
        LEFT JOIN course_enrollments ce
            ON c.id = ce.course_id
        GROUP BY c.id, c.course_name
        ORDER BY c.course_name
        """
    ).fetchall()

    connection.close()

    return render_template(
        "admin_dashboard.html",
        total_students=total_students,
        total_subjects=total_subjects,
        total_quiz_attempts=total_quiz_attempts,
        average_score=average_score,
        subject_stats=subject_stats,
        student_performance=student_performance,
        course_stats=course_stats
    )


# ==========================================
# 21. ADMIN MARKS COURSE AS COMPLETED
# ==========================================

@app.route("/admin/complete/<int:enrollment_id>", methods=["POST"])
def complete_course(enrollment_id):

    if "user_id" not in session:

        flash("Please log in first.")
        return redirect(url_for("login"))

    if session.get("role") != "admin":

        flash("Access denied.")
        return redirect(url_for("dashboard"))

    connection = get_db_connection()

    connection.execute(
        """
        UPDATE course_enrollments
        SET status = 'Completed',
            completed_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (enrollment_id,)
    )

    connection.commit()
    connection.close()

    flash("Course marked as completed successfully!")

    return redirect(url_for("admin_dashboard"))


# ==========================================
# 22. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    init_db()

    app.run(debug=True)