from datetime import datetime, time


PERIODS = [
    {
        "period": 1,
        "name": "Period 1",
        "start": time(9, 0),
        "end": time(9, 55)
    },
    {
        "period": 2,
        "name": "Period 2",
        "start": time(9, 55),
        "end": time(10, 50)
    },
    {
        "period": 3,
        "name": "Period 3",
        "start": time(10, 50),
        "end": time(11, 45)
    },
    {
        "period": 4,
        "name": "Period 4",
        "start": time(12, 15),
        "end": time(13, 10)
    },
    {
        "period": 5,
        "name": "Period 5",
        "start": time(13, 10),
        "end": time(14, 5)
    }
]


def get_current_period():
    """
    Returns current active period.
    Returns None during break or outside college time.
    """

    now = datetime.now().time()

    for p in PERIODS:
        if p["start"] <= now < p["end"]:
            return p

    return None


def get_period_status():
    """
    Returns current attendance status.
    """

    now = datetime.now().time()

    current_period = get_current_period()

    if current_period:
        return {
            "active": True,
            "period": current_period["period"],
            "name": current_period["name"],
            "start": current_period["start"].strftime("%I:%M %p"),
            "end": current_period["end"].strftime("%I:%M %p"),
            "message": f'{current_period["name"]} Attendance Active'
        }

    # Break time
    if time(11, 45) <= now < time(12, 15):
        return {
            "active": False,
            "period": None,
            "name": "Break",
            "start": "11:45 AM",
            "end": "12:15 PM",
            "message": "Break Time - Attendance Closed"
        }

    # Before college
    if now < time(9, 0):
        return {
            "active": False,
            "period": None,
            "name": "Not Started",
            "message": "College hours have not started"
        }

    # After college
    if now >= time(14, 5):
        return {
            "active": False,
            "period": None,
            "name": "College Closed",
            "message": "Today's attendance is closed"
        }

    return {
        "active": False,
        "period": None,
        "name": "Attendance Closed",
        "message": "Attendance is not available at this time"
    }