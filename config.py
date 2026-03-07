# config.py
# Single source of truth for the Weekly Reps Challenge

from zoneinfo import ZoneInfo

challenge_timezone = ZoneInfo("America/Chicago")

MODE = "prod"   # change to "prod" when deploying

CHALLENGE_CONFIG = {
    "complimentary": {
        "display_name": "Complimentary",
        "weekly_target": 500,
        "order": 1,
    },
    "squat": {
        "display_name": "Squat",
        "weekly_target": 400,
        "order": 2,
    },
    "push-up": {
        "display_name": "Push-up",
        "weekly_target": 300,
        "order": 3,
    },
    "dip": {
        "display_name": "Dip",
        "weekly_target": 200,
        "order": 4,
    },
    "pull-up": {
        "display_name": "Pull-up",
        "weekly_target": 100,
        "order": 5,
    },
}

# Optional helpers (we WILL use these later)
EXERCISE_KEYS = list(CHALLENGE_CONFIG.keys())

TOTAL_WEEKLY_REPS = sum(
    exercise["weekly_target"] for exercise in CHALLENGE_CONFIG.values()
)
