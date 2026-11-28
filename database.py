# =========================================================
# DATABASE.PY
# Automatic Attendance Management System
# MySQL Database - XAMPP
# =========================================================

import mysql.connector
from mysql.connector import Error, IntegrityError
from datetime import datetime, date, time


# =========================================================
# MYSQL CONFIGURATION
# =========================================================

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "root",
    "database": "ams_db"
}


# =========================================================
# COLLEGE PERIOD TIMINGS
# =========================================================

PERIODS = [
    {
        "period": 1,
        "name": "Period 1",
        "start": "09:00",
        "end": "09:55"
    },
    {
        "period": 2,
        "name": "Period 2",
        "start": "09:55",
        "end": "10:50"
    },
    {
        "period": 3,
        "name": "Period 3",
        "start": "10:50",
        "end": "11:45"
    },
    {
        "period": 4,
        "name": "Period 4",
        "start": "12:15",
        "end": "13:10"
    },
    {
        "period": 5,
        "name": "Period 5",
        "start": "13:10",
        "end": "14:05"
    }
]


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_connection():

    try:

        conn = mysql.connector.connect(
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            connection_timeout=5
        )

        if conn.is_connected():
            print("==========================================")
            print("MYSQL DATABASE CONNECTED SUCCESSFULLY")
            print("DATABASE USED :", DB_CONFIG["database"])
            print("MYSQL HOST    :", DB_CONFIG["host"])
            print("MYSQL PORT    :", DB_CONFIG["port"])
            print("==========================================")

            return conn

    except Error as e:

        print("==========================================")
        print("MYSQL CONNECTION ERROR")
        print(e)
        print("==========================================")

        raise
# =========================================================
# DASHBOARD STATISTICS
# =========================================================

def get_dashboard_stats():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # Total students
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM students
        """)

        total_students = cursor.fetchone()["total"]


        # Total present
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM attendance
            WHERE status = 'Present'
        """)

        total_present = cursor.fetchone()["total"]


        # Total absent
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM attendance
            WHERE status = 'Absent'
        """)

        total_absent = cursor.fetchone()["total"]


        # Total attendance records
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM attendance
        """)

        total_records = cursor.fetchone()["total"]


        # Attendance percentage
        if total_records > 0:

            attendance_percentage = round(
                (total_present / total_records) * 100,
                2
            )

        else:

            attendance_percentage = 0


        return {
            "total_students": total_students,
            "total_present": total_present,
            "total_absent": total_absent,
            "total_records": total_records,
            "attendance_percentage": attendance_percentage
        }


    except Error as e:

        print(
            "DASHBOARD STATS ERROR :",
            e
        )

        return {
            "total_students": 0,
            "total_present": 0,
            "total_absent": 0,
            "total_records": 0,
            "attendance_percentage": 0
        }


    finally:

        cursor.close()
        conn.close()
# =========================================================
# MONTHLY SUMMARY
# =========================================================

def get_monthly_summary(month):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                s.id,
                s.name,
                s.register_number,
                s.department,
                s.year,

                COUNT(DISTINCT a.date) AS working_days,

                COALESCE(
                    SUM(
                        CASE
                            WHEN a.status = 'Present'
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS present_periods,

                COALESCE(
                    SUM(
                        CASE
                            WHEN a.status = 'Absent'
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS absent_periods

            FROM students s

            LEFT JOIN attendance a
                ON s.name = a.student_name
                AND LEFT(a.date, 7) = %s

            GROUP BY
                s.id,
                s.name,
                s.register_number,
                s.department,
                s.year

            ORDER BY s.name
        """, (month,))

        rows = cursor.fetchall()

        summary = []

        for row in rows:

            present_periods = int(
                row["present_periods"] or 0
            )

            absent_periods = int(
                row["absent_periods"] or 0
            )

            total_periods = (
                present_periods + absent_periods
            )

            present_days = round(
                present_periods / 5.0,
                2
            )

            absent_days = round(
                absent_periods / 5.0,
                2
            )

            if total_periods > 0:

                percentage = round(
                    (present_periods / total_periods) * 100,
                    2
                )

            else:

                percentage = 0


            summary.append({

                "id": row["id"],

                "name": row["name"],

                "register_number":
                    row["register_number"],

                "department":
                    row["department"],

                "year":
                    row["year"],

                "working_days":
                    int(row["working_days"] or 0),

                "present_days":
                    present_days,

                "absent_days":
                    absent_days,

                "percentage":
                    percentage

            })


        return summary


    except Error as e:

        print(
            "MONTHLY SUMMARY ERROR :",
            e
        )

        return []


    finally:

        cursor.close()
        conn.close()

# =========================================================
# INITIALIZE DATABASE TABLES
# =========================================================

def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # -------------------------------------------------
        # STUDENTS TABLE
        # -------------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                register_number VARCHAR(100) NOT NULL UNIQUE,
                department VARCHAR(255),
                year VARCHAR(50),
                email VARCHAR(255),
                created_at VARCHAR(50) NOT NULL
            )
        """)

        # -------------------------------------------------
        # ATTENDANCE TABLE
        # -------------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_name VARCHAR(255) NOT NULL,
                register_number VARCHAR(100),
                department VARCHAR(255),
                date VARCHAR(20) NOT NULL,
                time VARCHAR(20) NOT NULL,
                period INT NOT NULL,
                period_name VARCHAR(100) NOT NULL,
                status VARCHAR(20) NOT NULL,

                UNIQUE KEY unique_attendance
                (student_name, date, period)
            )
        """)

        conn.commit()

        print("DATABASE TABLES READY")

    except Error as e:

        print("TABLE CREATION ERROR :", e)

        conn.rollback()

        raise

    finally:

        cursor.close()
        conn.close()


# =========================================================
# ADD STUDENT
# =========================================================

def add_student(
    name,
    register_number,
    department="",
    year="",
    email=""
):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        created_at = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        cursor.execute("""
            INSERT INTO students
            (
                name,
                register_number,
                department,
                year,
                email,
                created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            name.strip(),
            register_number.strip(),
            department.strip(),
            year.strip(),
            email.strip(),
            created_at
        ))

        conn.commit()

        return cursor.lastrowid

    except IntegrityError:

        conn.rollback()

        return None

    except Error as e:

        conn.rollback()

        print("ADD STUDENT ERROR :", e)

        return None

    finally:

        cursor.close()
        conn.close()


# =========================================================
# GET ALL STUDENTS
# =========================================================

def get_students():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT *
            FROM students
            ORDER BY id DESC
        """)

        return cursor.fetchall()

    except Error as e:

        print("GET STUDENTS ERROR :", e)

        return []

    finally:

        cursor.close()
        conn.close()


# =========================================================
# GET SINGLE STUDENT
# =========================================================

def get_student(student_id):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT *
            FROM students
            WHERE id = %s
        """, (student_id,))

        return cursor.fetchone()

    except Error as e:

        print("GET STUDENT ERROR :", e)

        return None

    finally:

        cursor.close()
        conn.close()


# =========================================================
# DELETE STUDENT
# =========================================================

def delete_student(student_id):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # First get student
        cursor.execute("""
            SELECT *
            FROM students
            WHERE id = %s
        """, (student_id,))

        student = cursor.fetchone()

        if student is None:

            return False

        # Delete attendance records
        cursor.execute("""
            DELETE FROM attendance
            WHERE student_name = %s
        """, (student["name"],))

        # Delete student
        cursor.execute("""
            DELETE FROM students
            WHERE id = %s
        """, (student_id,))

        conn.commit()

        return True

    except Error as e:

        conn.rollback()

        print("DELETE STUDENT ERROR :", e)

        return False

    finally:

        cursor.close()
        conn.close()


# =========================================================
# CURRENT PERIOD
# =========================================================

def get_current_period():

    now = datetime.now().time()

    for p in PERIODS:

        start_hour, start_minute = map(
            int,
            p["start"].split(":")
        )

        end_hour, end_minute = map(
            int,
            p["end"].split(":")
        )

        start_time = time(
            start_hour,
            start_minute
        )

        end_time = time(
            end_hour,
            end_minute
        )

        if start_time <= now < end_time:

            return p["period"]

    return None


# =========================================================
# CURRENT PERIOD NAME
# =========================================================

def get_period_name(period_number=None):

    if period_number is None:

        period_number = get_current_period()

    for p in PERIODS:

        if p["period"] == period_number:

            return p["name"]

    return None


# =========================================================
# CHECK ATTENDANCE TIME
# =========================================================

def is_attendance_time():

    return get_current_period() is not None


# =========================================================
# CREATE ABSENT RECORDS
# =========================================================

def create_absent_records():

    current_period = get_current_period()

    if current_period is None:

        return False

    period_name = get_period_name(current_period)

    today = date.today().isoformat()

    current_time = datetime.now().strftime(
        "%H:%M:%S"
    )

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # Get all students
        cursor.execute("""
            SELECT
                name,
                register_number,
                department
            FROM students
            ORDER BY name
        """)

        students = cursor.fetchall()

        for student in students:

            # Check whether attendance already exists
            cursor.execute("""
                SELECT id
                FROM attendance
                WHERE student_name = %s
                AND date = %s
                AND period = %s
            """, (
                student["name"],
                today,
                current_period
            ))

            existing = cursor.fetchone()

            if existing is None:

                cursor.execute("""
                    INSERT INTO attendance
                    (
                        student_name,
                        register_number,
                        department,
                        date,
                        time,
                        period,
                        period_name,
                        status
                    )
                    VALUES
                    (
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                """, (
                    student["name"],
                    student["register_number"],
                    student["department"],
                    today,
                    current_time,
                    current_period,
                    period_name,
                    "Absent"
                ))

        conn.commit()

        return True

    except Error as e:

        conn.rollback()

        print("CREATE ABSENT ERROR :", e)

        return False

    finally:

        cursor.close()
        conn.close()


# =========================================================
# MARK ATTENDANCE
# =========================================================

def mark_attendance(student_name):

    if not student_name:

        return {
            "success": False,
            "message": "Student name is empty"
        }

    current_period = get_current_period()

    if current_period is None:

        return {
            "success": False,
            "message": "Attendance time is not active"
        }

    period_name = get_period_name(current_period)

    today = date.today().isoformat()

    current_time = datetime.now().strftime(
        "%H:%M:%S"
    )

    # Face recognition may return underscore
    search_name = student_name.strip().replace(
        "_",
        " "
    )

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # -------------------------------------------------
        # FIND STUDENT
        # -------------------------------------------------

        cursor.execute("""
            SELECT *
            FROM students
            ORDER BY id
        """)

        students = cursor.fetchall()

        student = None

        for s in students:

            db_name = (
                str(s["name"])
                .strip()
                .replace("_", " ")
            )

            if db_name == search_name:

                student = s
                break

        if student is None:

            return {
                "success": False,
                "message": "Student not found"
            }

        # -------------------------------------------------
        # CHECK EXISTING ATTENDANCE
        # -------------------------------------------------

        cursor.execute("""
            SELECT *
            FROM attendance
            WHERE student_name = %s
            AND date = %s
            AND period = %s
        """, (
            student["name"],
            today,
            current_period
        ))

        existing = cursor.fetchone()

        # -------------------------------------------------
        # ALREADY PRESENT
        # -------------------------------------------------

        if existing:

            if str(existing["status"]).lower() == "present":

                return {
                    "success": True,
                    "message": "Attendance already marked",
                    "status": "Present",
                    "student_name": student["name"],
                    "period": current_period,
                    "period_name": period_name
                }

            # -------------------------------------------------
            # CHANGE ABSENT TO PRESENT
            # -------------------------------------------------

            cursor.execute("""
                UPDATE attendance
                SET
                    time = %s,
                    status = %s
                WHERE id = %s
            """, (
                current_time,
                "Present",
                existing["id"]
            ))

            conn.commit()

            return {
                "success": True,
                "message": "Attendance marked successfully",
                "status": "Present",
                "student_name": student["name"],
                "period": current_period,
                "period_name": period_name
            }

        # -------------------------------------------------
        # INSERT NEW PRESENT RECORD
        # -------------------------------------------------

        cursor.execute("""
            INSERT INTO attendance
            (
                student_name,
                register_number,
                department,
                date,
                time,
                period,
                period_name,
                status
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """, (
            student["name"],
            student["register_number"],
            student["department"],
            today,
            current_time,
            current_period,
            period_name,
            "Present"
        ))

        conn.commit()

        return {
            "success": True,
            "message": "Attendance marked successfully",
            "status": "Present",
            "student_name": student["name"],
            "period": current_period,
            "period_name": period_name
        }

    except Error as e:

        conn.rollback()

        print("MARK ATTENDANCE ERROR :", e)

        return {
            "success": False,
            "message": str(e)
        }

    finally:

        cursor.close()
        conn.close()


# =========================================================
# GET ATTENDANCE
# =========================================================

def get_attendance(limit=None):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        query = """
            SELECT *
            FROM attendance
            ORDER BY date DESC, time DESC, id DESC
        """

        if limit is not None:

            query += " LIMIT %s"

            cursor.execute(
                query,
                (int(limit),)
            )

        else:

            cursor.execute(query)

        return cursor.fetchall()

    except Error as e:

        print("GET ATTENDANCE ERROR :", e)

        return []

    finally:

        cursor.close()
        conn.close()


# =========================================================
# GET ATTENDANCE BY DATE
# =========================================================

def get_attendance_by_date(selected_date):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # Get all students
        cursor.execute("""
            SELECT
                id,
                name,
                register_number,
                department,
                year
            FROM students
            ORDER BY name
        """)

        students = cursor.fetchall()

        # Get attendance records for selected date
        cursor.execute("""
            SELECT
                id,
                student_name,
                register_number,
                department,
                date,
                time,
                period,
                period_name,
                status
            FROM attendance
            WHERE date = %s
            ORDER BY student_name, period
        """, (selected_date,))

        attendance_rows = cursor.fetchall()

        # Create attendance map
        attendance_map = {}

        for row in attendance_rows:

            try:
                period_number = int(row["period"])
            except (TypeError, ValueError):
                continue

            key = (
                str(row["student_name"]).strip().lower(),
                period_number
            )

            attendance_map[key] = row

        results = []

        # Create 5 period records for every student
        for student in students:

            student_key = str(
                student["name"]
            ).strip().lower()

            for p in PERIODS:

                period_number = int(p["period"])

                key = (
                    student_key,
                    period_number
                )

                record = attendance_map.get(key)

                if record:

                    # Make sure period name exists
                    record["period_name"] = (
                        record.get("period_name")
                        or p["name"]
                    )

                    results.append(record)

                else:

                    # Virtual absent record
                    results.append({

                        "id": None,

                        "student_name":
                            student["name"],

                        "register_number":
                            student["register_number"],

                        "department":
                            student["department"],

                        "date":
                            selected_date,

                        "time":
                            "",

                        "period":
                            period_number,

                        "period_name":
                            p["name"],

                        "status":
                            "Absent"
                    })

        return results

    except Error as e:

        print(
            "GET ATTENDANCE BY DATE ERROR :",
            e
        )

        return []

    finally:

        cursor.close()
        conn.close()

# =========================================================
# SEMESTER SUMMARY
# =========================================================

def get_semester_summary(start_month, end_month):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                s.id,
                s.name,
                s.register_number,
                s.department,
                s.year,

                COUNT(DISTINCT a.date) AS working_days,

                COALESCE(
                    SUM(
                        CASE
                            WHEN a.status = 'Present'
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS present_periods,

                COALESCE(
                    SUM(
                        CASE
                            WHEN a.status = 'Absent'
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS absent_periods,

                ROUND(
                    COALESCE(
                        SUM(
                            CASE
                                WHEN a.status = 'Present'
                                THEN 1
                                ELSE 0
                            END
                        ),
                        0
                    ) / 5.0,
                    2
                ) AS present_days,

                ROUND(
                    COALESCE(
                        SUM(
                            CASE
                                WHEN a.status = 'Absent'
                                THEN 1
                                ELSE 0
                            END
                        ),
                        0
                    ) / 5.0,
                    2
                ) AS absent_days,

                ROUND(
                    CASE
                        WHEN COUNT(a.id) > 0
                        THEN
                            SUM(
                                CASE
                                    WHEN a.status = 'Present'
                                    THEN 1
                                    ELSE 0
                                END
                            ) * 100.0 / COUNT(a.id)
                        ELSE 0
                    END,
                    2
                ) AS percentage

            FROM students s

            LEFT JOIN attendance a
                ON s.name = a.student_name
                AND LEFT(a.date, 7)
                    BETWEEN %s AND %s

            GROUP BY
                s.id,
                s.name,
                s.register_number,
                s.department,
                s.year

            ORDER BY s.name
        """, (
            start_month,
            end_month
        ))

        return cursor.fetchall()

    except Error as e:

        print("SEMESTER SUMMARY ERROR :", e)

        return []

    finally:

        cursor.close()
        conn.close()


# =========================================================
# TODAY SUMMARY
# =========================================================

def get_today_summary():

    today = date.today().isoformat()

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                COUNT(*) AS total_records,

                SUM(
                    CASE
                        WHEN status = 'Present'
                        THEN 1
                        ELSE 0
                    END
                ) AS present,

                SUM(
                    CASE
                        WHEN status = 'Absent'
                        THEN 1
                        ELSE 0
                    END
                ) AS absent

            FROM attendance

            WHERE date = %s
        """, (today,))

        row = cursor.fetchone()

        total = row["total_records"] or 0
        present = row["present"] or 0
        absent = row["absent"] or 0

        if total > 0:

            percentage = round(
                (present / total) * 100,
                2
            )

        else:

            percentage = 0

        return {
            "date": today,
            "total": total,
            "present": present,
            "absent": absent,
            "percentage": percentage
        }

    except Error as e:

        print("TODAY SUMMARY ERROR :", e)

        return {
            "date": today,
            "total": 0,
            "present": 0,
            "absent": 0,
            "percentage": 0
        }

    finally:

        cursor.close()
        conn.close()


# =========================================================
# STUDENT PORTAL
# =========================================================

def get_student_portal(name, register_number):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        search_name = " ".join(
    name.strip().replace("_", " ").split()
).lower()

        search_register = (
            register_number.strip()
        )

        # -------------------------------------------------
        # GET ALL STUDENTS
        # -------------------------------------------------

        cursor.execute("""
            SELECT *
            FROM students
            ORDER BY id
        """)

        students = cursor.fetchall()

        student = None

        # Flexible matching
        for s in students:

            db_name = " ".join(
                str(s["name"]).strip().replace("_", " ").split()
            ).lower()

            db_register = str(
                s["register_number"]
            ).strip()

            if (
                db_name.lower()
                == search_name.lower()
                and
                db_register.lower()
                == search_register.lower()
            ):

                student = s
                break

        if student is None:

            return None


        # -------------------------------------------------
        # GET ATTENDANCE
        # -------------------------------------------------

        cursor.execute("""
            SELECT *
            FROM attendance
            WHERE student_name = %s
            ORDER BY date DESC, period ASC
        """, (student["name"],))

        records = cursor.fetchall()

        # -------------------------------------------------
        # CALCULATIONS
        # -------------------------------------------------

        total_periods = len(records)

        present_periods = sum(
            1
            for r in records
            if str(r["status"]).strip().lower()
            == "present"
        )

        absent_periods = sum(
            1
            for r in records
            if str(r["status"]).strip().lower()
            == "absent"
        )

        # 5 periods = 1 day
        present_days = round(
            present_periods / 5,
            2
        )

        absent_days = round(
            absent_periods / 5,
            2
        )

        working_days = len(
            set(
                str(r["date"])
                for r in records
            )
        )

        if total_periods > 0:

            percentage = round(
                (present_periods / total_periods) * 100,
                2
            )

        else:

            percentage = 0

        return {
            "student": student,
            "records": records,
            "total_periods": total_periods,
            "present_periods": present_periods,
            "absent_periods": absent_periods,
            "working_days": working_days,
            "present_days": present_days,
            "absent_days": absent_days,
            "percentage": percentage
        }

    except Error as e:

        print("STUDENT PORTAL ERROR :", e)

        return None

    finally:

        cursor.close()
        conn.close()
    
    # =========================================================
# GET ALL STUDENTS
# =========================================================

def get_all_students():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                id,
                name,
                register_number,
                department,
                year,
                email
            FROM students
            ORDER BY name
        """)

        return cursor.fetchall()

    except Error as e:

        print("GET ALL STUDENTS ERROR :", e)

        return []

    finally:

        cursor.close()
        conn.close()


# =========================================================
# INITIALIZE DATABASE WHEN FILE LOADS
# =========================================================

initialize_database()