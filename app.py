
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from mysql.connector import IntegrityError
from db import get_db_connection
import secrets
import os
from dotenv import load_dotenv
app = Flask(__name__)
load_dotenv()
app.secret_key = os.getenv("FLASK_SECRET_KEY")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/reporter-dashboard")
def reporter_dashboard():
    if "user_id" not in session:
        flash("Please log in to access your dashboard.")
        return redirect(url_for("home"))

    if session.get("role") != "reporter":
        flash("You are not authorized to view this page.")
        return redirect(url_for("home"))

    return render_template("reporter_dashboard.html")


@app.route("/register", methods=["POST"])
def register():
    fullname = request.form.get("fullname")
    email = request.form.get("email")
    password = request.form.get("password")
    confirm_password = request.form.get("confirm_password")

    if password != confirm_password:
        flash("Passwords do not match.")
        return redirect(url_for("home"))

    if len(password) < 8:
        flash("Password must contain at least 8 characters.")
        return redirect(url_for("home"))

    password_hash = generate_password_hash(password)

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        query = """
            INSERT INTO users (full_name, email, password_hash)
            VALUES (%s, %s, %s)
        """
        cursor.execute(query, (fullname, email, password_hash))
        connection.commit()
        flash("Registration successful! You can now log in.")

    except IntegrityError:
        flash("This email address is already registered.")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("home"))


@app.route("/login", methods=["POST"])
def login():
    email = request.form.get("email")
    password = request.form.get("password")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()

        if user and check_password_hash(
            user["password_hash"], password
        ):
            session["user_id"] = user["user_id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]

            if user["role"] == "reporter":
                return redirect(url_for("reporter_dashboard"))

            flash("Your dashboard is not available yet.")

        else:
            flash("Invalid email address or password.")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("home"))


@app.route("/report-complaint", methods=["GET", "POST"])
def report_complaint():
    if "user_id" not in session:
        flash("Please log in first.")
        return redirect(url_for("home"))

    if session.get("role") != "reporter":
        flash("You are not authorized to access this page.")
        return redirect(url_for("home"))

    if request.method == "POST":
        title = request.form.get("title")
        category_id = request.form.get("category_id")
        location = request.form.get("location")
        priority = request.form.get("priority")
        description = request.form.get("description")

        reference_number = "CFMRTS-" + secrets.token_hex(4).upper()

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                "SELECT category_name FROM complaint_categories WHERE category_id = %s",
                (category_id,)
            )

            category = cursor.fetchone()

            if not category:
                flash("Please select a valid complaint category.")
                return redirect(url_for("report_complaint"))

            query = """
                INSERT INTO complaints
                (reference_number, reporter_id, category, title,
                 description, location, priority, category_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """

            cursor.execute(query, (
                reference_number,
                session["user_id"],
                category["category_name"],
                title,
                description,
                location,
                priority,
                category_id
            ))

            connection.commit()

            flash(
                "Complaint submitted successfully! Reference: "
                + reference_number
            )

            return redirect(url_for("reporter_dashboard"))

        finally:
            cursor.close()
            connection.close()

    return render_template("report_complaint.html")


@app.route("/my-complaints")
def my_complaints():
    if "user_id" not in session:
        flash("Please log in first.")
        return redirect(url_for("home"))

    if session.get("role") != "reporter":
        flash("You are not authorized to access this page.")
        return redirect(url_for("home"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT *
            FROM complaints
            WHERE reporter_id = %s
            ORDER BY created_at DESC
        """

        cursor.execute(query, (session["user_id"],))
        complaints = cursor.fetchall()

        return render_template(
            "my_complaints.html",
            complaints=complaints
        )

    finally:
        cursor.close()
        connection.close()

@app.route("/track-complaint", methods=["GET", "POST"])
def track_complaint():
    if "user_id" not in session:
        flash("Please log in first.")
        return redirect(url_for("home"))

    if session.get("role") != "reporter":
        flash("You are not authorized to access this page.")
        return redirect(url_for("home"))

    complaint = None
    error = None

    if request.method == "POST":
        reference_number = request.form.get(
            "reference_number", ""
        ).strip()

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            query = """
                SELECT *
                FROM complaints
                WHERE reference_number = %s
                AND reporter_id = %s
            """

            cursor.execute(
                query,
                (reference_number, session["user_id"])
            )

            complaint = cursor.fetchone()

            if not complaint:
                error = "No complaint found with that reference number."

        finally:
            cursor.close()
            connection.close()

    return render_template(
        "track_complaint.html",
        complaint=complaint,
        error=error
    )


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out successfully.")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
