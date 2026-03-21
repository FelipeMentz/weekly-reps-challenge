import streamlit as st
import pandas as pd
from datetime import date

from app import connect_to_sheets, load_from_sheets, get_custom_week_index
from config import CHALLENGE_CONFIG


st.set_page_config(page_title="Profiles")
st.title("Profiles")

TARGETS = {key: cfg["weekly_target"] for key, cfg in CHALLENGE_CONFIG.items()}
DISPLAY_NAMES = {key: cfg["display_name"] for key, cfg in CHALLENGE_CONFIG.items()}


@st.cache_data(show_spinner=False)
def load_reps_data():
    sheet = connect_to_sheets()
    return load_from_sheets(sheet)


try:
    df = load_reps_data()
except Exception as exc:
    st.error(f"Error loading data: {exc}")
    st.stop()

if df.empty:
    st.info("No reps logged yet.")
    st.stop()

current_week_index = get_custom_week_index(date.today())

weekly_totals = (
    df.groupby(["name", "week_index", "exercise"], as_index=False)["reps"]
    .sum()
)

weekly_pivot = weekly_totals.pivot_table(
    index=["name", "week_index"],
    columns="exercise",
    values="reps",
    aggfunc="sum",
    fill_value=0,
)

for exercise_key in TARGETS:
    if exercise_key not in weekly_pivot.columns:
        weekly_pivot[exercise_key] = 0

completion_mask = pd.Series(True, index=weekly_pivot.index)
for exercise_key, target in TARGETS.items():
    completion_mask &= weekly_pivot[exercise_key] >= target

weekly_pivot = weekly_pivot.reset_index()
weekly_pivot["completed"] = completion_mask.values


user_totals = df.groupby("name")["reps"].sum().sort_values(ascending=False)
user_exercise_totals = (
    df.groupby(["name", "exercise"])["reps"]
    .sum()
    .unstack(fill_value=0)
)


completed_by_user = (
    weekly_pivot[weekly_pivot["completed"]]
    .groupby("name")["week_index"]
    .apply(lambda weeks: sorted(set(weeks)))
)


def get_current_streak(completed_set, current_week):
    streak = 0
    week = current_week - 1
    while week >= 1 and week in completed_set:
        streak += 1
        week -= 1
    return streak


def get_longest_streak(completed_weeks):
    if not completed_weeks:
        return 0
    longest = 1
    current = 1
    for idx in range(1, len(completed_weeks)):
        if completed_weeks[idx] == completed_weeks[idx - 1] + 1:
            current += 1
        else:
            longest = max(longest, current)
            current = 1
    return max(longest, current)


def build_profile_metrics(name):
    completed_weeks = completed_by_user.get(name, [])
    completed_set = set(completed_weeks)
    completed_count = len(completed_weeks)
    current_streak = get_current_streak(completed_set, current_week_index)
    longest_streak = get_longest_streak(completed_weeks)

    totals_by_exercise = user_exercise_totals.loc[name] if name in user_exercise_totals.index else pd.Series()
    totals_by_exercise = totals_by_exercise.reindex(TARGETS.keys(), fill_value=0)

    return {
        "total_reps": int(user_totals.get(name, 0)),
        "completed_weeks": completed_count,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "completed_set": completed_set,
        "totals_by_exercise": totals_by_exercise,
    }


profiles = []
for name in user_totals.index:
    metrics = build_profile_metrics(name)
    profiles.append({"name": name, **metrics})

profiles.sort(
    key=lambda profile: (profile["current_streak"], profile["completed_weeks"], profile["total_reps"]),
    reverse=True,
)


st.caption("Players are ranked by current streak, then completed weeks, then total reps.")


def render_week_badges(completed_set):
    last_week = current_week_index - 1
    if last_week < 1:
        st.write("No completed weeks yet.")
        return

    weeks = list(range(last_week, max(last_week - 5, 0), -1))
    cols = st.columns(len(weeks))

    for col, week in zip(cols, weeks):
        completed = week in completed_set
        color = "#1f8a4c" if completed else "#b3261e"
        col.markdown(
            (
                "<div style=\""
                "padding: 4px 8px;"
                "border-radius: 999px;"
                "background-color: {color};"
                "color: white;"
                "text-align: center;"
                "font-size: 0.8rem;"
                "font-weight: 600;"
                "\">W{week}</div>"
            ).format(color=color, week=week),
            unsafe_allow_html=True,
        )


for profile in profiles:
    with st.container(border=True):
        st.subheader(profile["name"])

        summary_cols = st.columns(4)
        summary_cols[0].metric("Total reps", f"{profile['total_reps']:,}")
        summary_cols[1].metric("Completed weeks", profile["completed_weeks"])
        summary_cols[2].metric("Current streak", profile["current_streak"])
        summary_cols[3].metric("Longest streak", profile["longest_streak"])

        st.markdown("**Total reps by exercise**")
        exercise_cols = st.columns(len(TARGETS))
        for col, exercise_key in zip(exercise_cols, TARGETS.keys()):
            reps_value = int(profile["totals_by_exercise"].get(exercise_key, 0))
            col.metric(DISPLAY_NAMES[exercise_key], f"{reps_value:,}")

        st.markdown("**Last five weeks**")
        render_week_badges(profile["completed_set"])
