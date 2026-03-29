import math

from src.core.exceptions import AppException
from src.models.study_timeline import TimelineDay, TimelineRequest, TimelineTask


SUBJECTS: dict[str, list[dict[str, int | str]]] = {
    "Math": [
        {"topic": "Algebra", "hours": 2},
        {"topic": "Functions", "hours": 2},
        {"topic": "Limits", "hours": 3},
        {"topic": "Differentiation", "hours": 4},
        {"topic": "Integration", "hours": 5},
    ],
    "Physics": [
        {"topic": "Kinematics", "hours": 3},
        {"topic": "Dynamics", "hours": 4},
        {"topic": "Thermodynamics", "hours": 5},
        {"topic": "Optics", "hours": 4},
    ],
    "Computer Science": [
        {"topic": "Data Structures", "hours": 4},
        {"topic": "Algorithms", "hours": 5},
        {"topic": "Databases", "hours": 3},
        {"topic": "Operating Systems", "hours": 4},
    ],
}


def generate_study_timeline(payload: TimelineRequest) -> list[TimelineDay]:
    subject = payload.subject
    days_available = payload.days_available

    if subject not in SUBJECTS:
        raise AppException(status_code=400, error="invalid_subject", message="Invalid subject")

    topics = [
        {"topic": str(item["topic"]), "hours": int(item["hours"])}
        for item in SUBJECTS[subject]
    ]
    total_hours = sum(item["hours"] for item in topics)
    target_hours_per_day = max(1, math.ceil(total_hours / days_available))

    schedule: list[TimelineDay] = []
    current_day = {
        "day": 1,
        "total_hours": 0,
        "tasks": [],
    }

    for topic in topics:
        topic_name = topic["topic"]
        remaining_topic_hours = int(topic["hours"])

        while remaining_topic_hours > 0:
            remaining_day_hours = target_hours_per_day - int(current_day["total_hours"])

            if remaining_day_hours <= 0:
                schedule.append(
                    TimelineDay(
                        day=int(current_day["day"]),
                        total_hours=int(current_day["total_hours"]),
                        tasks=list(current_day["tasks"]),
                    )
                )
                current_day = {
                    "day": int(current_day["day"]) + 1,
                    "total_hours": 0,
                    "tasks": [],
                }
                remaining_day_hours = target_hours_per_day

            allocated_hours = min(remaining_topic_hours, remaining_day_hours)
            current_day["tasks"].append(TimelineTask(topic=topic_name, hours=allocated_hours))
            current_day["total_hours"] = int(current_day["total_hours"]) + allocated_hours
            remaining_topic_hours -= allocated_hours

    if current_day["tasks"]:
        schedule.append(
            TimelineDay(
                day=int(current_day["day"]),
                total_hours=int(current_day["total_hours"]),
                tasks=list(current_day["tasks"]),
            )
        )

    return schedule
