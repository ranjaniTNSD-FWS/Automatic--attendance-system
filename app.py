from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    Response,
    flash,
    session
)

from datetime import datetime, date
import csv
import io
import os
import re

from database import (
    initialize_database,
    add_student,
    get_students,
    get_student,
    delete_student,
    get_dashboard_stats,
    mark_attendance,
    get_attendance,
    get_attendance_by_date,
    get_monthly_summary,
    get_semester_summary,
    get_student_portal,
    get_current_period,
    get_period_name,
    is_attendance_time,
    create_absent_records,
)

from face_engine import (
    load_known_faces,
    recognize_faces
)


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

app.secret_key = "amas-final-year-project-secret-key"

DATASET_DIR = "dataset"

os.makedirs(DATASET_DIR, exist_ok=True)


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

initialize_database()


# =========================================================
# LOAD FACE DATASET
# =========================================================

try:
    known_encodings, known_names = load_known_faces()

    print("----------------------------------------")
    print(f"Loaded {len(known_names)} face sample(s).")
    print("----------------------------------------")

except Exception as e:

    print("----------------------------------------")
    print("FACE DATASET LOAD ERROR")
    print(str(e))
    print("----------------------------------------")

    known_encodings = []
    known_names = []


# =========================================================
# ADMIN LOGIN
# =========================================================

ADMIN_ID = "admin"
ADMIN_PASSWORD = "1234"


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def safe_folder_name(name):

    """
    Convert student name into a safe dataset folder name.
    Example:
    Ranjani R -> Ranjani_R
    """

    name = str(name).strip()

    name = re.sub(
        r'[<>:"/\\|?*]',
        "",
        name
    )

    name = re.sub(
        r"\s+",
        "_",
        name
    )

    return name


def get_period_data():

    """
    Returns current period in dictionary format.

    Important:
    get_current_period() returns an INTEGER.

    Example:
    1

    But templates may need:
    current_period["period"]

    So we convert it here.
    """

    try:

        period_number = get_current_period()

    except Exception:

        period_number = None


    if period_number is None:

        return {
            "period": None,
            "name": "No Active Period",
            "active": False
        }


    try:

        period_name = get_period_name(period_number)

    except Exception:

        period_name = f"Period {period_number}"


    return {
        "period": period_number,
        "name": period_name,
        "active": True
    }


# =========================================================
# GLOBAL TEMPLATE VARIABLES
# =========================================================

@app.context_processor
def inject_globals():

    current_period = get_period_data()

    try:

        attendance_time = is_attendance_time()

    except Exception:

        attendance_time = False


    return {

        "current_year": datetime.now().year,

        # Dictionary format
        "current_period": current_period,

        # Numeric period separately
        "current_period_number": current_period["period"],

        # Period name
        "period_name": current_period["name"],

        # Attendance active status
        "attendance_time": attendance_time
    }


# =========================================================
# ADMIN PAGE PROTECTION
# =========================================================

@app.before_request
def protect_admin_pages():

    endpoint = request.endpoint


    # Pages that everyone can access
    public_endpoints = {

        "dashboard",

        "student_portal",

        "login",

        "static"
    }


    # Pages/API that require admin login
    admin_endpoints = {

        "recognition",

        "students",

        "students_add",

        "upload_photos",

        "students_delete",

        "attendance",

        "reports",

        "settings",

        "api_stats",

        "api_current_period",

        "reload_faces",

        "api_recognize",

        "export_csv",

        "logout"
    }


    if endpoint in public_endpoints:

        return None


    if endpoint in admin_endpoints:

        if not session.get("admin_logged_in"):

            return redirect(url_for("login"))


        return None


    return None


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/")
def dashboard():

    try:

        stats = get_dashboard_stats()

    except Exception as e:

        print("DASHBOARD ERROR:", e)

        stats = {}


    try:

        recent = get_attendance(limit=8)

    except Exception as e:

        print("RECENT ATTENDANCE ERROR:", e)

        recent = []


    return render_template(

        "dashboard.html",

        stats=stats,

        recent=recent
    )


# =========================================================
# RECOGNITION PAGE
# =========================================================

@app.route("/recognition")
def recognition():

    return render_template("recognition.html")


# =========================================================
# STUDENT MANAGEMENT
# =========================================================

@app.route("/students")
def students():

    student_list = get_students()

    return render_template(

        "students.html",

        students=student_list
    )


# =========================================================
# ADD STUDENT
# =========================================================

@app.route("/students/add", methods=["POST"])
def students_add():

    name = request.form.get(
        "name",
        ""
    ).strip()


    register_number = request.form.get(
        "register_number",
        ""
    ).strip()


    department = request.form.get(
        "department",
        ""
    ).strip()


    year = request.form.get(
        "year",
        ""
    ).strip()


    email = request.form.get(
        "email",
        ""
    ).strip()


    # -------------------------
    # Validation
    # -------------------------

    if not name:

        flash(
            "Student name is required.",
            "error"
        )

        return redirect(
            url_for("students")
        )


    if not register_number:

        flash(
            "Register number is required.",
            "error"
        )

        return redirect(
            url_for("students")
        )


    try:

        # -------------------------
        # Save student in MySQL
        # -------------------------

        student_id = add_student(

            name=name,

            register_number=register_number,

            department=department,

            year=year,

            email=email
        )


        # -------------------------
        # Create dataset folder
        # -------------------------

        folder_name = safe_folder_name(name)

        student_folder = os.path.join(

            DATASET_DIR,

            folder_name
        )


        os.makedirs(

            student_folder,

            exist_ok=True
        )


        flash(

            "Student registered successfully.",

            "success"
        )


    except Exception as e:

        print(
            "ADD STUDENT ERROR:",
            e
        )

        flash(

            f"Unable to add student: {e}",

            "error"
        )


    return redirect(
        url_for("students")
    )


# =========================================================
# UPLOAD STUDENT PHOTOS
# =========================================================

@app.route(
    "/students/<int:student_id>/photos",
    methods=["POST"]
)
def upload_photos(student_id):

    global known_encodings
    global known_names


    student = get_student(student_id)


    if not student:

        flash(
            "Student not found.",
            "error"
        )

        return redirect(
            url_for("students")
        )


    folder_name = safe_folder_name(
        student["name"]
    )


    student_folder = os.path.join(

        DATASET_DIR,

        folder_name
    )


    os.makedirs(

        student_folder,

        exist_ok=True
    )


    files = request.files.getlist(
        "photos"
    )


    saved_count = 0


    for file in files:

        if not file:

            continue


        filename = file.filename


        if not filename:

            continue


        # Only image files
        allowed_extensions = {

            ".jpg",
            ".jpeg",
            ".png",
            ".webp"
        }


        extension = os.path.splitext(
            filename
        )[1].lower()


        if extension not in allowed_extensions:

            continue


        # Safe filename
        new_filename = (
            f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
            f"{extension}"
        )


        save_path = os.path.join(

            student_folder,

            new_filename
        )


        file.save(save_path)

        saved_count += 1


    # Reload face dataset
    try:

        known_encodings, known_names = load_known_faces()

    except Exception as e:

        print(
            "FACE RELOAD ERROR:",
            e
        )


    flash(

        f"{saved_count} photo(s) uploaded successfully.",

        "success"
    )


    return redirect(
        url_for("students")
    )


# =========================================================
# DELETE STUDENT
# =========================================================

@app.route(
    "/students/<int:student_id>/delete",
    methods=["POST"]
)
def students_delete(student_id):

    global known_encodings
    global known_names


    student = get_student(student_id)


    if not student:

        flash(
            "Student not found.",
            "error"
        )

        return redirect(
            url_for("students")
        )


    # -------------------------
    # Delete dataset folder
    # -------------------------

    folder_name = safe_folder_name(
        student["name"]
    )


    student_folder = os.path.join(

        DATASET_DIR,

        folder_name
    )


    if os.path.exists(student_folder):

        import shutil

        try:

            shutil.rmtree(
                student_folder
            )

        except Exception as e:

            print(
                "DATASET DELETE ERROR:",
                e
            )


    # -------------------------
    # Delete from MySQL
    # -------------------------

    try:

        delete_student(student_id)


        known_encodings, known_names = (
            load_known_faces()
        )


        flash(

            "Student deleted successfully.",

            "success"
        )


    except Exception as e:

        print(
            "DELETE STUDENT ERROR:",
            e
        )

        flash(

            f"Unable to delete student: {e}",

            "error"
        )


    return redirect(
        url_for("students")
    )


# =========================================================
# ATTENDANCE PAGE
# =========================================================

@app.route("/attendance")
def attendance():

    selected_date = request.args.get("date")

    if not selected_date:
        selected_date = date.today().isoformat()

    try:
        if (
            selected_date == date.today().isoformat()
            and is_attendance_time()
        ):
            create_absent_records()
    except Exception as e:
        print("ABSENT RECORD ERROR:", e)

    records = get_attendance_by_date(selected_date)

    # Build students list from attendance records
    students = []

    seen = set()

    for r in records:
        name = r.get("student_name")

        if name and name not in seen:
            students.append({
                "name": name,
                "register_number": r.get("register_number", ""),
                "department": r.get("department", "")
            })
            seen.add(name)

    return render_template(
        "attendance.html",
        students=students,
        records=records,
        selected_date=selected_date
    )
# =========================================================
# REPORTS
# =========================================================

@app.route("/reports")
def reports():

    report_type = request.args.get(
        "type",
        "monthly"
    )


    # =====================================================
    # SEMESTER REPORT
    # =====================================================

    if report_type == "semester":

        start_month = request.args.get(
            "start_month"
        )


        end_month = request.args.get(
            "end_month"
        )


        if not start_month:

            current = datetime.now()

            start_month = (
                f"{current.year}-01"
            )


        if not end_month:

            current = datetime.now()

            end_month = (
                f"{current.year}-12"
            )


        summary = get_semester_summary(

            start_month,

            end_month
        )


        return render_template(

            "reports.html",

            summary=summary,

            report_type="semester",

            start_month=start_month,

            end_month=end_month,
            
            month=""
        )


    # =====================================================
    # MONTHLY REPORT
    # =====================================================

    month = request.args.get(
        "month"
    )


    if not month:

        month = datetime.now().strftime(
            "%Y-%m"
        )


    summary = get_monthly_summary(
        month
    )


    return render_template(

        "reports.html",

        summary=summary,

        report_type="monthly",

        month=month,
        start_month="",
        end_month=""
    )


# =========================================================
# STUDENT PORTAL
# =========================================================

@app.route(
    "/student-portal",
    methods=["GET", "POST"]
)
def student_portal():

    result = None


    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()


        register_number = request.form.get(
            "register_number",
            ""
        ).strip()


        if not name or not register_number:

            flash(

                "Please enter Student Name and Register Number.",

                "error"
            )

        else:

            try:

                result = get_student_portal(

                    name,

                    register_number
                )


                if result is None:

                    flash(

                        "Student not found. Check Name and Register Number.",

                        "error"
                    )


            except Exception as e:

                print(
                    "STUDENT PORTAL ERROR:",
                    e
                )

                flash(

                    f"Unable to load attendance: {e}",

                    "error"
                )


    return render_template(

        "student_portal.html",

        result=result
    )


# =========================================================
# SETTINGS
# =========================================================

@app.route("/settings")
def settings():

    return render_template(
        "settings.html"
    )


# =========================================================
# API - DASHBOARD STATS
# =========================================================

@app.route("/api/stats")
def api_stats():

    try:

        stats = get_dashboard_stats()

        return jsonify(stats)

    except Exception as e:

        print(
            "API STATS ERROR:",
            e
        )

        return jsonify({

            "success": False,

            "error": str(e)

        }), 500


# =========================================================
# API - CURRENT PERIOD
# =========================================================

@app.route("/api/current-period")
def api_current_period():

    try:

        # IMPORTANT:
        # get_current_period() returns integer

        period_number = get_current_period()


        if period_number is None:

            return jsonify({

                "success": True,

                "active": False,

                "period": None,

                "period_name": "No Active Period",

                "attendance_time": False
            })


        try:

            period_name = get_period_name(
                period_number
            )

        except Exception:

            period_name = (
                f"Period {period_number}"
            )


        try:

            attendance_active = (
                is_attendance_time()
            )

        except Exception:

            attendance_active = False


        return jsonify({

            "success": True,

            "active": True,

            "period": period_number,

            "period_name": period_name,

            "attendance_time": attendance_active
        })


    except Exception as e:

        print(
            "CURRENT PERIOD ERROR:",
            e
        )

        return jsonify({

            "success": False,

            "error": str(e)

        }), 500


# =========================================================
# API - RELOAD FACES
# =========================================================

@app.route(
    "/api/reload-faces",
    methods=["POST"]
)
def reload_faces():

    global known_encodings
    global known_names


    try:

        known_encodings, known_names = (
            load_known_faces()
        )


        return jsonify({

            "success": True,

            "count": len(known_names),

            "message": (
                f"Loaded {len(known_names)} face sample(s)."
            )
        })


    except Exception as e:

        print(
            "RELOAD FACES ERROR:",
            e
        )


        return jsonify({

            "success": False,

            "error": str(e)

        }), 500


# =========================================================
# API - FACE RECOGNITION
# =========================================================

@app.route(
    "/api/recognize",
    methods=["POST"]
)
def api_recognize():

    global known_encodings
    global known_names


    try:

        # -------------------------------------------------
        # Check current period
        # -------------------------------------------------

        period_number = get_current_period()


        if period_number is None:

            return jsonify({

                "success": False,

                "message": (
                    "Attendance is not active now."
                ),

                "results": []
            })


        try:

            period_name = get_period_name(
                period_number
            )

        except Exception:

            period_name = (
                f"Period {period_number}"
            )


        # -------------------------------------------------
        # Create absent records first
        # -------------------------------------------------

        try:

            create_absent_records()

        except Exception as e:

            print(
                "CREATE ABSENT ERROR:",
                e
            )


        # -------------------------------------------------
        # Get image from browser
        # -------------------------------------------------

        data = request.get_json(
            silent=True
        )


        if not data:
            return jsonify({

                "success": False,

                "message": "No image data received.",

                "results": []
            }), 400


        image_data = data.get(
            "image"
        )


        if not image_data:

            image_data = data.get(
                "frame"
            )


        if not image_data:

            return jsonify({

                "success": False,

                "message": "Camera image is empty.",

                "results": []
            }), 400


        # -------------------------------------------------
        # Decode Base64 image
        # -------------------------------------------------

        import base64
        import cv2
        import numpy as np


        if "," in image_data:

            image_data = image_data.split(
                ",",
                1
            )[1]


        image_bytes = base64.b64decode(
            image_data
        )


        image_array = np.frombuffer(
            image_bytes,
            dtype=np.uint8
        )


        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )


        if frame is None:

            return jsonify({

                "success": False,

                "message": "Unable to decode camera image.",

                "results": []
            }), 400


        # -------------------------------------------------
        # Check face dataset
        # -------------------------------------------------

        if not known_encodings:

            return jsonify({

                "success": False,

                "message": (
                    "No face dataset found. "
                    "Upload student photos and reload dataset."
                ),

                "results": []
            })


        # -------------------------------------------------
        # Recognize faces
        # -------------------------------------------------

        try:

            recognized = recognize_faces(

                frame,

                known_encodings,

                known_names
            )

        except TypeError:

            # Compatibility with older face_engine.py

            recognized = recognize_faces(
                frame
            )


        # -------------------------------------------------
        # Normalize recognition result
        # -------------------------------------------------

        if recognized is None:

            recognized = []


        if not isinstance(
            recognized,
            list
        ):

            recognized = [recognized]


        results = []


        for item in recognized:

            name = None
            box = None


            # ---------------------------------------------
            # Dictionary result
            # ---------------------------------------------

            if isinstance(
                item,
                dict
            ):

                name = item.get(
                    "name"
                )

                box = item.get(
                    "box"
                )


            # ---------------------------------------------
            # Tuple/list result
            # ---------------------------------------------

            elif isinstance(
                item,
                (tuple, list)
            ):

                if len(item) >= 1:

                    name = item[0]


                if len(item) >= 2:

                    box = item[1]


            # ---------------------------------------------
            # String result
            # ---------------------------------------------

            elif isinstance(
                item,
                str
            ):

                name = item


            # ---------------------------------------------
            # Ignore invalid result
            # ---------------------------------------------

            else:

                continue


            if name is None:

                continue


            name = str(
                name
            ).strip()


            # ---------------------------------------------
            # Unknown face
            # ---------------------------------------------

            if (

                not name
                or name.lower()
                in {
                    "unknown",
                    "unknown person",
                    "none"
                }

            ):

                results.append({

                    "name": "Unknown",

                    "status": "Unknown",

                    "attendance_marked": False,

                    "box": box
                })

                continue


            # ---------------------------------------------
            # Mark attendance
            # ---------------------------------------------

            attendance_marked = False

            status = "Present"


            try:

                mark_result = mark_attendance(
                    name
                )


                if isinstance(
                    mark_result,
                    dict
                ):

                    status = mark_result.get(
                        "status",
                        "Present"
                    )


                    attendance_marked = (
                        mark_result.get(
                            "attendance_marked",
                            True
                        )
                    )

                elif isinstance(
                    mark_result,
                    bool
                ):

                    attendance_marked = (
                        mark_result
                    )

                elif mark_result is None:

                    attendance_marked = True

                else:

                    attendance_marked = True

                    status = str(
                        mark_result
                    )


            except Exception as e:

                print(
                    "MARK ATTENDANCE ERROR:",
                    e
                )

                status = "Error"

                attendance_marked = False


            results.append({

                "name": name,

                "status": status,

                "attendance_marked": attendance_marked,

                "box": box
            })


        # -------------------------------------------------
        # Final response
        # -------------------------------------------------

        return jsonify({

            "success": True,

            "period": period_number,

            "period_name": period_name,

            "results": results
        })


    except Exception as e:

        print(
            "RECOGNITION API ERROR:",
            e
        )


        import traceback

        traceback.print_exc()


        return jsonify({

            "success": False,

            "message": str(e),

            "error": str(e),

            "results": []

        }), 500
        # =========================================================
# EXPORT ATTENDANCE CSV
# =========================================================

@app.route("/export/csv")
def export_csv():

    selected_date = request.args.get(
        "date"
    )


    if not selected_date:

        selected_date = date.today().isoformat()


    records = get_attendance_by_date(
        selected_date
    )


    output = io.StringIO()


    writer = csv.writer(
        output
    )


    # Header
    writer.writerow([

        "Date",

        "Student Name",

        "Register Number",

        "Department",

        "Period",

        "Period Name",

        "Status",

        "Time"

    ])


    for row in records:

        writer.writerow([

            row.get(
                "date",
                ""
            ),

            row.get(
                "student_name",
                ""
            ),

            row.get(
                "register_number",
                ""
            ),

            row.get(
                "department",
                ""
            ),

            row.get(
                "period",
                ""
            ),

            row.get(
                "period_name",
                ""
            ),

            row.get(
                "status",
                ""
            ),

            row.get(
                "time",
                ""
            )
        ])


    csv_data = output.getvalue()


    output.close()


    filename = (
        f"attendance_{selected_date}.csv"
    )


    return Response(

        csv_data,

        mimetype="text/csv",

        headers={

            "Content-Disposition":
                f"attachment; filename={filename}"

        }
    )


# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if session.get(
        "admin_logged_in"
    ):

        return redirect(
            url_for("dashboard")
        )


    error = None


    if request.method == "POST":

        admin_id = request.form.get(
            "admin_id",
            ""
        ).strip()


        password = request.form.get(
            "password",
            ""
        )


        if (

            admin_id == ADMIN_ID
            and password == ADMIN_PASSWORD

        ):

            session[
                "admin_logged_in"
            ] = True


            session[
                "admin_id"
            ] = admin_id


            flash(

                "Admin login successful.",

                "success"
            )


            return redirect(
                url_for("dashboard")
            )


        else:

            error = (
                "Invalid Admin ID or Password."
            )


    return render_template(

        "login.html",

        error=error
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )


# =========================================================
# ERROR HANDLERS
# =========================================================

@app.errorhandler(404)
def page_not_found(error):

    return render_template(
        "base.html"
    ), 404


@app.errorhandler(500)
def internal_server_error(error):

    print(
        "INTERNAL SERVER ERROR:",
        error
    )


    return jsonify({

        "success": False,

        "error": "Internal server error."

    }), 500


# =========================================================
# RUN APPLICATION
# =========================================================
if __name__ == "__main__":
    print()
    print("=" * 55)
    print("       AUTOMATIC ATTENDANCE SYSTEM")
    print("=" * 55)
    print("Server   : http://127.0.0.1:5000")
    print("Database : MySQL - ams_db")
    print("MySQL Host : 127.0.0.1")
    print("MySQL Port : 3306")
    print("=" * 55)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
