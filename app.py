
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)
orders = []

PAGE = """
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>YouTube Boost</title>
<style>
body{background:#101827;color:white;font-family:Arial;padding:20px}
main{max-width:600px;margin:auto}
.card{background:#1d2b40;padding:20px;border-radius:16px;margin:15px 0}
input,button{width:100%;box-sizing:border-box;padding:14px;margin:8px 0;border:0;border-radius:9px}
button{background:#ed3945;color:white;font-weight:bold}
</style></head>
<body><main>
<h1>▶ YouTube Boost</h1>
<p>Твоя платформа продвижения каналов</p>
<div class="card">
<h2>Добавить канал</h2>
<form id="f">
<input id="url" placeholder="Ссылка на YouTube" required>
<input id="goal" type="number" min="1" max="100000" value="500">
<button>Создать заявку</button>
</form><p id="msg"></p></div>
<div class="card"><h2>Мои заявки</h2><div id="list"></div></div>
</main>
<script>
async function load(){
let r=await fetch('/api/orders'),d=await r.json();
document.getElementById('list').innerHTML=d.map(x=>
'<p>'+x.url+' — цель '+x.goal+' — '+x.status+'</p>').join('')||'Заявок пока нет';
}
document.getElementById('f').onsubmit=async e=>{
e.preventDefault();
let r=await fetch('/api/orders',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:url.value,goal:goal.value})});
let d=await r.json();msg.textContent=d.message;load();
};
load();
</script></body></html>
"""

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.get("/api/orders")
def get_orders():
    return jsonify(orders)

@app.post("/api/orders")
def create_order():
    data=request.get_json()
    url=data.get("url","")
    try:
        goal=int(data.get("goal",0))
    except (ValueError,TypeError):
        return jsonify(message="Неверная цель"),400
    if "youtube.com/" not in url and "youtu.be/" not in url:
        return jsonify(message="Проверь ссылку"),400
    if not 1<=goal<=100000:
        return jsonify(message="Цель от 1 до 100000"),400
    orders.append({"url":url,"goal":goal,"status":"Ожидает"})
    return jsonify(message="Заявка создана"),201
