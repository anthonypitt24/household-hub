import streamlit as st
import sqlite3
from datetime import datetime, timedelta
import pandas as pd

# ============================================================
# PAGE SETUP
# ============================================================

st.set_page_config(
    page_title="Household Hub",
    page_icon="🏠",
    layout="centered"
)


# ============================================================
# DATABASE
# ============================================================

def get_db():
    return sqlite3.connect(
        "chores.db",
        check_same_thread=False
    )


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            owner TEXT NOT NULL,
            zone TEXT NOT NULL,
            frequency TEXT NOT NULL,
            target_day TEXT,
            last_completed TEXT,
            interval_days INTEGER DEFAULT 7
        )
    """)

    c.execute("SELECT COUNT(*) FROM tasks")

    if c.fetchone()[0] == 0:

        seed_tasks = [
            (
                "Bins Kerbside",
                "Anthony",
                "Communal",
                "Weekly",
                "Monday",
                None,
                7
            ),
            (
                "Upstairs Bathroom Deep Clean",
                "Anthony",
                "Upstairs",
                "Weekly",
                "Monday",
                None,
                7
            ),
            (
                "Upstairs Hoovering",
                "Anthony",
                "Upstairs",
                "Weekly",
                "Monday",
                None,
                7
            ),
            (
                "Brodie's Room Tidy & Dust",
                "Anthony",
                "Upstairs",
                "Weekly",
                "Monday",
                None,
                7
            ),
            (
                "Downstairs Communal Reset",
                "Kseniia",
                "Downstairs",
                "Weekly",
                None,
                None,
                7
            ),
            (
                "Myron's Room Tidy",
                "Myron",
                "Upstairs",
                "Weekly",
                "Sunday",
                None,
                7
            ),
            (
                "Cut Garden Grass",
                "Anthony",
                "Garden",
                "Monthly",
                None,
                None,
                28
            )
        ]

        c.executemany("""
            INSERT INTO tasks (
                title,
                owner,
                zone,
                frequency,
                target_day,
                last_completed,
                interval_days
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, seed_tasks)

        conn.commit()

    conn.close()


init_db()


# ============================================================
# COMPLETE TASK
# ============================================================

def complete_task(task_id):

    conn = get_db()
    c = conn.cursor()

    c.execute(
        """
        UPDATE tasks
        SET last_completed = ?
        WHERE id = ?
        """,
        (
            datetime.now().isoformat(),
            task_id
        )
    )

    conn.commit()
    conn.close()


# ============================================================
# CHECK WHETHER TASK IS DUE
# ============================================================

def is_due(row):

    # Never completed = due
    if pd.isna(row["last_completed"]):
        return True

    if not row["last_completed"]:
        return True

    try:
        last_dt = datetime.fromisoformat(
            str(row["last_completed"])
        )
    except (ValueError, TypeError):
        return True

    days_passed = (
        datetime.now() - last_dt
    ).days

    return days_passed >= int(
        row["interval_days"]
    )


# ============================================================
# LOAD TASKS
# ============================================================

conn = get_db()

df = pd.read_sql_query(
    "SELECT * FROM tasks",
    conn
)

conn.close()


# ============================================================
# MAIN PAGE
# ============================================================

today = datetime.now()

st.title("🏠 Household Hub")

st.caption(
    today.strftime("%A, %d %B %Y")
)


# ============================================================
# MONDAY WARNING
# ============================================================

if today.strftime("%A") == "Monday":

    st.warning(
        "⚠️ **Monday Routine:** "
        "Evening bin rollout, upstairs hoovering, "
        "and bathroom clean due tonight."
    )


# ============================================================
# USER SELECTION
# ============================================================

users = [
    "Anthony",
    "Kseniia",
    "Myron",
    "All Tasks"
]

selected_user = st.segmented_control(
    "Select View",
    users,
    default="Anthony"
)


# ============================================================
# FILTER TASKS
# ============================================================

if selected_user != "All Tasks":

    df_filtered = df[
        df["owner"] == selected_user
    ]

else:

    df_filtered = df


st.divider()


# ============================================================
# SPLIT INTO DUE / COMPLETED
# ============================================================

due_tasks = []
completed_tasks = []

for _, row in df_filtered.iterrows():

    if is_due(row):

        due_tasks.append(row)

    else:

        completed_tasks.append(row)


# ============================================================
# DUE TASKS
# ============================================================

st.subheader("📋 Due for Action")

if not due_tasks:

    st.success(
        "🎉 All up to date! Great job."
    )

else:

    for task in due_tasks:

        col1, col2 = st.columns(
            [4, 1]
        )

        with col1:

            st.markdown(
                f"**{task['title']}**"
            )

            detail = (
                f"*{task['owner']} • "
                f"{task['zone']}*"
            )

            if pd.notna(
                task["target_day"]
            ):

                if task["target_day"]:

                    detail += (
                        f" • Scheduled: "
                        f"{task['target_day']}"
                    )

            st.caption(detail)

        with col2:

            if st.button(
                "Done",
                key=f"done_{task['id']}"
            ):

                complete_task(
                    task["id"]
                )

                st.rerun()


# ============================================================
# RECENTLY COMPLETED
# ============================================================

if completed_tasks:

    st.divider()

    st.subheader(
        "✅ Recently Completed"
    )

    for task in completed_tasks:

        # Safely deal with database values
        if pd.isna(
            task["last_completed"]
        ):
            continue

        try:

            last_dt = datetime.fromisoformat(
                str(task["last_completed"])
            )

        except (
            ValueError,
            TypeError
        ):

            continue

        completed_date = last_dt.strftime(
            "%d %b"
        )

        next_due_date = (
            last_dt
            + timedelta(
                days=int(
                    task["interval_days"]
                )
            )
        ).strftime("%d %b")

        st.markdown(
            f"**{task['title']}** — "
            f"Completed on {completed_date} "
            f"*(Next: {next_due_date})*"
        )
