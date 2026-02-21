from flask import Flask, render_template, request, redirect, url_for, session
from flask_mysqldb import MySQL
from datetime import datetime
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = "fleet_secret"

mysql = MySQL(app)

# ---------------- LOGIN ----------------

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()

        if user and password == user[2]:
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[3]

            if user[3] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))

        return "Invalid Credentials"

    return render_template("login.html")


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ---------------- DASHBOARDS ----------------

@app.route('/admin')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM vehicles WHERE status='On Trip'")
    active = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM vehicles WHERE status='In Shop'")
    maintenance = cur.fetchone()[0]
    cur.close()

    return render_template("admin_dashboard.html",
                           username=session['username'],
                           active=active,
                           maintenance=maintenance)


@app.route('/user')
def user_dashboard():
    if session.get('role') != 'user':
        return redirect(url_for('login'))

    return render_template("user_dashboard.html",
                           username=session['username'])


# ---------------- VEHICLES ----------------

@app.route('/vehicles')
def vehicles():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM vehicles")
    data = cur.fetchall()
    cur.close()
    return render_template("vehicles.html", vehicles=data)


@app.route('/add_vehicle', methods=['GET', 'POST'])
def add_vehicle():
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO vehicles (name, model, license_plate, max_capacity, odometer)
            VALUES (%s, %s, %s, %s, %s)
        """, (request.form['name'], request.form['model'],
              request.form['license_plate'], request.form['max_capacity'],
              request.form['odometer']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('vehicles'))

    return render_template("add_vehicle.html")


# ---------------- DRIVERS ----------------

@app.route('/drivers')
def drivers():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM drivers")
    data = cur.fetchall()
    cur.close()
    return render_template("drivers.html", drivers=data)


@app.route('/add_driver', methods=['GET', 'POST'])
def add_driver():
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO drivers (name, license_expiry)
            VALUES (%s, %s)
        """, (request.form['name'], request.form['license_expiry']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('drivers'))

    return render_template("add_driver.html")


# ---------------- TRIPS ----------------

@app.route('/create_trip', methods=['GET', 'POST'])
def create_trip():
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        vehicle_id = request.form['vehicle_id']
        driver_id = request.form['driver_id']
        cargo = int(request.form['cargo_weight'])

        cur.execute("SELECT max_capacity, status FROM vehicles WHERE vehicle_id=%s", (vehicle_id,))
        vehicle = cur.fetchone()

        if vehicle[1] != "Available":
            return "Vehicle Not Available"

        if cargo > vehicle[0]:
            return "Cargo exceeds capacity"

        cur.execute("SELECT license_expiry FROM drivers WHERE driver_id=%s", (driver_id,))
        expiry = cur.fetchone()[0]

        if expiry < datetime.today().date():
            return "License Expired"

        cur.execute("""
            INSERT INTO trips (vehicle_id, driver_id, cargo_weight)
            VALUES (%s, %s, %s)
        """, (vehicle_id, driver_id, cargo))

        cur.execute("UPDATE vehicles SET status='On Trip' WHERE vehicle_id=%s", (vehicle_id,))
        cur.execute("UPDATE drivers SET status='On Trip' WHERE driver_id=%s", (driver_id,))

        mysql.connection.commit()
        return redirect(url_for('admin_dashboard'))

    cur.execute("SELECT * FROM vehicles WHERE status='Available'")
    vehicles = cur.fetchall()
    cur.execute("SELECT * FROM drivers WHERE status='On Duty'")
    drivers = cur.fetchall()
    cur.close()

    return render_template("trips.html", vehicles=vehicles, drivers=drivers)


# ---------------- MAINTENANCE ----------------

@app.route('/maintenance', methods=['GET', 'POST'])
def maintenance():
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        vehicle_id = request.form['vehicle_id']
        cur.execute("""
            INSERT INTO maintenance_logs (vehicle_id, service_type, cost, date)
            VALUES (%s, %s, %s, %s)
        """, (vehicle_id, request.form['service_type'],
              request.form['cost'], request.form['date']))

        cur.execute("UPDATE vehicles SET status='In Shop' WHERE vehicle_id=%s", (vehicle_id,))
        mysql.connection.commit()
        return redirect(url_for('vehicles'))

    cur.execute("SELECT * FROM vehicles")
    vehicles = cur.fetchall()
    cur.close()

    return render_template("maintenance.html", vehicles=vehicles)


if __name__== '__main__':
    app.run(debug=True)
    from flask import Flask, render_template
import mysql.connector
from config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB

app = Flask(__name__)

# MySQL connection
db = mysql.connector.connect(
    host=MYSQL_HOST,
    user=MYSQL_USER,
    password=MYSQL_PASSWORD,
    database=MYSQL_DB
)

cursor = db.cursor()

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)
    @app.route("/testdb")
def testdb():
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()
    return str(tables)