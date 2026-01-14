from flask import Flask, render_template_string, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "segredo"

DB = "estoque_lentes.db"

# ================== BANCO ==================
def conectar():
    return sqlite3.connect(DB)

def criar_banco():
    con = conectar()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS lentes (
        codigo TEXT PRIMARY KEY,
        marca TEXT,
        tipo TEXT,
        material TEXT,
        esf_od TEXT,
        esf_oe TEXT,
        cil_od TEXT,
        cil_oe TEXT,
        adicao TEXT,
        quantidade INTEGER,
        preco REAL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS movimentacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo TEXT,
        tipo TEXT,
        quantidade INTEGER,
        data TEXT
    )
    """)

    con.commit()
    con.close()

criar_banco()

# ================== LOGIN ==================
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["user"] == "alan" and request.form["senha"] == "123":
            session["logado"] = True
            return redirect("/dashboard")
    return render_template_string(TEMPLATE_LOGIN)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ================== DASHBOARD ==================
@app.route("/dashboard")
def dashboard():
    if not session.get("logado"):
        return redirect("/")
    con = conectar()
    cur = con.cursor()
    busca = request.args.get("busca","")
    if busca:
        cur.execute("SELECT * FROM lentes WHERE codigo LIKE ? OR marca LIKE ?", (f"%{busca}%", f"%{busca}%"))
    else:
        cur.execute("SELECT * FROM lentes")
    lentes = cur.fetchall()

    cur.execute("SELECT SUM(quantidade) FROM movimentacoes WHERE tipo='VENDA'")
    vendas = cur.fetchone()[0] or 0

    cur.execute("SELECT SUM(quantidade) FROM movimentacoes WHERE tipo='PERDA'")
    perdas = cur.fetchone()[0] or 0

    con.close()
    return render_template_string(TEMPLATE_DASHBOARD, lentes=lentes, vendas=vendas, perdas=perdas)

# ================== CADASTRO ==================
@app.route("/cadastrar", methods=["POST"])
def cadastrar():
    dados = request.form
    con = conectar()
    cur = con.cursor()
    cur.execute("""
    INSERT INTO lentes VALUES (?,?,?,?,?,?,?,?,?,?,?)
    """, (
        dados["codigo"], dados["marca"], dados["tipo"], dados["material"],
        dados["esf_od"], dados["esf_oe"], dados["cil_od"], dados["cil_oe"],
        dados["adicao"], int(dados["quantidade"]),
        float(dados["preco"].replace(",","."))
    ))
    con.commit()
    con.close()
    return redirect("/dashboard")

# ================== EDITAR ==================
@app.route("/editar/<codigo>", methods=["POST"])
def editar(codigo):
    dados = request.form
    con = conectar()
    cur = con.cursor()
    cur.execute("""
    UPDATE lentes SET marca=?, tipo=?, material=?, esf_od=?, esf_oe=?, cil_od=?, cil_oe=?, adicao=?, quantidade=?, preco=?
    WHERE codigo=?
    """, (
        dados["marca"], dados["tipo"], dados["material"],
        dados["esf_od"], dados["esf_oe"], dados["cil_od"], dados["cil_oe"],
        dados["adicao"], int(dados["quantidade"]),
        float(dados["preco"].replace(",",".")),
        codigo
    ))
    con.commit()
    con.close()
    return redirect("/dashboard")

# ================== VENDA / PERDA ==================
@app.route("/saida/<codigo>/<tipo>")
def saida(codigo, tipo):
    con = conectar()
    cur = con.cursor()
    cur.execute("UPDATE lentes SET quantidade = quantidade - 1 WHERE codigo=?", (codigo,))
    cur.execute("INSERT INTO movimentacoes (codigo,tipo,quantidade,data) VALUES (?,?,?,?)",
                (codigo, tipo, 1, datetime.now().strftime("%d/%m/%Y %H:%M")))
    con.commit()
    con.close()
    return redirect("/dashboard")

# ================== TEMPLATES ==================

TEMPLATE_LOGIN = """
<!DOCTYPE html>
<html>
<head>
<title>Login</title>
<style>
body { background:black; color:white; font-family:Arial; text-align:center; }
input, button { padding:10px; margin:5px; width:200px; }
</style>
</head>
<body>
<h2>Login</h2>
<form method="post">
<input name="user" placeholder="Usuário"><br>
<input type="password" name="senha" placeholder="Senha"><br>
<button>Entrar</button>
</form>
</body>
</html>
"""

TEMPLATE_DASHBOARD = """
<!DOCTYPE html>
<html>
<head>
<title>Estoque Lentes</title>
<style>
body { background:#0b0b0b; color:white; font-family:Arial; }
table { width:100%; border-collapse:collapse; }
th, td { border:1px solid #333; padding:6px; text-align:center; }
.low { background:#7a0000; }
input, select, button { background:#111; color:white; border:1px solid #444; padding:5px; }
</style>
</head>
<body>

<h2>Estoque de Lentes</h2>

<p>🔴 Vendas: {{vendas}} | ⚠️ Perdas: {{perdas}}</p>

<form>
<input name="busca" placeholder="Buscar código ou marca">
<button>Buscar</button>
<a href="/logout" style="color:red">Sair</a>
</form>

<h3>Cadastrar Lente</h3>
<form method="post" action="/cadastrar">
<input name="codigo" placeholder="Código" required>
<input name="marca" placeholder="Marca">
<select name="tipo">
<option>Visão Simples</option>
<option>Bifocal</option>
<option>Multifocal</option>
</select>
<select name="material">
<option>Resina</option>
<option>Policarbonato</option>
</select>
<input name="esf_od" placeholder="Esf OD">
<input name="esf_oe" placeholder="Esf OE">
<input name="cil_od" placeholder="Cil OD">
<input name="cil_oe" placeholder="Cil OE">
<input name="adicao" placeholder="Adição">
<input name="quantidade" type="number">
<input name="preco" placeholder="Preço">
<button>Cadastrar</button>
</form>

<h3>Lista</h3>
<table>
<tr>
<th>Código</th><th>Marca</th><th>Qtd</th><th>Preço</th><th>Ações</th>
</tr>
{% for l in lentes %}
<tr class="{{ 'low' if l[9] < 2 else '' }}">
<td>{{l[0]}}</td>
<td>{{l[1]}}</td>
<td>{{l[9]}}</td>
<td>R$ {{l[10]}}</td>
<td>
<a href="/saida/{{l[0]}}/VENDA">Venda</a> |
<a href="/saida/{{l[0]}}/PERDA">Perda</a>
</td>
</tr>
{% endfor %}
</table>

</body>
</html>
"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
