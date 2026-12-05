
import streamlit as st
import sqlite3
import calendar
from datetime import date, timedelta

st.set_page_config(
    page_title="HabitFlow",
    page_icon="🎯",
    layout="wide"
)

DB_FILE = "habitflow.db"


# DATABASE CONNECTION
def get_connection():
    return sqlite3.connect(DB_FILE)


# DATABASE INITIALIZATION
def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                created_at TEXT NOT NULL,
                active INTEGER DEFAULT 1
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS habit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER NOT NULL,
                log_date TEXT NOT NULL,
                status TEXT NOT NULL,
                UNIQUE(habit_id, log_date)
            )
        """)


# GET ACTIVE HABITS
def get_habits():
    with get_connection() as conn:
        return conn.execute("""
            SELECT id, name, category
            FROM habits
            WHERE active = 1
            ORDER BY id DESC
        """).fetchall()


# GET TODAY'S LOGS
def get_today_logs():
    with get_connection() as conn:
        return conn.execute("""
            SELECT habit_id, status
            FROM habit_logs
            WHERE log_date = ?
        """, (date.today().isoformat(),)).fetchall()


# CALCULATE HABIT STREAK
def get_habit_streak(habit_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT log_date, status
            FROM habit_logs
            WHERE habit_id = ?
            ORDER BY log_date DESC
        """, (habit_id,)).fetchall()

    completed_dates = {
        row[0] for row in rows
        if row[1] == "Completed"
    }

    today = date.today()

    if today.isoformat() not in completed_dates:
        check_date = today - timedelta(days=1)
    else:
        check_date = today

    streak = 0

    while check_date.isoformat() in completed_dates:
        streak += 1
        check_date -= timedelta(days=1)

    return streak


# INITIALIZE APP
initialize_database()

st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
    }

    [data-testid="stMetric"] {
        background: #172554;
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetric"] label,
    [data-testid="stMetric"] [data-testid="stMetricValue"],
    [data-testid="stMetric"] [data-testid="stMetricDelta"] {
        color: white !important;
    }

    /* MOBILE CALENDAR ONLY */
    @media (max-width: 600px) {

        .st-key-calendar_grid {
            width: 100%;
            overflow: hidden;
        }

        .st-key-calendar_grid [data-testid="stHorizontalBlock"] {
            display: flex !important;
            flex-wrap: nowrap !important;
            gap: 2px !important;
        }

        .st-key-calendar_grid [data-testid="column"] {
            min-width: 0 !important;
            width: 0 !important;
            flex: 1 1 0 !important;
            padding: 0 1px !important;
        }

        .st-key-calendar_grid [data-testid="stMarkdownContainer"] {
            font-size: 11px !important;
            text-align: center !important;
        }

        .st-key-calendar_grid [data-testid="stMarkdownContainer"] p {
            margin-bottom: 4px !important;
        }

        .st-key-calendar_grid [data-testid="stVerticalBlock"] {
            gap: 4px !important;
        }
    }
</style>
""", unsafe_allow_html=True)


# HEADER
st.title("🎯 HabitFlow")
st.caption("Build better habits, one day at a time.")

st.sidebar.title("HabitFlow")

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "My Habits", "Daily Tracker", "Calendar", "Statistics"]
)

habits = get_habits()
logs = dict(get_today_logs())


# DASHBOARD
if page == "Dashboard":

    st.subheader("Today's Overview")
    st.write(date.today().strftime("%A, %d %B %Y"))

    total = len(habits)

    completed = sum(
        1 for habit in habits
        if logs.get(habit[0]) == "Completed"
    )

    percentage = completed / total * 100 if total else 0

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Habits", total)
    c2.metric("Completed Today", completed)
    c3.metric("Daily Progress", f"{percentage:.0f}%")

    st.progress(percentage / 100)

    st.subheader("Your Habits")

    if habits:
        for habit in habits:

            status = logs.get(habit[0], "Pending")
            streak = get_habit_streak(habit[0])

            st.write(
                f"**{habit[1]}** — {status} "
                f"🔥 {streak} day streak"
            )
    else:
        st.info("No habits yet. Add your first habit!")


# MY HABITS
elif page == "My Habits":

    st.subheader("➕ Add a New Habit")

    with st.form("add_habit"):
        name = st.text_input("Habit Name")

        category = st.selectbox(
            "Category",
            [
                "Health",
                "Fitness",
                "Learning",
                "Productivity",
                "Personal",
                "Other"
            ]
        )

        submitted = st.form_submit_button("Add Habit")

        if submitted:
            if name.strip():
                with get_connection() as conn:
                    conn.execute("""
                        INSERT INTO habits
                        (name, category, created_at)
                        VALUES (?, ?, ?)
                    """, (
                        name.strip(),
                        category,
                        date.today().isoformat()
                    ))

                st.success("Habit added!")
                st.rerun()
            else:
                st.warning("Please enter a habit name.")

    st.divider()
    st.subheader("Manage Your Habits")

    for habit in habits:

        habit_id, old_name, old_category = habit

        with st.expander(f"🎯 {old_name}"):

            with st.form(f"edit_{habit_id}"):

                new_name = st.text_input(
                    "Habit Name",
                    value=old_name
                )

                categories = [
                    "Health",
                    "Fitness",
                    "Learning",
                    "Productivity",
                    "Personal",
                    "Other"
                ]

                new_category = st.selectbox(
                    "Category",
                    categories,
                    index=categories.index(old_category)
                )

                save = st.form_submit_button("Save Changes")

                if save:
                    if new_name.strip():
                        with get_connection() as conn:
                            conn.execute("""
                                UPDATE habits
                                SET name=?, category=?
                                WHERE id=?
                            """, (
                                new_name.strip(),
                                new_category,
                                habit_id
                            ))

                        st.success("Habit updated!")
                        st.rerun()
                    else:
                        st.warning("Habit name cannot be empty.")

            if st.button(
                "Archive Habit",
                key=f"archive_{habit_id}"
            ):
                with get_connection() as conn:
                    conn.execute("""
                        UPDATE habits
                        SET active=0
                        WHERE id=?
                    """, (habit_id,))

                st.success("Habit archived!")
                st.rerun()


# DAILY TRACKER
elif page == "Daily Tracker":

    st.subheader("📅 Daily Habit Tracker")

    if not habits:

        st.info("Add some habits first.")

    else:

        for habit in habits:

            habit_id, name, category = habit

            current_status = logs.get(
                habit_id,
                "Pending"
            )

            status = st.selectbox(
                name,
                ["Pending", "Completed", "Skipped"],
                index=[
                    "Pending",
                    "Completed",
                    "Skipped"
                ].index(current_status),
                key=f"habit_{habit_id}"
            )

            if status != current_status:

                with get_connection() as conn:

                    if status == "Pending":

                        conn.execute("""
                            DELETE FROM habit_logs
                            WHERE habit_id=? AND log_date=?
                        """, (
                            habit_id,
                            date.today().isoformat()
                        ))

                    else:

                        conn.execute("""
                            INSERT INTO habit_logs
                            (habit_id, log_date, status)
                            VALUES (?, ?, ?)

                            ON CONFLICT(habit_id, log_date)
                            DO UPDATE SET status=excluded.status
                        """, (
                            habit_id,
                            date.today().isoformat(),
                            status
                        ))

                st.rerun()



# CALENDAR
elif page == "Calendar":

    st.subheader("🗓️ Monthly Habit Calendar")

    today = date.today()

    col1, col2 = st.columns(2)

    with col1:
        selected_month = st.selectbox(
            "Month",
            range(1, 13),
            index=today.month - 1,
            format_func=lambda m: calendar.month_name[m]
        )

    with col2:
        selected_year = st.selectbox(
            "Year",
            range(today.year - 5, today.year + 2),
            index=5
        )

    month_days = calendar.monthcalendar(
        selected_year,
        selected_month
    )

    with get_connection() as conn:
        month_logs = conn.execute("""
            SELECT log_date, status
            FROM habit_logs
            WHERE log_date LIKE ?
        """, (
            f"{selected_year}-{selected_month:02d}-%",
        )).fetchall()

    daily_status = {}

    for log_date, status in month_logs:
        daily_status.setdefault(log_date, []).append(status)

    st.caption(
        "🟢 All completed | 🟡 Partially completed | "
        "🔴 Skipped only | ⚪ No activity"
    )

    # RESPONSIVE CALENDAR CSS
    st.markdown("""
    <style>

    .mobile-calendar-wrap {
        display: none;
    }

    .mobile-calendar-grid {
        display: grid;
        grid-template-columns: repeat(7, minmax(0, 1fr));
        gap: 5px;
        width: 100%;
    }

    .mobile-weekday {
        text-align: center;
        font-size: 12px;
        font-weight: 700;
        padding: 6px 0;
    }

    .mobile-day {
        min-width: 0;
        min-height: 48px;
        background: #f1f5f9;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 3px;
        color: #172554;
    }

    .mobile-day.empty {
        background: transparent;
        border: none;
    }

    .mobile-day.today {
        border: 2px solid #2563eb;
        background: #dbeafe;
    }

    .mobile-day .symbol {
        font-size: 15px;
        line-height: 18px;
    }

    .mobile-day .day-number {
        font-size: 13px;
        font-weight: 600;
        line-height: 16px;
    }

  @media (max-width: 1024px) {
    .st-key-desktop_calendar {
        display: none !important;
    }

    .st-key-mobile_calendar {
        display: block !important;
    }
}

    @media (min-width: 769px) {
        .mobile-calendar-wrap {
            display: none !important;
        }
    }

    .st-key-mobile_calendar {
    display: none;
}

@media (max-width: 768px) {
    .st-key-desktop_calendar {
        display: none !important;
    }

    .st-key-mobile_calendar {
        display: block !important;
    }
}

    </style>
    """, unsafe_allow_html=True)

    # DESKTOP CALENDAR - ORIGINAL LAYOUT
    with st.container(key="desktop_calendar"):

        headers = [
            "Mon", "Tue", "Wed", "Thu",
            "Fri", "Sat", "Sun"
        ]

        cols = st.columns(7)

        for col, header in zip(cols, headers):
            col.markdown(f"**{header}**")

        for week in month_days:

            cols = st.columns(7)

            for col, day in zip(cols, week):

                if day == 0:
                    col.write(" ")
                    continue

                current_date = date(
                    selected_year,
                    selected_month,
                    day
                )

                date_key = current_date.isoformat()
                statuses = daily_status.get(date_key, [])

                if not statuses:
                    symbol = "⚪"
                elif all(s == "Completed" for s in statuses):
                    symbol = "🟢"
                elif all(s == "Skipped" for s in statuses):
                    symbol = "🔴"
                else:
                    symbol = "🟡"

                if current_date == today:
                    col.markdown(f"**{symbol} {day}**")
                else:
                    col.write(f"{symbol} {day}")

   
    # MOBILE CALENDAR - CSS GRID

    mobile_parts = []

    mobile_parts.append("""
    <style>
        html, body {
            margin: 0;
            padding: 0;
            width: 100%;
            font-family: Arial, sans-serif;
        }

        .mobile-calendar-grid {
            display: grid;
            grid-template-columns: repeat(7, minmax(0, 1fr));
            gap: 5px;
            width: 100%;
            box-sizing: border-box;
        }

        .mobile-weekday {
            text-align: center;
            font-size: 12px;
            font-weight: bold;
            padding: 8px 0;
        }

        .mobile-day {
            min-width: 0;
            min-height: 48px;
            background: #f1f5f9;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 3px;
            color: #172554;
        }

        .mobile-day.empty {
            background: transparent;
            border: none;
        }

        .mobile-day.today {
            border: 2px solid #2563eb;
            background: #dbeafe;
        }

        .symbol {
            font-size: 15px;
            line-height: 18px;
        }

        .day-number {
            font-size: 13px;
            font-weight: bold;
        }
    </style>

    <div class="mobile-calendar-grid">
    """)

    headers = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    for header in headers:
        mobile_parts.append(
            f'<div class="mobile-weekday">{header}</div>'
        )

    for week in month_days:

        for day in week:

            if day == 0:
                mobile_parts.append(
                    '<div class="mobile-day empty"></div>'
                )
                continue

            current_date = date(
                selected_year,
                selected_month,
                day
            )

            date_key = current_date.isoformat()
            statuses = daily_status.get(date_key, [])

            if not statuses:
                symbol = "⚪"
            elif all(s == "Completed" for s in statuses):
                symbol = "🟢"
            elif all(s == "Skipped" for s in statuses):
                symbol = "🔴"
            else:
                symbol = "🟡"

            today_class = (
                "today" if current_date == today else ""
            )

            mobile_parts.append(f"""
                <div class="mobile-day {today_class}">
                    <span class="symbol">{symbol}</span>
                    <span class="day-number">{day}</span>
                </div>
            """)

    mobile_parts.append("</div>")

    mobile_html = "".join(mobile_parts)

    with st.container(key="mobile_calendar"):
        st.components.v1.html(
            mobile_html,
            height=75 + len(month_days) * 58,
            scrolling=False
        )

    st.divider()

    st.subheader("Selected Month Summary")

    total_logs = len(month_logs)

    completed_logs = sum(
        1 for _, status in month_logs
        if status == "Completed"
    )

    skipped_logs = sum(
        1 for _, status in month_logs
        if status == "Skipped"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Records", total_logs)
    c2.metric("Completed", completed_logs)
    c3.metric("Skipped", skipped_logs)

# STATISTICS
elif page == "Statistics":

    st.subheader("📊 Habit Statistics")

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT status, COUNT(*)
            FROM habit_logs
            GROUP BY status
        """).fetchall()

    stats = dict(rows)

    completed = stats.get("Completed", 0)
    skipped = stats.get("Skipped", 0)

    c1, c2, c3 = st.columns(3)

    c1.metric("Completed Logs", completed)
    c2.metric("Skipped Logs", skipped)
    c3.metric("Total Logs", completed + skipped)

    st.divider()

    st.subheader("🔥 Current Habit Streaks")

    if habits:

        for habit in habits:

            streak = get_habit_streak(habit[0])

            st.write(
                f"**{habit[1]}** — 🔥 {streak} days"
            )

    else:

        st.info("Add habits to see your streaks.")

    st.divider()

    st.subheader("📊 Weekly Progress")

    today = date.today()

    monday = today - timedelta(days=today.weekday())

    weekly_data = []

    with get_connection() as conn:
        for i in range(7):
            current_day = monday + timedelta(days=i)

            completed = conn.execute("""
                SELECT COUNT(*)
                FROM habit_logs
                WHERE log_date = ?
                AND status = 'Completed'
            """, (current_day.isoformat(),)).fetchone()[0]

            weekly_data.append({
                "Day": current_day.strftime("%a"),
                "Completed Habits": completed
            })

    import pandas as pd

    weekly_df = pd.DataFrame(weekly_data)

    st.bar_chart(
        weekly_df.set_index("Day"),
        y="Completed Habits"
    )
