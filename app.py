from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3
import os
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "roomrent123"

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

def get_db():
    conn = sqlite3.connect("room.db")
    conn.row_factory = sqlite3.Row 
    return conn

def init_db():
    con = get_db()
    con.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, mobile TEXT UNIQUE, password TEXT, role TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS rooms(id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, city TEXT, location TEXT, bhk TEXT, furnished TEXT, rent INTEGER, images TEXT)")
    con.commit()
    con.close()

init_db()

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        mobile = request.form["mobile"]
        password = request.form["password"]
        con = get_db()
        user = con.execute("SELECT * FROM users WHERE mobile=?", (mobile,)).fetchone()
        con.close()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["name"] = user["name"]
            return redirect("/owner_rooms" if user["role"] == "owner" else "/home")
    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        mobile = request.form["mobile"]
        password = generate_password_hash(request.form["password"])
        role = request.form["role"]
        try:
            con = get_db()
            con.execute("INSERT INTO users (name, mobile, password, role) VALUES(?,?,?,?)", (name, mobile, password, role))
            con.commit()
            con.close()
            return redirect("/")
        except: return "Mobile already exists!"
    return render_template("signup.html")

@app.route("/home")
def home():
    if "user_id" not in session: return redirect("/")
    con = get_db()
    rooms = con.execute("SELECT rooms.*, users.mobile FROM rooms JOIN users ON rooms.owner_id = users.id ORDER BY rooms.id DESC").fetchall()
    return render_template("home.html", rooms=rooms)

# --- NAYA SEARCH ROUTE ---
@app.route("/search", methods=["GET", "POST"])
def search():
    if "user_id" not in session: return redirect("/")
    rooms = []
    if request.method == "POST":
        bhk = request.form.get("bhk")
        max_rent = request.form.get("max_rent")
        con = get_db()
        rooms = con.execute("SELECT rooms.*, users.mobile FROM rooms JOIN users ON rooms.owner_id = users.id WHERE bhk=? AND rent <= ?", (bhk, max_rent)).fetchall()
        con.close()
    return render_template("search.html", rooms=rooms)

@app.route("/add_room", methods=["GET", "POST"])
def add_room():
    if session.get("role") != "owner": return redirect("/home")
    if request.method == "POST":
        files = request.files.getlist("images")
        image_names = [secure_filename(f.filename) for f in files if f.filename]
        for f, name in zip(files, image_names): f.save(os.path.join(app.config["UPLOAD_FOLDER"], name))
        con = get_db()
        con.execute("INSERT INTO rooms (owner_id, city, location, bhk, furnished, rent, images) VALUES(?,?,?,?,?,?,?)",
                    (session["user_id"], request.form["city"], request.form["location"], request.form["bhk"], request.form["furnished"], request.form["rent"], ",".join(image_names)))
        con.commit()
        return redirect("/owner_rooms")
    return render_template("add_room.html")

@app.route("/owner_rooms")
def owner_rooms():
    if "user_id" not in session: return redirect("/")
    con = get_db()
    rooms = con.execute("SELECT * FROM rooms WHERE owner_id=?", (session["user_id"],)).fetchall()
    return render_template("owner_rooms.html", rooms=rooms)

# --- DELETE ROUTE FIX ---
@app.route("/delete/<int:room_id>")
def delete_room(room_id):
    if session.get("role") != "owner": return redirect("/")
    con = get_db()
    con.execute("DELETE FROM rooms WHERE id=? AND owner_id=?", (room_id, session["user_id"]))
    con.commit()
    con.close()
    return redirect("/owner_rooms")

@app.route("/profile")
def profile():
    if "user_id" not in session: return redirect("/")
    return render_template("profile.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)