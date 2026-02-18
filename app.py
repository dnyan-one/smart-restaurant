from flask import Flask, render_template, request, redirect, session
import sqlite3
import pandas as pd
from sklearn.linear_model import LinearRegression

app = Flask(__name__)
app.secret_key = "secretkey"

# ---------------- DATABASE ----------------

def init_db():
    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users(
                    id INTEGER PRIMARY KEY,
                    username TEXT,
                    password TEXT,
                    role TEXT)""")

    c.execute("""CREATE TABLE IF NOT EXISTS menu(
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    price REAL,
                    stock INTEGER)""")

    c.execute("""CREATE TABLE IF NOT EXISTS orders(
                    id INTEGER PRIMARY KEY,
                    item TEXT,
                    price REAL,
                    payment TEXT)""")

    # Default users
    c.execute("INSERT OR IGNORE INTO users VALUES (1,'admin','admin123','admin')")
    c.execute("INSERT OR IGNORE INTO users VALUES (2,'staff','staff123','staff')")

    conn.commit()
    conn.close()

init_db()

# ---------------- LOGIN ----------------

@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("restaurant.db")
        c = conn.cursor()
        c.execute("SELECT role FROM users WHERE username=? AND password=?",
                  (username,password))
        user = c.fetchone()
        conn.close()

        if user:
            session["user"] = username
            session["role"] = user[0]
            return redirect("/admin" if user[0]=="admin" else "/staff")
        else:
            return "Invalid Credentials"

    return render_template("login.html")

# ---------------- ADMIN PANEL ----------------

@app.route("/admin", methods=["GET","POST"])
def admin():
    if session.get("role") != "admin":
        return redirect("/")

    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        price = request.form["price"]
        stock = request.form["stock"]
        c.execute("INSERT INTO menu (name,price,stock) VALUES (?,?,?)",
                  (name,price,stock))
        conn.commit()

    c.execute("SELECT * FROM menu")
    menu = c.fetchall()
    conn.close()

    return render_template("admin.html", menu=menu)

# ---------------- STAFF PANEL ----------------

@app.route("/staff")
def staff():
    if session.get("role") != "staff":
        return redirect("/")

    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()
    c.execute("SELECT * FROM menu WHERE stock > 0")
    menu = c.fetchall()
    conn.close()

    return render_template("staff.html", menu=menu)

# ---------------- PLACE ORDER ----------------

@app.route("/order/<int:id>", methods=["POST"])
def order(id):
    payment = request.form["payment"]

    conn = sqlite3.connect("restaurant.db")
    c = conn.cursor()

    c.execute("SELECT name,price,stock FROM menu WHERE id=?", (id,))
    item = c.fetchone()

    if item and item[2] > 0:
        c.execute("INSERT INTO orders (item,price,payment) VALUES (?,?,?)",
                  (item[0],item[1],payment))
        c.execute("UPDATE menu SET stock=stock-1 WHERE id=?", (id,))
        conn.commit()

    conn.close()
    return redirect("/staff")

# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
def dashboard():
    if session.get("role") != "admin":
        return redirect("/")

    conn = sqlite3.connect("restaurant.db")
    df = pd.read_sql_query("SELECT * FROM orders", conn)

    total_sales = df["price"].sum() if not df.empty else 0
    total_orders = len(df)
    best_item = df["item"].value_counts().idxmax() if not df.empty else "None"

    prediction = 0
    if len(df) > 1:
        df["index"] = range(1,len(df)+1)
        X = df[["index"]]
        y = df["price"]
        model = LinearRegression()
        model.fit(X,y)
        prediction = model.predict([[len(df)+1]])[0]

    conn.close()

    return render_template("dashboard.html",
                           total_sales=total_sales,
                           total_orders=total_orders,
                           best_item=best_item,
                           prediction=round(prediction,2))

# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
