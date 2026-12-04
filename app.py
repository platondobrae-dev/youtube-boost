import os
import sqlite3
from flask import Flask, request, jsonify, render_template_string, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

DB_PATH = os.environ.get(
    "DATABASE_PATH",
    os.path.join(os.path.dirname(__file__), "youtube_boost.db")
)


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE COLLATE NOCASE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            url TEXT NOT NULL,
            goal INTEGER NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    db.commit()
    db.close()


init_db()


PAGE = """
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>YouTube Boost</title>
<style>
*{box-sizing:border-box}
body{background:#101827;color:white;font-family:Arial;padding:20px}
main{max-width:600px;margin:auto}
.card{background:#1d2b40;padding:20px;border-radius:16px;margin:15px 0}
input,button{width:100%;padding:14px;margin:8px 0;border:0;border-radius:9px}
button{background:#ed3945;color:white;font-weight:bold;cursor:pointer}
.secondary{background:#354762}
.hidden{display:none}
.order{background:#263951;padding:12px;border-radius:10px;margin:10px 0;overflow-wrap:anywhere}
</style>
</head>
<body>
<main>
<h1>▶ YouTube Boost</h1>
<p>Твоя платформа продвижения каналов</p>

<div class="card" id="auth">
    <h2 id="authTitle">Регистрация</h2>
    <input id="username" placeholder="Придумай никнейм" maxlength="30">
    <input id="password" type="password" placeholder="Пароль (минимум 6 символов)">
    <button id="authButton" onclick="register()">Создать аккаунт</button>
    <button class="secondary" onclick="switchAuth()">У меня уже есть аккаунт</button>
    <p id="authMessage"></p>
</div>

<div id="profile" class="hidden">
    <div class="card">
        <h2>Мой профиль</h2>
        <p>Привет, <b id="myName"></b>!</p>
        <button class="secondary" onclick="logout()">Выйти из аккаунта</button>
    </div>

    <div class="card">
        <h2>Добавить канал</h2>
        <form id="orderForm">
            <input id="channelUrl" placeholder="Ссылка на YouTube" required>
            <input id="goal" type="number" min="1" max="100000" value="500" required>
            <button>Создать заявку</button>
        </form>
        <p id="orderMessage"></p>
    </div>

    <div class="card">
        <h2>Мои заявки</h2>
        <div id="ordersList"></div>
    </div>
</div>
</main>

<script>
let loginMode = false;

function switchAuth(){
    loginMode = !loginMode;
    document.getElementById('authTitle').textContent =
        loginMode ? 'Вход' : 'Регистрация';
    document.getElementById('authButton').textContent =
        loginMode ? 'Войти' : 'Создать аккаунт';
    document.querySelector('#auth .secondary').textContent =
        loginMode ? 'Создать новый аккаунт' : 'У меня уже есть аккаунт';
    document.getElementById('authMessage').textContent = '';
}

async function register(){
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;

    const response = await fetch(loginMode ? '/api/login' : '/api/register', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({username,password})
    });

    const data = await response.json();
    document.getElementById('authMessage').textContent = data.message;

    if(response.ok) loadProfile();
}

async function loadProfile(){
    const response = await fetch('/api/me');
    const data = await response.json();

    if(data.logged_in){
        document.getElementById('auth').classList.add('hidden');
        document.getElementById('profile').classList.remove('hidden');
        document.getElementById('myName').textContent = data.username;
        loadOrders();
    }else{
        document.getElementById('auth').classList.remove('hidden');
        document.getElementById('profile').classList.add('hidden');
    }
}

async function logout(){
    await fetch('/api/logout', {method:'POST'});
    document.getElementById('username').value = '';
    document.getElementById('password').value = '';
    loginMode = true;
    switchAuth();
    loadProfile();
}

async function loadOrders(){
    const response = await fetch('/api/orders');
    const orders = await response.json();
    const list = document.getElementById('ordersList');
    list.replaceChildren();

    if(!orders.length){
        list.textContent = 'Заявок пока нет';
        return;
    }

    orders.forEach(order => {
        const item = document.createElement('div');
        item.className = 'order';
        item.textContent = order.url + ' — цель ' + order.goal +
            ' — ' + order.status;
        list.appendChild(item);
    });
}

document.getElementById('orderForm').onsubmit = async function(e){
    e.preventDefault();

    const response = await fetch('/api/orders', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
            url:document.getElementById('channelUrl').value,
            goal:document.getElementById('goal').value
        })
    });

    const data = await response.json();
    document.getElementById('orderMessage').textContent = data.message;

    if(response.ok){
        this.reset();
        loadOrders();
    }
};

loadProfile();
</script>
</body>
</html>
"""


@app.get("/")
def home():
    return render_template_string(PAGE)


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if len(username) < 3 or len(username) > 30:
        return jsonify(message="Ник должен содержать от 3 до 30 символов"), 400

    if not username.replace("_", "").isalnum():
        return jsonify(message="В нике используй только буквы, цифры и _"), 400

    if len(password) < 6:
        return jsonify(message="Пароль должен быть не короче 6 символов"), 400

    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, generate_password_hash(password))
        )
        db.commit()
        session["user_id"] = cursor.lastrowid
        return jsonify(message="Аккаунт создан!")
    except sqlite3.IntegrityError:
        return jsonify(message="Такой ник уже занят"), 400
    finally:
        db.close()


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    db.close()

    if not user or not check_password_hash(user["password"], password):
        return jsonify(message="Неверный ник или пароль"), 401

    session["user_id"] = user["id"]
    return jsonify(message="Вход выполнен!")


@app.get("/api/me")
def me():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify(logged_in=False)

    db = get_db()
    user = db.execute(
        "SELECT username FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    db.close()

    if not user:
        session.clear()
        return jsonify(logged_in=False)

    return jsonify(logged_in=True, username=user["username"])


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(message="Вы вышли из аккаунта")


@app.get("/api/orders")
def get_orders():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify(message="Сначала войдите в аккаунт"), 401

    db = get_db()
    orders = db.execute(
        "SELECT url, goal, status FROM orders WHERE user_id = ? ORDER BY id DESC",
        (user_id,)
    ).fetchall()
    db.close()

    return jsonify([dict(order) for order in orders])


@app.post("/api/orders")
def create_order():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify(message="Сначала войдите в аккаунт"), 401

    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()

    try:
        goal = int(data.get("goal", 0))
    except (ValueError, TypeError):
        return jsonify(message="Неверная цель"), 400

    if "youtube.com/" not in url and "youtu.be/" not in url:
        return jsonify(message="Проверь ссылку"), 400

    if not 1 <= goal <= 100000:
        return jsonify(message="Цель от 1 до 100000"), 400

    db = get_db()
    db.execute(
        "INSERT INTO orders (user_id, url, goal, status) VALUES (?, ?, ?, ?)",
        (user_id, url, goal, "Ожидает")
    )
    db.commit()
    db.close()

    return jsonify(message="Заявка создана!"), 201


if __name__ == "__main__":
    app.run()
