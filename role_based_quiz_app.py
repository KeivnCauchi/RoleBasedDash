import os
import tkinter as tk
from tkinter import ttk, messagebox

import mysql.connector
from mysql.connector import Error, IntegrityError


DB_CONFIG = {
    "host": os.getenv("QUIZ_DB_HOST", "localhost"),
    "user": os.getenv("QUIZ_DB_USER", "root"),
    "password": os.getenv("QUIZ_DB_PASSWORD", ""),
    "database": os.getenv("QUIZ_DB_NAME", "quiz_app"),
}


COLORS = {
    "bg": "#f4f7fb",
    "panel": "#ffffff",
    "ink": "#182230",
    "muted": "#667085",
    "line": "#d0d5dd",
    "primary": "#2563eb",
    "primary_dark": "#1d4ed8",
    "success": "#0f766e",
    "warning": "#b45309",
    "danger": "#dc2626",
    "teacher": "#7c3aed",
    "student": "#0f766e",
    "admin": "#2563eb",
}


class DatabaseManager:
    def __init__(self):
        try:
            self.conn = mysql.connector.connect(
                host=DB_CONFIG["host"],
                user=DB_CONFIG["user"],
                password=DB_CONFIG["password"],
            )
            self.cursor = self.conn.cursor()
            self.create_database()
            self.conn.database = DB_CONFIG["database"]
            self.create_tables()
            self.seed_default_data()
        except Error as e:
            messagebox.showerror("Database Error", f"Could not connect to MySQL:\n{e}")
            raise

    def create_database(self):
        self.cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        self.conn.commit()

    def create_tables(self):
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) NOT NULL UNIQUE,
                password VARCHAR(100) NOT NULL,
                email VARCHAR(255) NOT NULL,
                role ENUM('admin', 'teacher', 'student') NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS courses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                course_name VARCHAR(150) NOT NULL,
                course_code VARCHAR(30) NOT NULL UNIQUE,
                teacher_id INT NOT NULL,
                room VARCHAR(50) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (teacher_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS enrollments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                course_id INT NOT NULL,
                student_id INT NOT NULL,
                enrollment_status ENUM('active', 'completed', 'dropped') NOT NULL DEFAULT 'active',
                enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_course_student (course_id, student_id),
                FOREIGN KEY (course_id) REFERENCES courses(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (student_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS quizzes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(150) NOT NULL,
                subject VARCHAR(100) NOT NULL,
                teacher_id INT NOT NULL,
                due_date DATE NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (teacher_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS questions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                quiz_id INT NOT NULL,
                question_text TEXT NOT NULL,
                option_a VARCHAR(255) NOT NULL,
                option_b VARCHAR(255) NOT NULL,
                option_c VARCHAR(255) NOT NULL,
                option_d VARCHAR(255) NOT NULL,
                correct_option CHAR(1) NOT NULL,
                points INT NOT NULL DEFAULT 1,
                FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
                    ON DELETE CASCADE
            )
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INT AUTO_INCREMENT PRIMARY KEY,
                quiz_id INT NOT NULL,
                student_id INT NOT NULL,
                score INT NOT NULL,
                max_score INT NOT NULL DEFAULT 100,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY unique_quiz_student (quiz_id, student_id),
                FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (student_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS announcements (
                id INT AUTO_INCREMENT PRIMARY KEY,
                course_id INT NOT NULL,
                teacher_id INT NOT NULL,
                title VARCHAR(150) NOT NULL,
                message TEXT NOT NULL,
                posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (course_id) REFERENCES courses(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (teacher_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """
        )
        self.conn.commit()

    def seed_default_data(self):
        default_users = [
            ("admin1", "pass123", "admin@test.com", "admin"),
            ("teacher1", "pass123", "teacher@test.com", "teacher"),
            ("student1", "pass123", "student@test.com", "student"),
            ("student2", "pass123", "student2@test.com", "student"),
        ]

        for username, password, email, role in default_users:
            self.cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            if not self.cursor.fetchone():
                self.cursor.execute(
                    "INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)",
                    (username, password, email, role),
                )

        self.cursor.execute("SELECT id FROM users WHERE username = %s", ("teacher1",))
        teacher_id = self.cursor.fetchone()[0]
        self.cursor.execute("SELECT id FROM users WHERE username = %s", ("student1",))
        student_id = self.cursor.fetchone()[0]
        self.cursor.execute("SELECT id FROM users WHERE username = %s", ("student2",))
        student2_id = self.cursor.fetchone()[0]

        default_courses = [
            ("Intro to Programming", "CS101", "Lab 204"),
            ("Database Fundamentals", "DB110", "Room 118"),
            ("College Algebra Review", "MATH090", "Room 212"),
        ]
        course_ids = {}
        for course_name, course_code, room in default_courses:
            self.cursor.execute("SELECT id FROM courses WHERE course_code = %s", (course_code,))
            row = self.cursor.fetchone()
            if row:
                course_ids[course_code] = row[0]
            else:
                self.cursor.execute(
                    """
                    INSERT INTO courses (course_name, course_code, teacher_id, room)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (course_name, course_code, teacher_id, room),
                )
                course_ids[course_code] = self.cursor.lastrowid

        for course_id in course_ids.values():
            for enrolled_student_id in (student_id, student2_id):
                self.cursor.execute(
                    """
                    INSERT IGNORE INTO enrollments (course_id, student_id, enrollment_status)
                    VALUES (%s, %s, 'active')
                    """,
                    (course_id, enrolled_student_id),
                )

        default_quizzes = [
            ("Python Basics", "Programming", "2026-05-15"),
            ("Database Design", "Computer Science", "2026-05-22"),
            ("Calc 1", "Math", "2026-05-29"),
        ]
        quiz_ids = []
        for title, subject, due_date in default_quizzes:
            self.cursor.execute("SELECT id FROM quizzes WHERE title = %s", (title,))
            row = self.cursor.fetchone()
            if row:
                quiz_ids.append(row[0])
            else:
                self.cursor.execute(
                    "INSERT INTO quizzes (title, subject, teacher_id, due_date) VALUES (%s, %s, %s, %s)",
                    (title, subject, teacher_id, due_date),
                )
                quiz_ids.append(self.cursor.lastrowid)

        default_questions = {
            "Python Basics": [
                (
                    "Which keyword creates a function in Python?",
                    "def",
                    "function",
                    "method",
                    "create",
                    "A",
                ),
                (
                    "Which data type stores True or False?",
                    "string",
                    "integer",
                    "boolean",
                    "list",
                    "C",
                ),
            ],
            "Database Design": [
                (
                    "What does a primary key identify?",
                    "A table color",
                    "A unique row",
                    "A backup file",
                    "A column width",
                    "B",
                ),
                (
                    "Which SQL command adds rows?",
                    "INSERT",
                    "SELECT",
                    "DROP",
                    "SHOW",
                    "A",
                ),
            ],
            "Calc 1": [
                (
                    "What is the derivative of x^2?",
                    "x",
                    "2x",
                    "x^3",
                    "2",
                    "B",
                )
            ],
        }
        for quiz_id, title in zip(quiz_ids, [quiz[0] for quiz in default_quizzes]):
            self.cursor.execute("SELECT COUNT(*) FROM questions WHERE quiz_id = %s", (quiz_id,))
            if self.cursor.fetchone()[0] == 0:
                for question in default_questions[title]:
                    self.cursor.execute(
                        """
                        INSERT INTO questions (
                            quiz_id, question_text, option_a, option_b,
                            option_c, option_d, correct_option
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (quiz_id, *question),
                    )

        for quiz_id, score in zip(quiz_ids, [92, 86, 97]):
            self.cursor.execute(
                """
                INSERT IGNORE INTO quiz_results (quiz_id, student_id, score, max_score)
                VALUES (%s, %s, %s, 100)
                """,
                (quiz_id, student_id, score),
            )

        default_announcements = [
            (
                course_ids["CS101"],
                "Welcome to Intro to Programming",
                "Please log in this week and complete the Python Basics quiz.",
            ),
            (
                course_ids["DB110"],
                "Database quiz reminder",
                "Review primary keys, foreign keys, and INSERT statements before Friday.",
            ),
            (
                course_ids["MATH090"],
                "Practice set posted",
                "A short algebra review is available before the Calc 1 checkpoint.",
            ),
        ]
        for course_id, title, message in default_announcements:
            self.cursor.execute(
                "SELECT id FROM announcements WHERE course_id = %s AND title = %s",
                (course_id, title),
            )
            if not self.cursor.fetchone():
                self.cursor.execute(
                    """
                    INSERT INTO announcements (course_id, teacher_id, title, message)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (course_id, teacher_id, title, message),
                )

        self.conn.commit()

    def login_user(self, username, password):
        self.cursor.execute(
            "SELECT id, username, email, role FROM users WHERE username = %s AND password = %s",
            (username, password),
        )
        return self.cursor.fetchone()

    def get_all_users(self):
        self.cursor.execute("SELECT id, username, password, email, role FROM users ORDER BY id")
        return self.cursor.fetchall()

    def get_users_by_role(self, role):
        if role == "all":
            return self.get_all_users()
        self.cursor.execute(
            "SELECT id, username, password, email, role FROM users WHERE role = %s ORDER BY id",
            (role,),
        )
        return self.cursor.fetchall()

    def add_user(self, username, password, email, role):
        self.cursor.execute(
            "INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)",
            (username, password, email, role),
        )
        self.conn.commit()

    def update_user(self, user_id, username, password, email, role):
        self.cursor.execute(
            """
            UPDATE users
            SET username = %s, password = %s, email = %s, role = %s
            WHERE id = %s
            """,
            (username, password, email, role, user_id),
        )
        self.conn.commit()

    def delete_user(self, user_id):
        self.cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
        self.conn.commit()

    def get_students(self):
        self.cursor.execute(
            "SELECT id, username, email FROM users WHERE role = 'student' ORDER BY username"
        )
        return self.cursor.fetchall()

    def get_quizzes_for_teacher(self, teacher_id):
        self.cursor.execute(
            """
            SELECT q.id, q.title, q.subject, q.due_date, COUNT(r.id) AS submissions
            FROM quizzes q
            LEFT JOIN quiz_results r ON r.quiz_id = q.id
            WHERE q.teacher_id = %s
            GROUP BY q.id, q.title, q.subject, q.due_date
            ORDER BY q.due_date, q.title
            """,
            (teacher_id,),
        )
        return self.cursor.fetchall()

    def get_student_results(self, student_id):
        self.cursor.execute(
            """
            SELECT q.title, q.subject, q.due_date, r.score, r.max_score, r.submitted_at
            FROM quiz_results r
            INNER JOIN quizzes q ON q.id = r.quiz_id
            WHERE r.student_id = %s
            ORDER BY q.due_date, q.title
            """,
            (student_id,),
        )
        return self.cursor.fetchall()

    def get_teacher_summary(self, teacher_id):
        self.cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'student'")
        student_count = self.cursor.fetchone()[0]
        self.cursor.execute("SELECT COUNT(*) FROM quizzes WHERE teacher_id = %s", (teacher_id,))
        quiz_count = self.cursor.fetchone()[0]
        self.cursor.execute(
            """
            SELECT ROUND(AVG(score / max_score * 100), 1)
            FROM quiz_results
            WHERE quiz_id IN (SELECT id FROM quizzes WHERE teacher_id = %s)
            """,
            (teacher_id,),
        )
        avg_score = self.cursor.fetchone()[0]
        return student_count, quiz_count, avg_score or 0

    def close(self):
        if self.conn and self.conn.is_connected():
            self.cursor.close()
            self.conn.close()


def setup_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    root.configure(bg=COLORS["bg"])

    style.configure("TFrame", background=COLORS["bg"])
    style.configure("Panel.TFrame", background=COLORS["panel"])
    style.configure(
        "TLabel",
        background=COLORS["bg"],
        foreground=COLORS["ink"],
        font=("Arial", 11),
    )
    style.configure(
        "Muted.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["muted"],
        font=("Arial", 10),
    )
    style.configure(
        "Title.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["ink"],
        font=("Arial", 24, "bold"),
    )
    style.configure(
        "PanelTitle.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["ink"],
        font=("Arial", 15, "bold"),
    )
    style.configure(
        "PanelText.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["muted"],
        font=("Arial", 10),
    )
    style.configure(
        "Primary.TButton",
        background=COLORS["primary"],
        foreground="#ffffff",
        borderwidth=0,
        focusthickness=0,
        font=("Arial", 11, "bold"),
        padding=(16, 9),
    )
    style.map("Primary.TButton", background=[("active", COLORS["primary_dark"])])
    style.configure("TButton", padding=(12, 8), font=("Arial", 10, "bold"))
    style.configure("TEntry", padding=(8, 8), fieldbackground="#ffffff")
    style.configure("TCombobox", padding=(8, 8), fieldbackground="#ffffff")
    style.configure(
        "Treeview",
        background="#ffffff",
        fieldbackground="#ffffff",
        foreground=COLORS["ink"],
        rowheight=30,
        font=("Arial", 10),
        bordercolor=COLORS["line"],
    )
    style.configure(
        "Treeview.Heading",
        background="#eef2f7",
        foreground=COLORS["ink"],
        font=("Arial", 10, "bold"),
        padding=(8, 8),
    )
    style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", COLORS["ink"])])


def clear_window(root):
    for widget in root.winfo_children():
        widget.destroy()
    setup_style(root)


def make_panel(parent, padding=18):
    panel = ttk.Frame(parent, style="Panel.TFrame", padding=padding)
    panel.configure(style="Panel.TFrame")
    return panel


def make_stat_card(parent, label, value, accent):
    frame = tk.Frame(parent, bg=COLORS["panel"], highlightbackground=COLORS["line"], highlightthickness=1)
    marker = tk.Frame(frame, bg=accent, width=5)
    marker.pack(side="left", fill="y")

    content = tk.Frame(frame, bg=COLORS["panel"], padx=16, pady=12)
    content.pack(side="left", fill="both", expand=True)
    tk.Label(content, text=value, bg=COLORS["panel"], fg=COLORS["ink"], font=("Arial", 20, "bold")).pack(anchor="w")
    tk.Label(content, text=label, bg=COLORS["panel"], fg=COLORS["muted"], font=("Arial", 10)).pack(anchor="w")
    return frame


class LoginWindow:
    def __init__(self, root, db):
        self.root = root
        self.db = db
        self.root.title("Quiz Portal Login")
        self.root.geometry("760x500")
        self.root.minsize(760, 500)
        setup_style(self.root)
        self.build_ui()

    def build_ui(self):
        clear_window(self.root)

        wrapper = ttk.Frame(self.root, padding=28)
        wrapper.pack(fill="both", expand=True)

        left = tk.Frame(wrapper, bg=COLORS["primary"], width=300)
        left.pack(side="left", fill="both")
        left.pack_propagate(False)

        tk.Label(left, text="Quiz Portal", bg=COLORS["primary"], fg="#ffffff", font=("Arial", 28, "bold")).pack(
            anchor="w", padx=28, pady=(42, 6)
        )
        tk.Label(
            left,
            text="Role-based access for admins,\nteachers, and students.",
            bg=COLORS["primary"],
            fg="#dbeafe",
            font=("Arial", 13),
            justify="left",
        ).pack(anchor="w", padx=30, pady=(0, 28))

        for role, color in [("Admin tools", "#bfdbfe"), ("Teacher classroom view", "#c4b5fd"), ("Student progress view", "#99f6e4")]:
            row = tk.Frame(left, bg=COLORS["primary"])
            row.pack(anchor="w", padx=30, pady=8)
            tk.Label(row, text="●", bg=COLORS["primary"], fg=color, font=("Arial", 13, "bold")).pack(side="left")
            tk.Label(row, text=role, bg=COLORS["primary"], fg="#ffffff", font=("Arial", 12)).pack(side="left", padx=8)

        card = make_panel(wrapper, padding=30)
        card.pack(side="left", fill="both", expand=True)

        ttk.Label(card, text="Welcome back", style="PanelTitle.TLabel").pack(anchor="w", pady=(12, 4))
        ttk.Label(card, text="Sign in with one of your local MySQL accounts.", style="PanelText.TLabel").pack(anchor="w")

        form = ttk.Frame(card, style="Panel.TFrame")
        form.pack(fill="x", pady=30)

        ttk.Label(form, text="Username", style="PanelText.TLabel").pack(anchor="w", pady=(0, 5))
        self.username_entry = ttk.Entry(form, font=("Arial", 12))
        self.username_entry.pack(fill="x", pady=(0, 16), ipady=3)

        ttk.Label(form, text="Password", style="PanelText.TLabel").pack(anchor="w", pady=(0, 5))
        self.password_entry = ttk.Entry(form, show="*", font=("Arial", 12))
        self.password_entry.pack(fill="x", pady=(0, 18), ipady=3)
        self.password_entry.bind("<Return>", lambda _event: self.login())

        ttk.Button(form, text="Login", style="Primary.TButton", command=self.login).pack(fill="x")

        hint = tk.Frame(card, bg="#f8fafc", highlightbackground=COLORS["line"], highlightthickness=1)
        hint.pack(fill="x", pady=(12, 0))
        tk.Label(
            hint,
            text="Try: admin1 / pass123, teacher1 / pass123, student1 / pass123",
            bg="#f8fafc",
            fg=COLORS["muted"],
            font=("Arial", 10),
            padx=12,
            pady=10,
        ).pack(anchor="w")

    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if not username or not password:
            messagebox.showwarning("Missing Data", "Please enter username and password.")
            return

        user = self.db.login_user(username, password)
        if not user:
            messagebox.showerror("Login Failed", "Invalid username or password.")
            return

        if user[3] == "admin":
            AdminDashboard(self.root, self.db, user)
        elif user[3] == "teacher":
            TeacherDashboard(self.root, self.db, user)
        elif user[3] == "student":
            StudentDashboard(self.root, self.db, user)


class BaseDashboard:
    def __init__(self, root, db, current_user):
        self.root = root
        self.db = db
        self.current_user = current_user

    def logout(self):
        LoginWindow(self.root, self.db)

    def header(self, parent, title, subtitle, accent):
        header = tk.Frame(parent, bg=accent, padx=24, pady=18)
        header.pack(fill="x", pady=(0, 20))
        tk.Label(header, text=title, bg=accent, fg="#ffffff", font=("Arial", 23, "bold")).pack(side="left")
        tk.Label(header, text=subtitle, bg=accent, fg="#e0f2fe", font=("Arial", 11)).pack(side="left", padx=14)
        ttk.Button(header, text="Logout", command=self.logout).pack(side="right")


class AdminDashboard(BaseDashboard):
    def __init__(self, root, db, current_user):
        super().__init__(root, db, current_user)
        self.selected_user_id = None
        self.root.title("Admin Dashboard")
        self.root.geometry("1050x690")
        self.root.minsize(980, 650)
        self.build_ui()
        self.load_users()

    def build_ui(self):
        clear_window(self.root)
        page = ttk.Frame(self.root)
        page.pack(fill="both", expand=True)
        self.header(page, "Admin Dashboard", f"Signed in as {self.current_user[1]}", COLORS["admin"])

        body = ttk.Frame(page, padding=(24, 0, 24, 24))
        body.pack(fill="both", expand=True)

        form_panel = make_panel(body, padding=18)
        form_panel.pack(side="left", fill="y", padx=(0, 18))

        ttk.Label(form_panel, text="Manage Users", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 14))

        self.username_entry = self.labeled_entry(form_panel, "Username")
        self.password_entry = self.labeled_entry(form_panel, "Password")
        self.email_entry = self.labeled_entry(form_panel, "Email")

        ttk.Label(form_panel, text="Role", style="PanelText.TLabel").pack(anchor="w", pady=(0, 5))
        self.role_combo = ttk.Combobox(form_panel, width=26, state="readonly", values=("admin", "teacher", "student"))
        self.role_combo.pack(fill="x", pady=(0, 16))
        self.role_combo.set("student")

        ttk.Button(form_panel, text="Add User", style="Primary.TButton", command=self.add_user).pack(fill="x", pady=4)
        ttk.Button(form_panel, text="Update Selected", command=self.update_user).pack(fill="x", pady=4)
        ttk.Button(form_panel, text="Delete Selected", command=self.delete_user).pack(fill="x", pady=4)
        ttk.Button(form_panel, text="Clear Form", command=self.clear_fields).pack(fill="x", pady=4)

        table_panel = make_panel(body, padding=18)
        table_panel.pack(side="left", fill="both", expand=True)

        top = ttk.Frame(table_panel, style="Panel.TFrame")
        top.pack(fill="x", pady=(0, 12))
        ttk.Label(top, text="User Directory", style="PanelTitle.TLabel").pack(side="left")

        self.filter_combo = ttk.Combobox(top, width=16, state="readonly", values=("all", "admin", "teacher", "student"))
        self.filter_combo.pack(side="right")
        self.filter_combo.set("all")
        self.filter_combo.bind("<<ComboboxSelected>>", lambda _event: self.load_users())

        columns = ("id", "username", "password", "email", "role")
        self.tree = ttk.Treeview(table_panel, columns=columns, show="headings", height=18)
        for col in columns:
            self.tree.heading(col, text=col.capitalize())

        self.tree.column("id", width=60, anchor="center")
        self.tree.column("username", width=150, anchor="center")
        self.tree.column("password", width=130, anchor="center")
        self.tree.column("email", width=240, anchor="center")
        self.tree.column("role", width=110, anchor="center")

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(table_panel, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)

    def labeled_entry(self, parent, label):
        ttk.Label(parent, text=label, style="PanelText.TLabel").pack(anchor="w", pady=(0, 5))
        entry = ttk.Entry(parent, width=28)
        entry.pack(fill="x", pady=(0, 14), ipady=2)
        return entry

    def load_users(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for row in self.db.get_users_by_role(self.filter_combo.get()):
            self.tree.insert("", "end", values=row)

    def add_user(self):
        values = self.get_form_values()
        if not values:
            return
        try:
            self.db.add_user(*values)
            messagebox.showinfo("Success", "User added successfully.")
            self.clear_fields()
            self.load_users()
        except IntegrityError:
            messagebox.showerror("Error", "Username already exists.")

    def update_user(self):
        if self.selected_user_id is None:
            messagebox.showwarning("No Selection", "Please select a user to update.")
            return
        values = self.get_form_values()
        if not values:
            return
        try:
            self.db.update_user(self.selected_user_id, *values)
            messagebox.showinfo("Success", "User updated successfully.")
            self.clear_fields()
            self.load_users()
        except IntegrityError:
            messagebox.showerror("Error", "Username already exists.")

    def delete_user(self):
        if self.selected_user_id is None:
            messagebox.showwarning("No Selection", "Please select a user to delete.")
            return
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this user?"):
            return
        self.db.delete_user(self.selected_user_id)
        messagebox.showinfo("Success", "User deleted successfully.")
        self.clear_fields()
        self.load_users()

    def get_form_values(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        email = self.email_entry.get().strip()
        role = self.role_combo.get().strip()

        if not username or not password or not email or not role:
            messagebox.showwarning("Missing Data", "Please fill in all fields.")
            return None
        if "@" not in email or "." not in email:
            messagebox.showwarning("Invalid Email", "Please enter a valid email address.")
            return None
        return username, password, email, role

    def on_row_select(self, _event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.selected_user_id = values[0]

        self.username_entry.delete(0, tk.END)
        self.username_entry.insert(0, values[1])
        self.password_entry.delete(0, tk.END)
        self.password_entry.insert(0, values[2])
        self.email_entry.delete(0, tk.END)
        self.email_entry.insert(0, values[3])
        self.role_combo.set(values[4])

    def clear_fields(self):
        self.selected_user_id = None
        self.username_entry.delete(0, tk.END)
        self.password_entry.delete(0, tk.END)
        self.email_entry.delete(0, tk.END)
        self.role_combo.set("student")
        self.tree.selection_remove(self.tree.selection())


class TeacherDashboard(BaseDashboard):
    def __init__(self, root, db, current_user):
        super().__init__(root, db, current_user)
        self.root.title("Teacher Dashboard")
        self.root.geometry("980x640")
        self.root.minsize(920, 600)
        self.build_ui()

    def build_ui(self):
        clear_window(self.root)
        page = ttk.Frame(self.root)
        page.pack(fill="both", expand=True)
        self.header(page, "Teacher Dashboard", f"Welcome, {self.current_user[1]}", COLORS["teacher"])

        body = ttk.Frame(page, padding=(24, 0, 24, 24))
        body.pack(fill="both", expand=True)

        student_count, quiz_count, avg_score = self.db.get_teacher_summary(self.current_user[0])
        stats = ttk.Frame(body)
        stats.pack(fill="x", pady=(0, 18))
        for label, value, accent in [
            ("Students", str(student_count), COLORS["student"]),
            ("Quizzes", str(quiz_count), COLORS["teacher"]),
            ("Average Score", f"{avg_score}%", COLORS["warning"]),
        ]:
            card = make_stat_card(stats, label, value, accent)
            card.pack(side="left", fill="x", expand=True, padx=(0, 12))

        lower = ttk.Frame(body)
        lower.pack(fill="both", expand=True)

        roster = make_panel(lower)
        roster.pack(side="left", fill="both", expand=True, padx=(0, 16))
        ttk.Label(roster, text="Student Roster", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 12))
        self.student_tree = self.make_tree(roster, ("id", "username", "email"), (70, 160, 260))
        for student in self.db.get_students():
            self.student_tree.insert("", "end", values=student)

        quizzes = make_panel(lower)
        quizzes.pack(side="left", fill="both", expand=True)
        ttk.Label(quizzes, text="Your Quizzes", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 12))
        self.quiz_tree = self.make_tree(quizzes, ("id", "title", "subject", "due", "submissions"), (60, 170, 140, 100, 100))
        for quiz in self.db.get_quizzes_for_teacher(self.current_user[0]):
            self.quiz_tree.insert("", "end", values=quiz)

    def make_tree(self, parent, columns, widths):
        frame = ttk.Frame(parent, style="Panel.TFrame")
        frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=12)
        for col, width in zip(columns, widths):
            tree.heading(col, text=col.capitalize())
            tree.column(col, width=width, anchor="center")
        tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        scrollbar.pack(side="right", fill="y")
        tree.configure(yscrollcommand=scrollbar.set)
        return tree


class StudentDashboard(BaseDashboard):
    def __init__(self, root, db, current_user):
        super().__init__(root, db, current_user)
        self.root.title("Student Dashboard")
        self.root.geometry("920x600")
        self.root.minsize(860, 560)
        self.build_ui()

    def build_ui(self):
        clear_window(self.root)
        page = ttk.Frame(self.root)
        page.pack(fill="both", expand=True)
        self.header(page, "Student Dashboard", f"Welcome, {self.current_user[1]}", COLORS["student"])

        body = ttk.Frame(page, padding=(24, 0, 24, 24))
        body.pack(fill="both", expand=True)

        results = self.db.get_student_results(self.current_user[0])
        completed = len(results)
        average = 0
        if results:
            average = round(sum(score / max_score * 100 for *_prefix, score, max_score, _submitted in results) / completed, 1)

        stats = ttk.Frame(body)
        stats.pack(fill="x", pady=(0, 18))
        for label, value, accent in [
            ("Completed Quizzes", str(completed), COLORS["student"]),
            ("Average", f"{average}%", COLORS["primary"]),
            ("Account Role", self.current_user[3].capitalize(), COLORS["warning"]),
        ]:
            card = make_stat_card(stats, label, value, accent)
            card.pack(side="left", fill="x", expand=True, padx=(0, 12))

        lower = ttk.Frame(body)
        lower.pack(fill="both", expand=True)

        profile = make_panel(lower)
        profile.pack(side="left", fill="y", padx=(0, 18))
        ttk.Label(profile, text="My Profile", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 16))
        self.profile_row(profile, "User ID", self.current_user[0])
        self.profile_row(profile, "Username", self.current_user[1])
        self.profile_row(profile, "Email", self.current_user[2])
        self.profile_row(profile, "Role", self.current_user[3].capitalize())

        table_panel = make_panel(lower)
        table_panel.pack(side="left", fill="both", expand=True)
        ttk.Label(table_panel, text="Quiz Results", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 12))

        columns = ("title", "subject", "due", "score", "submitted")
        tree = ttk.Treeview(table_panel, columns=columns, show="headings", height=12)
        for col in columns:
            tree.heading(col, text=col.capitalize())
        tree.column("title", width=190, anchor="center")
        tree.column("subject", width=150, anchor="center")
        tree.column("due", width=110, anchor="center")
        tree.column("score", width=90, anchor="center")
        tree.column("submitted", width=150, anchor="center")
        tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(table_panel, orient="vertical", command=tree.yview)
        scrollbar.pack(side="right", fill="y")
        tree.configure(yscrollcommand=scrollbar.set)

        for title, subject, due_date, score, max_score, submitted_at in results:
            tree.insert("", "end", values=(title, subject, due_date, f"{score}/{max_score}", submitted_at.date()))

    def profile_row(self, parent, label, value):
        box = tk.Frame(parent, bg="#f8fafc", highlightbackground=COLORS["line"], highlightthickness=1, padx=14, pady=10)
        box.pack(fill="x", pady=6)
        tk.Label(box, text=label, bg="#f8fafc", fg=COLORS["muted"], font=("Arial", 9, "bold")).pack(anchor="w")
        tk.Label(box, text=str(value), bg="#f8fafc", fg=COLORS["ink"], font=("Arial", 12)).pack(anchor="w", pady=(2, 0))


def main():
    db = None
    try:
        db = DatabaseManager()
        root = tk.Tk()
        LoginWindow(root, db)
        root.mainloop()
    finally:
        if db:
            db.close()


if __name__ == "__main__":
    main()
