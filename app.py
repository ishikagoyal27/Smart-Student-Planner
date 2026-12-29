import streamlit as st
import sqlite3
from datetime import date, datetime, timedelta
import time

# -------------------- PAGE SETTINGS --------------------
st.set_page_config(
    page_title="Smart Student Planner",
    page_icon="📚",
    layout="wide"
)

DB_NAME = "student_planner.db"

# -------------------- DATABASE --------------------
def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def setup_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                due_date TEXT,
                priority TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                title TEXT NOT NULL,
                due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS exams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                exam_date TEXT NOT NULL,
                notes TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal_date TEXT NOT NULL UNIQUE,
                goal_text TEXT NOT NULL
            )
        """)

def run_query(query, params=(), fetch=False):
    with get_connection() as conn:
        cursor = conn.execute(query, params)
        if fetch:
            return cursor.fetchall()
        conn.commit()
        return cursor.lastrowid

setup_database()

# -------------------- HELPER FUNCTIONS --------------------
def get_tasks():
    return run_query(
        "SELECT id, title, category, due_date, priority, completed "
        "FROM tasks ORDER BY completed ASC, due_date ASC, id DESC",
        fetch=True
    )

def get_assignments():
    return run_query(
        "SELECT id, subject, title, due_date, status "
        "FROM assignments ORDER BY due_date ASC",
        fetch=True
    )

def get_exams():
    return run_query(
        "SELECT id, subject, exam_date, notes FROM exams ORDER BY exam_date ASC",
        fetch=True
    )

# -------------------- HEADER & NAVIGATION --------------------
st.title("📚 Smart Student Planner")
st.caption("Plan smart • Study better • Achieve more")
st.write("Your personal space to manage tasks, assignments, exams and study sessions.")

menu = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "My Tasks", "Assignments", "Exam Planner", "Study Timer", "Study Tips"]
)
st.sidebar.divider()
st.sidebar.caption("Your planner saves information in a local SQLite database.")

# -------------------- DASHBOARD --------------------
if menu == "Dashboard":
    tasks = get_tasks()
    assignments = get_assignments()
    exams = get_exams()

    total_tasks = len(tasks)
    completed_tasks = sum(1 for task in tasks if task[5] == 1)
    pending_tasks = total_tasks - completed_tasks
    completion = int((completed_tasks / total_tasks) * 100) if total_tasks else 0

    st.header("Welcome to your Dashboard! 👋")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Tasks", total_tasks)
    c2.metric("Completed", completed_tasks)
    c3.metric("Pending", pending_tasks)
    c4.metric("Completion", f"{completion}%")

    st.subheader("Overall Progress")
    st.progress(completion / 100 if total_tasks else 0)
    st.caption(f"You have completed {completed_tasks} out of {total_tasks} tasks.")

    today = date.today()
    today_text = today.isoformat()
    st.subheader("📅 Upcoming deadlines")
    upcoming = []
    for item in assignments:
        if item[4] == "Pending" and item[3] >= today_text:
            upcoming.append(("Assignment", item[2], item[1], item[3]))
    for item in exams:
        if item[2] >= today_text:
            upcoming.append(("Exam", item[1], "", item[2]))
    upcoming.sort(key=lambda x: x[3])

    if upcoming:
        for kind, title, subject, due in upcoming[:5]:
            days_left = (date.fromisoformat(due) - today).days
            timing = "Today" if days_left == 0 else f"In {days_left} day(s)"
            st.write(f"**{kind}: {title}**" + (f" — {subject}" if subject else "") + f"  ·  {due}  ·  {timing}")
    else:
        st.info("No upcoming deadlines. Add an assignment or exam to see it here.")

    st.subheader("🎯 Today's Study Goal")
    saved_goal = run_query(
        "SELECT goal_text FROM goals WHERE goal_date = ?", (today_text,), fetch=True
    )
    current_goal = saved_goal[0][0] if saved_goal else ""
    with st.form("daily_goal_form"):
        goal = st.text_input("What do you want to study today?", value=current_goal)
        save_goal = st.form_submit_button("Save today's goal")
    if save_goal:
        if goal.strip():
            try:
                run_query(
                    "INSERT OR REPLACE INTO goals (goal_date, goal_text) VALUES (?, ?)",
                    (today_text, goal.strip())
                )
                st.success("Today's goal saved successfully! 🎉")
            except Exception as e:
                st.error(f"Goal save nahi hua: {e}")
        else:
            st.warning("Please enter a goal first.")
        st.divider()
    st.subheader("📌 Your Saved Goal")

    saved_goal = run_query(
        "SELECT goal_text FROM goals WHERE goal_date = ?",
        (today_text,),
        fetch=True
    )

    if saved_goal:
        st.success(f"🎯 {saved_goal[0][0]}")
    else:
        st.info("No goal saved for today yet.")
        
    
    
# -------------------- TASK MANAGER --------------------
elif menu == "My Tasks":
    st.header("✅ My Task Manager")
    st.write("Add your work, set a priority and mark it complete when finished.")

    with st.form("add_task_form", clear_on_submit=True):
        title = st.text_input("Task name", placeholder="Example: Revise Python loops")
        c1, c2, c3 = st.columns(3)
        category = c1.selectbox("Category", ["Study", "Personal", "Project", "Other"])
        priority = c2.selectbox("Priority", ["High", "Medium", "Low"], index=1)
        due = c3.date_input("Due date", value=date.today())
        add_task = st.form_submit_button("➕ Add Task")

    if add_task:
        if title.strip():
            run_query(
                "INSERT INTO tasks (title, category, due_date, priority, completed, created_at) "
                "VALUES (?, ?, ?, ?, 0, ?)",
                (title.strip(), category, due.isoformat(), priority, datetime.now().isoformat(timespec="seconds"))
            )
            st.success("Task added successfully!")
            st.rerun()
        else:
            st.warning("Please enter a task name.")

    st.divider()
    tasks = get_tasks()
    if not tasks:
        st.info("No tasks yet. Add your first task above!")
    else:
        filter_choice = st.selectbox("Show tasks", ["All", "Pending", "Completed"])
        shown = [t for t in tasks if filter_choice == "All"
                 or (filter_choice == "Pending" and t[5] == 0)
                 or (filter_choice == "Completed" and t[5] == 1)]

        for task in shown:
            task_id, task_title, task_category, task_due, task_priority, completed = task
            with st.container(border=True):
                left, middle, right = st.columns([5, 2, 1])
                with left:
                    st.write(("~~" + task_title + "~~") if completed else f"**{task_title}**")
                    st.caption(f"{task_category} · Due: {task_due or 'Not set'} · Priority: {task_priority}")
                with middle:
                    if completed:
                        st.success("Completed")
                        if st.button("Reopen", key=f"reopen_{task_id}"):
                            run_query("UPDATE tasks SET completed = 0 WHERE id = ?", (task_id,))
                            st.rerun()
                    else:
                        if st.button("Mark done", key=f"done_{task_id}"):
                            run_query("UPDATE tasks SET completed = 1 WHERE id = ?", (task_id,))
                            st.rerun()
                with right:
                    if st.button("🗑️ Delete", key=f"delete_task_{task_id}"):
                        run_query("DELETE FROM tasks WHERE id = ?", (task_id,))
                        st.rerun()

# -------------------- ASSIGNMENT TRACKER --------------------
elif menu == "Assignments":
    st.header("📝 Assignment Tracker")
    with st.form("assignment_form", clear_on_submit=True):
        subject = st.text_input("Subject", placeholder="Example: Mathematics")
        assignment_title = st.text_input("Assignment name", placeholder="Example: Unit 2 worksheet")
        due_date = st.date_input("Submission deadline", value=date.today() + timedelta(days=7))
        submitted = st.form_submit_button("Add Assignment")
    if submitted:
        if subject.strip() and assignment_title.strip():
            run_query(
                "INSERT INTO assignments (subject, title, due_date, status) VALUES (?, ?, ?, 'Pending')",
                (subject.strip(), assignment_title.strip(), due_date.isoformat())
            )
            st.success("Assignment added!")
            st.rerun()
        else:
            st.warning("Please fill in both subject and assignment name.")

    st.divider()
    assignments = get_assignments()
    if assignments:
        for item in assignments:
            assignment_id, sub, title, due, status = item
            days_left = (date.fromisoformat(due) - date.today()).days
            with st.container(border=True):
                a, b, c = st.columns([4, 2, 1])
                with a:
                    st.write(f"**{title}**")
                    st.caption(f"{sub} · Due: {due}")
                with b:
                    if status == "Submitted":
                        st.success("Submitted")
                    elif days_left < 0:
                        st.error(f"Overdue by {abs(days_left)} day(s)")
                    elif days_left == 0:
                        st.warning("Due today")
                    else:
                        st.info(f"{days_left} day(s) left")
                with c:
                    if status == "Pending":
                        if st.button("Mark submitted", key=f"submit_{assignment_id}"):
                            run_query("UPDATE assignments SET status='Submitted' WHERE id=?", (assignment_id,))
                            st.rerun()
                    if st.button("Delete", key=f"delete_assignment_{assignment_id}"):
                        run_query("DELETE FROM assignments WHERE id=?", (assignment_id,))
                        st.rerun()
    else:
        st.info("No assignments added yet.")

# -------------------- EXAM PLANNER --------------------
elif menu == "Exam Planner":
    st.header("🧠 Exam Planner")
    with st.form("exam_form", clear_on_submit=True):
        exam_subject = st.text_input("Subject", placeholder="Example: Programming in C")
        exam_date = st.date_input("Exam date", value=date.today() + timedelta(days=14))
        notes = st.text_area("Topics / preparation notes", placeholder="Example: Arrays, functions, pointers...")
        add_exam = st.form_submit_button("Add Exam")
    if add_exam:
        if exam_subject.strip():
            run_query(
                "INSERT INTO exams (subject, exam_date, notes) VALUES (?, ?, ?)",
                (exam_subject.strip(), exam_date.isoformat(), notes.strip())
            )
            st.success("Exam added to your planner!")
            st.rerun()
        else:
            st.warning("Please enter the subject.")

    st.divider()
    exams = get_exams()
    if exams:
        for item in exams:
            exam_id, subject, exam_day, exam_notes = item
            days_left = (date.fromisoformat(exam_day) - date.today()).days
            with st.container(border=True):
                a, b = st.columns([4, 1])
                with a:
                    st.write(f"**{subject}**")
                    st.caption(f"Exam date: {exam_day}")
                    if exam_notes:
                        st.write(exam_notes)
                with b:
                    if days_left < 0:
                        st.caption("Date passed")
                    elif days_left == 0:
                        st.warning("Exam today!")
                    else:
                        st.metric("Days left", days_left)
                    if st.button("Delete", key=f"delete_exam_{exam_id}"):
                        run_query("DELETE FROM exams WHERE id=?", (exam_id,))
                        st.rerun()
    else:
        st.info("No exams added yet. Add your exam dates above.")

# -------------------- STUDY TIMER --------------------
elif menu == "Study Timer":
    st.header("⏱️ Focus Study Timer")
    st.write("Use a focused study session followed by a short break.")

    if "timer_running" not in st.session_state:
        st.session_state.timer_running = False
    if "timer_end" not in st.session_state:
        st.session_state.timer_end = None
    if "timer_minutes" not in st.session_state:
        st.session_state.timer_minutes = 25

    minutes = st.selectbox("Choose focus duration", [15, 25, 30, 45, 60], index=1)
    st.session_state.timer_minutes = minutes

    if st.button("▶️ Start / Restart timer"):
        st.session_state.timer_end = time.time() + minutes * 60
        st.session_state.timer_running = True
        st.rerun()

    if st.session_state.timer_running and st.session_state.timer_end:
        remaining = max(0, int(st.session_state.timer_end - time.time()))
        mins, secs = divmod(remaining, 60)
        st.markdown(f"<h1 style='text-align:center;font-size:64px'>{mins:02d}:{secs:02d}</h1>", unsafe_allow_html=True)
        if remaining == 0:
            st.session_state.timer_running = False
            st.success("🎉 Focus session complete! Take a short break.")
        else:
            st.caption("Timer updates when the page refreshes. Click Refresh below to update the countdown.")
            if st.button("Refresh timer"):
                st.rerun()
    else:
        st.info(f"Ready for a {minutes}-minute focus session.")

    if st.button("⏹️ Reset timer"):
        st.session_state.timer_running = False
        st.session_state.timer_end = None
        st.rerun()

    st.caption("Tip: Keep this page open while you study. The timer is session-based and is not stored in the database.")

# -------------------- STUDY TIPS --------------------
elif menu == "Study Tips":
    st.header("💡 Smart Study Tips")
    st.write("Small habits can make your study sessions more effective.")
    tips = [
        ("Use the 25–5 method", "Study with full focus for 25 minutes, then take a 5-minute break."),
        ("Start with the hardest task", "Choose one important or difficult task and work on it first."),
        ("Break big work into steps", "Turn a large assignment into smaller tasks you can finish."),
        ("Revise actively", "Close your notes and try to recall the main points from memory."),
        ("Plan tomorrow today", "Before ending your day, add your top priorities for tomorrow.")
    ]
    for heading, description in tips:
        with st.container(border=True):
            st.write(f"**{heading}**")
            st.write(description)

st.sidebar.divider()
st.sidebar.caption("Made with ❤️ by Ishika Goyal")

