from flask import Flask, request, jsonify
from flask_cors import CORS # type: ignore
from flask_jwt_extended import create_access_token
from flask import Flask, render_template
from datetime import datetime, timedelta
#import sqlite3
import psycopg2

# CREATE FLASK APP
app = Flask(__name__)

# Enable CORS
CORS(app)

# Database connection
conn = psycopg2.connect(
     database="babytracker",
     user="postgres",
     password="password",
     host="localhost",
     port="5434"
 )
# conn = sqlite3.connect(
#     "babytracker.db",
#     check_same_thread=False
# )
#Sqlite DB Connection

cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS feedings (
   id SERIAL PRIMARY KEY,
    time TEXT
)
""")

conn.commit()

# -------------------------
# FEEDING ROUTES
# -------------------------

@app.route('/feedings', methods=['POST'])
def add_feeding():

    data = request.json

    cur = conn.cursor()
#SQLite uses VALUES(?) instead of VALUES(%s) 
    cur.execute(
        "INSERT INTO feedings (time) VALUES (%s)",
        (data['time'],)
    )

    conn.commit()

    return jsonify({
        "message": "feeding added"
    })


@app.route('/feedings', methods=['GET'])
def get_feedings():

    cur = conn.cursor()

    cur.execute(
        "SELECT id, time FROM feedings ORDER BY id"
    )

    rows = cur.fetchall()

    feedings = []

    for row in rows:

        feedings.append({
            "id": row[0],
            "time": row[1].strftime("%H:%M:%S")
        })

    return jsonify(feedings)


# -------------------------
# Login Route
# -------------------------

@app.route('/login', methods=['POST'])
def login():

    data = request.json

    cur = conn.cursor()

    cur.execute(
    "SELECT id FROM users WHERE email=%s AND password=%s",
    (data["email"],data["password"])
    )

    user = cur.fetchone()

    if user:
        token = create_access_token(identity=user[0])
        return jsonify({"token":token})

    return jsonify({"error":"Invalid login"}),401

# -------------------------
# Diapers ROUTE
# -------------------------

@app.route('/diapers', methods=['POST'])
def add_diaper():

    data = request.json

    cur = conn.cursor()

    cur.execute(
    "INSERT INTO diapers (type,time) VALUES (%s,%s)",
    (data["type"],data["time"])
    )

    conn.commit()

    return jsonify({"message":"diaper added"})

# -------------------------
# Error Handling
# -------------------------

@app.errorhandler(Exception)
def handle_uncaught_exception(e):
    # Log the full error traceback to your console or logging system
    app.logger.error(f'Unhandled Exception: {e}', exc_info=True)
    
    # Render a user-friendly error template (or return a JSON response)
    return render_template("500.html"), 500


# -------------------------
# AI PREDICTION ROUTE
# -------------------------

@app.route('/prediction', methods=['GET'])
def predict_next_feed():

    cur = conn.cursor()

    cur.execute(
        "SELECT time FROM feedings ORDER BY id"
    )

    rows = cur.fetchall()

    times = [
        datetime.strptime(
            str(r[0]),
            "%H:%M:%S"
        )
        for r in rows
    ]

    if len(times) < 2:

        return jsonify({
            "next_feed": "Not enough data"
        })

    intervals = []

    for i in range(1, len(times)):

        diff = times[i] - times[i - 1]

        intervals.append(diff)

    avg_interval = (
        sum(intervals, timedelta())
        / len(intervals)
    )

    next_feed = times[-1] + avg_interval

    return jsonify({
        "next_feed":
        next_feed.strftime("%H:%M")
    })


# -------------------------
# RUN SERVER
# -------------------------

if __name__ == '__main__':
    app.run(debug=True)