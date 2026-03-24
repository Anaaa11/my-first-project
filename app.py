from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector

app = Flask(__name__)
app.secret_key = "pixelbeauty_secret"

# =============================
# KONEKCIJA SA BAZOM
# =============================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password=""
)

cursor = db.cursor()
cursor.execute("CREATE DATABASE IF NOT EXISTS pixel_beauty")
cursor.close()
db.close()

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="pixel_beauty"
)

cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS services (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    price INT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS appointments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fullname VARCHAR(100),
    phone VARCHAR(20),
    service_id INT,
    date DATE,
    time TIME,
    FOREIGN KEY (service_id) REFERENCES services(id)
)
""")

cursor.execute("""
INSERT IGNORE INTO services (id, name, price) VALUES
(1, 'Šminka', 3000),
(2, 'Frizura', 2500),
(3, 'Manikir', 2000),
(4, 'Pedikir', 2200)
""")

db.commit()
cursor.close()

# =============================
# HOME
# =============================
@app.route("/")
def home():
    return render_template("home.html")

# =============================
# BOOKING – KLIJENT
# =============================
@app.route("/booking", methods=["GET", "POST"])
def booking():
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM services")
    services = cursor.fetchall()

    if request.method == "POST":
        fullname = request.form["fullname"]
        phone = request.form["phone"]
        service_id = request.form["service"]
        date = request.form["date"]
        time = request.form["time"]

        cursor.execute("""
            SELECT id FROM appointments
            WHERE date=%s AND time=%s
        """, (date, time))

        if cursor.fetchone():
            flash("Termin je već zauzet!", "danger")
        else:
            cursor.execute("""
                INSERT INTO appointments (fullname, phone, service_id, date, time)
                VALUES (%s, %s, %s, %s, %s)
            """, (fullname, phone, service_id, date, time))
            db.commit()
            flash("Uspešno ste zakazali termin!", "success")
            cursor.close()
            return redirect(url_for("booking"))

    cursor.close()
    return render_template("booking.html", services=services)

# =============================
# LOGIN – ADMIN
# =============================
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("admin_panel"))

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "1234":
            session["admin"] = True
            return redirect(url_for("admin_panel"))
        else:
            flash("Pogrešno korisničko ime ili lozinka", "danger")

    return render_template("login.html")

# =============================
# ADMIN PANEL
# =============================
@app.route("/admin")
def admin_panel():
    if not session.get("admin"):
        return redirect(url_for("login"))

    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT a.id, a.fullname, a.phone, s.name AS service, a.date, a.time
        FROM appointments a
        JOIN services s ON a.service_id = s.id
        ORDER BY a.date, a.time
    """)
    appointments = cursor.fetchall()
    cursor.close()

    return render_template("admin.html", appointments=appointments)

# =============================
# EDIT
# =============================
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    if not session.get("admin"):
        return redirect(url_for("login"))

    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM appointments WHERE id=%s", (id,))
    appointment = cursor.fetchone()

    cursor.execute("SELECT * FROM services")
    services = cursor.fetchall()

    if request.method == "POST":
        cursor.execute("""
            UPDATE appointments SET
            fullname=%s,
            phone=%s,
            service_id=%s,
            date=%s,
            time=%s
            WHERE id=%s
        """, (
            request.form["fullname"],
            request.form["phone"],
            request.form["service"],
            request.form["date"],
            request.form["time"],
            id
        ))
        db.commit()
        cursor.close()
        return redirect(url_for("admin_panel"))

    cursor.close()
    return render_template("edit.html", appointment=appointment, services=services)

# =============================
# DELETE
# =============================
@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):
    if not session.get("admin"):
        return redirect(url_for("login"))

    cursor = db.cursor()
    cursor.execute("DELETE FROM appointments WHERE id=%s", (id,))
    db.commit()
    cursor.close()

    return redirect(url_for("admin_panel"))

# =============================
# LOGOUT
# =============================
@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("login"))

# =============================
# RUN
# =============================
if __name__ == "__main__":
    app.run(debug=True)
