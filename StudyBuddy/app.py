import os
import sqlite3
import secrets
import hashlib
import time
import requests
import markdown
import random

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
        # QUIZ ATTEMPT QUESTIONS TABLE
    connection.execute("""
        CREATE TABLE IF NOT EXISTS quiz_attempt_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            UNIQUE(attempt_id, question_id),
            FOREIGN KEY (attempt_id) REFERENCES quiz_attempts(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    """)

    # SAVE QUESTIONS FROM PREVIOUS QUIZ ATTEMPTS
    connection.execute("""
        INSERT OR IGNORE INTO quiz_attempt_questions
        (attempt_id, question_id)
        SELECT attempt_id, question_id
        FROM quiz_answers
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

    # DATA STRUCTURES FOR PLACEMENTS COURSE

    connection.execute(
        """
        INSERT OR IGNORE INTO courses
        (course_name, description)
        VALUES (?, ?)
        """,
        (
            "Data Structures for Placements",
            "Practise 20 placement and GATE-level questions on Data Structures and Algorithms."
        )
    )

    connection.execute(
        """
        INSERT OR IGNORE INTO subjects
        (name, description)
        VALUES (?, ?)
        """,
        (
            "Data Structures for Placements",
            "Test your knowledge of Data Structures and Algorithms for placement drives and GATE."
        )
    )

    placement_subject = connection.execute(
        """
        SELECT id FROM subjects
        WHERE name = ?
        """,
        ("Data Structures for Placements",)
    ).fetchone()

    placement_subject_id = placement_subject["id"]

    placement_question_count = connection.execute(
        """
        SELECT COUNT(*) FROM questions
        WHERE subject_id = ?
        """,
        (placement_subject_id,)
    ).fetchone()[0]

    if placement_question_count == 0:

        placement_questions = [

            (
                "Time Complexity",
                "What is the time complexity of binary search on a sorted array?",
                "O(n)", "O(log n)", "O(n log n)", "O(1)",
                "B", "Binary search divides the search space into half at each step."
            ),

            (
                "Arrays",
                "What is the time complexity of accessing an element using its index in an array?",
                "O(1)", "O(n)", "O(log n)", "O(n²)",
                "A", "Array elements can be accessed directly using their index."
            ),

            (
                "Linked Lists",
                "What is the time complexity of searching for an element in a singly linked list?",
                "O(1)", "O(log n)", "O(n)", "O(n log n)",
                "C", "Searching may require visiting every node in the linked list."
            ),

            (
                "Stacks",
                "Which data structure is used to implement function calls and recursion?",
                "Queue", "Stack", "Graph", "Heap",
                "B", "Function calls and recursion use the call stack."
            ),

            (
                "Queues",
                "Which principle is followed by a standard queue?",
                "LIFO", "FILO", "FIFO", "LILO",
                "C", "A queue follows First In First Out."
            ),

            (
                "Stacks",
                "Which operation removes the top element from a stack?",
                "Push", "Pop", "Peek", "Insert",
                "B", "The pop operation removes the top element."
            ),

            (
                "Sorting",
                "What is the worst-case time complexity of Quick Sort?",
                "O(n)", "O(log n)", "O(n log n)", "O(n²)",
                "D", "Quick Sort has O(n²) worst-case time complexity when partitions are highly unbalanced."
            ),

            (
                "Sorting",
                "Which sorting algorithm has O(n log n) time complexity in its worst case?",
                "Bubble Sort", "Selection Sort", "Merge Sort", "Insertion Sort",
                "C", "Merge Sort divides the array and merges sorted halves in O(n log n) time."
            ),

            (
                "Searching",
                "Which condition is necessary to apply binary search on a conventional array?",
                "The array must be sorted",
                "The array must contain only positive numbers",
                "The array must have unique elements",
                "The array must have even length",
                "A", "Binary search requires the elements to be sorted."
            ),

            (
                "Hashing",
                "What is the average-case search time complexity in a well-designed hash table?",
                "O(n)", "O(log n)", "O(1)", "O(n log n)",
                "C", "A hash table provides average-case constant-time lookup under suitable hashing and load conditions."
            ),

            (
                "Binary Trees",
                "What is the maximum number of nodes at level L of a binary tree when the root is at level 0?",
                "L", "2L", "2^L", "L²",
                "C", "A binary tree can have at most 2^L nodes at level L."
            ),

            (
                "Binary Search Trees",
                "Which traversal of a binary search tree produces keys in sorted order?",
                "Preorder", "Inorder", "Postorder", "Level order",
                "B", "Inorder traversal visits the left subtree, root and right subtree."
            ),

            (
                "Heaps",
                "Which data structure is commonly used to implement a priority queue?",
                "Stack", "Linked List", "Binary Heap", "Graph",
                "C", "A binary heap supports efficient insertion and priority-based removal."
            ),

            (
                "Graphs",
                "Which algorithm uses a queue to perform graph traversal?",
                "DFS", "BFS", "Binary Search", "Merge Sort",
                "B", "Breadth First Search uses a queue to explore vertices level by level."
            ),

            (
                "Graphs",
                "Which data structure is commonly used to implement iterative Depth First Search?",
                "Queue", "Stack", "Heap", "Hash Table",
                "B", "A stack stores vertices whose neighbours are yet to be explored."
            ),

            (
                "Recursion",
                "What happens if a recursive function has no valid base case?",
                "It always returns zero",
                "It executes only once",
                "It may continue until a stack overflow occurs",
                "It automatically becomes iterative",
                "C", "Without a terminating base case, recursive calls may continue until the call stack is exhausted."
            ),

            (
                "Algorithms",
                "Which algorithmic technique solves a problem by dividing it into smaller subproblems?",
                "Greedy Method", "Divide and Conquer", "Backtracking only", "Linear Search",
                "B", "Divide and Conquer breaks a problem into smaller subproblems and combines their results."
            ),

            (
                "Dynamic Programming",
                "What is the main idea behind dynamic programming?",
                "Repeating every calculation",
                "Using random choices",
                "Storing results of overlapping subproblems",
                "Sorting all input values",
                "C", "Dynamic programming stores previously computed results to avoid repeated calculations."
            ),

            (
                "Trees",
                "How many edges does a tree with n vertices contain?",
                "n", "n - 1", "n + 1", "2n",
                "B", "Every connected acyclic tree with n vertices has exactly n - 1 edges."
            ),

            (
                "Graphs",
                "In an undirected graph, the sum of the degrees of all vertices is equal to:",
                "E", "V", "2E", "V + E",
                "C", "Each undirected edge contributes two to the total degree."
            )
        ]

        connection.executemany(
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
            [
                (placement_subject_id, *question)
                for question in placement_questions
            ]
        )

    # CONNECT PLACEMENT COURSE TO ITS SUBJECT

    connection.execute(
        """
        UPDATE courses
        SET subject_id = ?
        WHERE course_name = ?
        """,
        (
            placement_subject_id,
            "Data Structures for Placements"
        )
    )
    additional_questions = {
        "Python Basics": [
            ("Python", "Which keyword is used to define a function?", "func", "def", "function", "define", "B", "The def keyword defines a function."),
            ("Python", "Which data type is immutable?", "List", "Dictionary", "Tuple", "Set", "C", "A tuple cannot be changed after creation."),
            ("Python", "What is the output of len('GATE')?", "3", "4", "5", "Error", "B", "The string contains four characters."),
            ("Python", "Which operator is used for floor division?", "/", "//", "%", "**", "B", "The // operator performs floor division."),
            ("Python", "Which keyword handles exceptions?", "catch", "error", "except", "final", "C", "The except block handles exceptions.")
        ],

        "Data Structures": [
            ("Arrays", "Which data structure follows LIFO?", "Queue", "Stack", "Tree", "Graph", "B", "Stack follows Last In First Out."),
            ("Arrays", "Which data structure follows FIFO?", "Stack", "Tree", "Queue", "Graph", "C", "Queue follows First In First Out."),
            ("Linked List", "What is the time complexity of accessing an element by index in a linked list?", "O(1)", "O(log n)", "O(n)", "O(n²)", "C", "Elements must be traversed sequentially."),
            ("Trees", "Which traversal visits the root first?", "Inorder", "Preorder", "Postorder", "Level order", "B", "Preorder visits root, left and right."),
            ("Searching", "What is the time complexity of binary search?", "O(n)", "O(log n)", "O(n²)", "O(1)", "B", "Binary search repeatedly divides the search space.")
        ],

        "DBMS": [
            ("SQL", "Which SQL command retrieves data?", "INSERT", "UPDATE", "SELECT", "DELETE", "C", "SELECT retrieves records from a table."),
            ("Keys", "Which key uniquely identifies each row?", "Foreign key", "Primary key", "Candidate key", "Composite key", "B", "A primary key uniquely identifies each row."),
            ("Normalization", "Which normal form removes partial dependency?", "1NF", "2NF", "3NF", "BCNF", "B", "Second Normal Form removes partial dependencies."),
            ("SQL", "Which clause is used to filter grouped records?", "WHERE", "ORDER BY", "HAVING", "GROUP BY", "C", "HAVING filters grouped records."),
            ("Transactions", "What does ACID stand for in DBMS?", "Atomicity, Consistency, Isolation, Durability", "Accuracy, Consistency, Integrity, Data", "Atomicity, Control, Isolation, Data", "Access, Consistency, Isolation, Durability", "A", "ACID represents four important transaction properties.")
        ],

        "Web Development": [
            ("HTML", "Which HTML tag creates a hyperlink?", "<link>", "<a>", "<href>", "<url>", "B", "The anchor tag creates hyperlinks."),
            ("CSS", "Which property changes text colour?", "font-style", "background", "color", "text-size", "C", "The color property changes text colour."),
            ("JavaScript", "Which keyword declares a block-scoped variable?", "var", "let", "define", "int", "B", "The let keyword declares a block-scoped variable."),
            ("HTML", "Which attribute provides alternative text for an image?", "src", "href", "alt", "title", "C", "The alt attribute provides alternative text."),
            ("JavaScript", "Which method selects an element by its ID?", "getElementById()", "getElementsByClass()", "queryAll()", "selectId()", "A", "getElementById selects an element using its ID.")
        ],

        "Data Structures for Placements": [
            ("Arrays", "What is the worst-case time complexity of linear search?", "O(1)", "O(log n)", "O(n)", "O(n²)", "C", "Linear search may examine every element."),
            ("Sorting", "Which sorting algorithm has average O(n log n) complexity?", "Bubble Sort", "Merge Sort", "Selection Sort", "Insertion Sort", "B", "Merge Sort has O(n log n) time complexity."),
            ("Stacks", "Which operation removes the top element from a stack?", "Push", "Pop", "Peek", "Insert", "B", "Pop removes the top element."),
            ("Queues", "Which data structure is commonly used in BFS?", "Stack", "Queue", "Heap", "Array only", "B", "BFS uses a queue."),
            ("Trees", "How many children can a binary tree node have at most?", "1", "2", "3", "4", "B", "A binary tree node can have at most two children."),
            ("Graphs", "Which algorithm finds the shortest path in an unweighted graph?", "DFS", "BFS", "Prim's", "Kruskal's", "B", "BFS finds shortest paths in unweighted graphs."),
            ("Searching", "What condition is required for binary search?", "Unsorted data", "Sorted data", "Duplicate data", "No condition", "B", "Binary search requires sorted data."),
            ("Hashing", "Which data structure is commonly used to implement a hash table?", "Array", "Stack", "Queue", "Tree only", "A", "Hash tables commonly use arrays internally."),
            ("Complexity", "What is the time complexity of accessing an array element by index?", "O(1)", "O(n)", "O(log n)", "O(n²)", "A", "Array indexing takes constant time."),
            ("Linked List", "Which pointer in a singly linked list marks the end?", "Head", "Tail next pointer", "Previous pointer", "Root", "B", "The last node points to NULL.")
        ]
    }

    for subject_name, questions in additional_questions.items():
        subject_result = connection.execute(
            "SELECT id FROM subjects WHERE name = ?",
            (subject_name,)
        ).fetchone()

        if subject_result:
            subject_id = subject_result["id"]

            for question in questions:
                existing = connection.execute(
                    """
                    SELECT id FROM questions
                    WHERE subject_id = ? AND question_text = ?
                    """,
                    (subject_id, question[1])
                ).fetchone()

                if not existing:
                    connection.execute(
                        """
                        INSERT INTO questions
                        (subject_id, topic, question_text, option_a,
                         option_b, option_c, option_d, correct_option, explanation)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (subject_id, *question)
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

        if not user or not check_password_hash(
            user["password_hash"], password
        ):
            connection.close()
            flash("Invalid email or password.")
            return redirect(url_for("login"))

        # Assign admin role to the specified admin account
        if email == "1sj24cs039@gmail.com":
            connection.execute(
                "UPDATE users SET role = 'admin' WHERE email = ?",
                (email,)
            )
            connection.commit()

            user = connection.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

        connection.close()

        if user["role"] != selected_role:
            flash("You are not authorized to use this login type.")
            return redirect(url_for("login"))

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
            CASE
                WHEN subjects.name = 'Data Structures for Placements'
                THEN 20
                ELSE COUNT(questions.id)
            END AS question_count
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
# 11. TAKE A QUIZ - RANDOM QUESTIONS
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

    user_id = session["user_id"]

    is_placement_quiz = (
        subject["name"] == "Data Structures for Placements"
    )

    question_limit = 20
    time_limit = 20 * 60 if is_placement_quiz else None

    quiz_key = f"quiz_questions_{subject_id}_{user_id}"
    timer_key = f"quiz_start_{subject_id}_{user_id}"

    # --------------------------------------
    # GET: SELECT RANDOM QUESTIONS
    # --------------------------------------

    if request.method == "GET":

        saved_question_ids = session.get(quiz_key)

        if not saved_question_ids:

            # Get previously attempted questions.
            attempted_rows = connection.execute(
                """
                SELECT DISTINCT qaq.question_id
                FROM quiz_attempt_questions qaq
                JOIN quiz_attempts a
                    ON qaq.attempt_id = a.id
                WHERE a.user_id = ?
                AND a.subject_id = ?
                """,
                (user_id, subject_id)
            ).fetchall()

            attempted_ids = {
                row["question_id"] for row in attempted_rows
            }

            # Get all questions for this subject.
            all_questions = connection.execute(
                """
                SELECT *
                FROM questions
                WHERE subject_id = ?
                """,
                (subject_id,)
            ).fetchall()

            all_questions = list(all_questions)

            if not all_questions:
                connection.close()
                flash("No questions are available for this subject.")
                return redirect(url_for("subjects"))

            # Prefer questions not attempted before.
            unseen_questions = [
                q for q in all_questions
                if q["id"] not in attempted_ids
            ]

            random.shuffle(unseen_questions)

            selected_questions = unseen_questions[:question_limit]

            # Fill remaining slots if fewer unseen questions exist.
            if len(selected_questions) < question_limit:

                selected_ids = {
                    q["id"] for q in selected_questions
                }

                remaining_questions = [
                    q for q in all_questions
                    if q["id"] not in selected_ids
                ]

                random.shuffle(remaining_questions)

                needed = question_limit - len(selected_questions)

                selected_questions.extend(
                    remaining_questions[:needed]
                )

            # Save question IDs in the session.
            saved_question_ids = [
                q["id"] for q in selected_questions
            ]

            session[quiz_key] = saved_question_ids

            # Start timer for placement quizzes.
            if is_placement_quiz:
                session[timer_key] = int(time.time())

        else:

            # Restore the same questions after refreshing.
            placeholders = ",".join(
                "?" for _ in saved_question_ids
            )

            selected_questions = connection.execute(
                f"""
                SELECT *
                FROM questions
                WHERE subject_id = ?
                AND id IN ({placeholders})
                """,
                (subject_id, *saved_question_ids)
            ).fetchall()

            question_map = {
                q["id"]: q for q in selected_questions
            }

            selected_questions = [
                question_map[qid]
                for qid in saved_question_ids
                if qid in question_map
            ]

        questions = selected_questions

        if is_placement_quiz:

            start_time = session.get(timer_key, int(time.time()))

            remaining_time = max(
                0,
                time_limit - (int(time.time()) - start_time)
            )

        else:
            remaining_time = None

        connection.close()

        return render_template(
            "quiz.html",
            subject=subject,
            questions=questions,
            time_limit=time_limit,
            remaining_time=remaining_time
        )

    # --------------------------------------
    # POST: SUBMIT QUIZ
    # --------------------------------------

    saved_question_ids = session.get(quiz_key)

    if not saved_question_ids:
        connection.close()
        flash("Your quiz session expired. Please start again.")
        return redirect(url_for("take_quiz", subject_id=subject_id))

    placeholders = ",".join(
        "?" for _ in saved_question_ids
    )

    questions = connection.execute(
        f"""
        SELECT *
        FROM questions
        WHERE subject_id = ?
        AND id IN ({placeholders})
        """,
        (subject_id, *saved_question_ids)
    ).fetchall()

    question_map = {
        q["id"]: q for q in questions
    }

    questions = [
        question_map[qid]
        for qid in saved_question_ids
        if qid in question_map
    ]

    time_expired = False

    if is_placement_quiz:

        start_time = session.get(timer_key)

        if start_time is None:
            connection.close()
            flash("Quiz session expired. Please start again.")
            return redirect(url_for("take_quiz", subject_id=subject_id))

        time_expired = (
            time.time() - start_time >= time_limit
        )

    score = 0
    answers = []

    for question in questions:

        selected = request.form.get(
            f"question_{question['id']}", ""
        )

        if time_expired or selected not in {"A", "B", "C", "D"}:
            selected = ""

        correct = int(
            selected == question["correct_option"]
        )

        score += correct

        answers.append(
            (question["id"], selected, correct)
        )

    # Save quiz attempt.
    cursor = connection.execute(
        """
        INSERT INTO quiz_attempts
        (user_id, subject_id, score, total_questions)
        VALUES (?, ?, ?, ?)
        """,
        (
            user_id,
            subject_id,
            score,
            len(questions)
        )
    )

    attempt_id = cursor.lastrowid

    # Save every question shown in this quiz.
    connection.executemany(
        """
        INSERT OR IGNORE INTO quiz_attempt_questions
        (attempt_id, question_id)
        VALUES (?, ?)
        """,
        [
            (attempt_id, question_id)
            for question_id in saved_question_ids
        ]
    )

    # Save student answers.
    connection.executemany(
        """
        INSERT INTO quiz_answers
        (attempt_id, question_id, selected_option, is_correct)
        VALUES (?, ?, ?, ?)
        """,
        [
            (attempt_id, question_id, selected, correct)
            for question_id, selected, correct in answers
        ]
    )

    connection.commit()
    connection.close()

    # Clear active quiz session.
    session.pop(quiz_key, None)
    session.pop(timer_key, None)

    if time_expired:
        flash("Time is over. Your quiz has been submitted.")

    return redirect(
        url_for("quiz_result", attempt_id=attempt_id)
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

    # SUBJECT-WISE PARTICIPATION AND AVERAGE SCORE
    subject_stats = connection.execute(
        """
        SELECT
            s.name AS subject_name,
            COUNT(DISTINCT CASE
                WHEN u.role = 'student' THEN qa.user_id
            END) AS student_count,
            COUNT(CASE
                WHEN u.role = 'student' THEN qa.id
            END) AS attempt_count,
            ROUND(AVG(
                CASE
                    WHEN u.role = 'student' AND qa.total_questions > 0
                    THEN qa.score * 100.0 / qa.total_questions
                END
            ), 1) AS average_score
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

    # INDIVIDUAL STUDENT SUBJECT-WISE PERFORMANCE
    student_subject_performance = connection.execute(
    """
    SELECT
        u.id AS user_id,
        u.name,
        u.email,
        COUNT(qa.id) AS attempts,
        ROUND(
            AVG(
                CASE
                    WHEN qa.total_questions > 0
                    THEN qa.score * 100.0 / qa.total_questions
                END
            ), 1
        ) AS average_score,
        MAX(
            CASE
                WHEN qa.total_questions > 0
                THEN ROUND(
                    qa.score * 100.0 / qa.total_questions, 1
                )
            END
        ) AS best_score
    FROM users u
    LEFT JOIN quiz_attempts qa
        ON qa.user_id = u.id
    WHERE u.role = 'student'
    GROUP BY u.id, u.name, u.email
    ORDER BY u.name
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
        course_stats=course_stats,
        student_subject_performance=student_subject_performance
    )
# ==========================================
# 21. ADMIN VIEW INDIVIDUAL STUDENT PROFILE
# ==========================================

@app.route("/admin/student/<int:user_id>")
def admin_student_detail(user_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        flash("Access denied. Admin login required.")
        return redirect(url_for("dashboard"))

    connection = get_db_connection()

    # STUDENT DETAILS
    student = connection.execute(
        """
        SELECT id, name, email, created_at
        FROM users
        WHERE id = ? AND role = 'student'
        """,
        (user_id,)
    ).fetchone()

    if not student:
        connection.close()
        flash("Student not found.")
        return redirect(url_for("admin_dashboard"))

    # OVERALL STUDENT STATISTICS
    stats = connection.execute(
        """
        SELECT
            COUNT(*) AS total_attempts,
            COALESCE(SUM(score), 0) AS total_score,
            COALESCE(SUM(total_questions), 0) AS total_questions
        FROM quiz_attempts
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    if stats["total_questions"] > 0:
        average_score = round(
            stats["total_score"] * 100.0 /
            stats["total_questions"], 1
        )
    else:
        average_score = 0

    # SUBJECT-WISE PERFORMANCE
    subject_performance = connection.execute(
        """
        SELECT
            s.name AS subject_name,
            COUNT(qa.id) AS attempts,
            ROUND(
                AVG(
                    CASE
                        WHEN qa.total_questions > 0
                        THEN qa.score * 100.0 / qa.total_questions
                    END
                ), 1
            ) AS average_score,
            MAX(
                CASE
                    WHEN qa.total_questions > 0
                    THEN ROUND(
                        qa.score * 100.0 / qa.total_questions, 1
                    )
                END
            ) AS best_score
        FROM subjects s
        LEFT JOIN quiz_attempts qa
            ON s.id = qa.subject_id
            AND qa.user_id = ?
        GROUP BY s.id, s.name
        ORDER BY s.name
        """,
        (user_id,)
    ).fetchall()

    # COMPLETE QUIZ HISTORY
    quiz_history = connection.execute(
        """
        SELECT
            qa.id AS attempt_id,
            s.name AS subject_name,
            qa.score,
            qa.total_questions,
            ROUND(
                CASE
                    WHEN qa.total_questions > 0
                    THEN qa.score * 100.0 / qa.total_questions
                    ELSE 0
                END, 1
            ) AS percentage,
            qa.created_at
        FROM quiz_attempts qa
        JOIN subjects s
            ON qa.subject_id = s.id
        WHERE qa.user_id = ?
        ORDER BY qa.created_at DESC, qa.id DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "admin_student_detail.html",
        student=student,
        stats=stats,
        average_score=average_score,
        subject_performance=subject_performance,
        quiz_history=quiz_history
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

init_db()

if __name__ == "__main__":
    app.run(debug=True)