import os, sqlite3
from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
DB = os.path.join(os.path.dirname(__file__), "smartbank.db")

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db: db.close()

def init_db():
    con = sqlite3.connect(DB)
    con.executescript('''
    PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id), number TEXT UNIQUE NOT NULL, balance INTEGER NOT NULL DEFAULT 0 CHECK(balance>=0));
    CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY, account_id INTEGER NOT NULL REFERENCES accounts(id), kind TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0), description TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    ''')
    con.commit(); con.close()

def auth(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if "uid" not in session: return redirect(url_for("login"))
        return fn(*a, **kw)
    return wrapper

def cents(raw):
    try:
        value = Decimal(raw.replace(",", "."))
        if not value.is_finite() or value <= 0:
            raise ValueError
        if value != value.quantize(Decimal("0.01")):
            raise ValueError("Use no máximo duas casas decimais.")
        return int(value * 100)
    except (InvalidOperation, ValueError, AttributeError, OverflowError):
        raise ValueError("Informe um valor válido maior que zero.")

def account():
    return get_db().execute("SELECT * FROM accounts WHERE user_id=?", (session["uid"],)).fetchone()

@app.route("/")
def home():
    return redirect(url_for("dashboard")) if "uid" in session else render_template("home.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower(); password=request.form.get("password","")
        if not name or not email or len(password)<8:
            flash("Preencha os campos. A senha precisa ter pelo menos 8 caracteres.", "error")
        else:
            db=get_db()
            try:
                cur=db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",(name,email,generate_password_hash(password)))
                uid=cur.lastrowid
                db.execute("INSERT INTO accounts(user_id,number) VALUES(?,?)",(uid,f"SB{uid:08d}"))
                db.commit(); session.clear(); session["uid"]=uid; session["name"]=name
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                db.rollback(); flash("Este e-mail já está cadastrado.", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=get_db().execute("SELECT * FROM users WHERE email=?",(request.form.get("email","").strip().lower(),)).fetchone()
        if u and check_password_hash(u["password_hash"],request.form.get("password","")):
            session.clear(); session["uid"]=u["id"]; session["name"]=u["name"]
            return redirect(url_for("dashboard"))
        flash("E-mail ou senha inválidos.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("home"))

@app.route("/dashboard")
@auth
def dashboard():
    a=account()
    tx=get_db().execute("SELECT * FROM transactions WHERE account_id=? ORDER BY id DESC LIMIT 10",(a["id"],)).fetchall()
    return render_template("dashboard.html", account=a, transactions=tx)

@app.route("/transaction/<kind>", methods=["POST"])
@auth
def transaction(kind):
    if kind not in ("deposit","withdrawal"): return redirect(url_for("dashboard"))
    db=get_db(); a=account()
    try:
        amount=cents(request.form.get("amount",""))
        if kind=="withdrawal" and a["balance"]<amount: raise ValueError("Saldo insuficiente.")
        delta=amount if kind=="deposit" else -amount
        db.execute("UPDATE accounts SET balance=balance+? WHERE id=?",(delta,a["id"]))
        db.execute("INSERT INTO transactions(account_id,kind,amount,description) VALUES(?,?,?,?)",(a["id"],kind,amount,"Depósito" if kind=="deposit" else "Levantamento"))
        db.commit(); flash("Operação realizada com sucesso.","success")
    except ValueError as e:
        db.rollback(); flash(str(e),"error")
    return redirect(url_for("dashboard"))

@app.route("/transfer", methods=["POST"])
@auth
def transfer():
    db=get_db(); src=account()
    try:
        amount=cents(request.form.get("amount","")); number=request.form.get("account_number","").strip()
        dst=db.execute("SELECT * FROM accounts WHERE number=?",(number,)).fetchone()
        if not dst: raise ValueError("Conta de destino não encontrada.")
        if dst["id"]==src["id"]: raise ValueError("Não pode transferir para a própria conta.")
        if src["balance"]<amount: raise ValueError("Saldo insuficiente.")
        db.execute("BEGIN")
        db.execute("UPDATE accounts SET balance=balance-? WHERE id=?",(amount,src["id"]))
        db.execute("UPDATE accounts SET balance=balance+? WHERE id=?",(amount,dst["id"]))
        db.execute("INSERT INTO transactions(account_id,kind,amount,description) VALUES(?,?,?,?)",(src["id"],"transfer_out",amount,f"Transferência enviada para {number}"))
        db.execute("INSERT INTO transactions(account_id,kind,amount,description) VALUES(?,?,?,?)",(dst["id"],"transfer_in",amount,f"Transferência recebida de {src['number']}"))
        db.commit(); flash("Transferência realizada.","success")
    except ValueError as e:
        db.rollback(); flash(str(e),"error")
    return redirect(url_for("dashboard"))

@app.route("/statement")
@auth
def statement():
    a=account()
    tx=get_db().execute("SELECT * FROM transactions WHERE account_id=? ORDER BY id DESC",(a["id"],)).fetchall()
    return render_template("statement.html",account=a,transactions=tx)

if __name__=="__main__":
    init_db()
    app.run(debug=True)
