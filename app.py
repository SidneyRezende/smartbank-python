import os
import re
import sqlite3
from decimal import Decimal, InvalidOperation
from functools import wraps

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DEFAULT_DATABASE = os.path.join(BASE_DIR, "smartbank.db")
APP_ENV = os.environ.get("APP_ENV", "development").lower()
SECRET_KEY = os.environ.get("SECRET_KEY")

if APP_ENV == "production" and not SECRET_KEY:
    raise RuntimeError("Defina a variável SECRET_KEY antes de iniciar em produção.")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY or "dev-only-change-me",
    DATABASE=os.environ.get("SMARTBANK_DATABASE", DEFAULT_DATABASE),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(APP_ENV == "production"),
    PERMANENT_SESSION_LIFETIME=1800,
    MAX_CONTENT_LENGTH=1 * 1024 * 1024,
)

csrf = CSRFProtect(app)


def get_db():
    if "db" not in g:
        database_path = app.config["DATABASE"]
        os.makedirs(os.path.dirname(database_path) or ".", exist_ok=True)
        g.db = sqlite3.connect(database_path, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
        g.db.execute("PRAGMA busy_timeout=10000")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    database_path = app.config["DATABASE"]
    os.makedirs(os.path.dirname(database_path) or ".", exist_ok=True)
    with sqlite3.connect(database_path, timeout=10) as con:
        con.execute("PRAGMA foreign_keys=ON")
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY,
                user_id INTEGER UNIQUE NOT NULL REFERENCES users(id),
                number TEXT UNIQUE NOT NULL,
                balance INTEGER NOT NULL DEFAULT 0 CHECK(balance >= 0)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY,
                account_id INTEGER NOT NULL REFERENCES accounts(id),
                kind TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK(amount > 0),
                description TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_transactions_account_id_id
            ON transactions(account_id, id DESC);
            """
        )



_initialized_database_paths = set()


@app.before_request
def ensure_database_initialized():
    """Initialize each configured SQLite database once per worker process."""
    database_path = os.path.abspath(app.config["DATABASE"])
    if database_path not in _initialized_database_paths:
        init_db()
        _initialized_database_paths.add(database_path)


@app.route("/health")
def health():
    """Lightweight health endpoint for hosting platform checks."""
    get_db().execute("SELECT 1").fetchone()
    return jsonify(status="ok"), 200


def require_login(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "uid" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def money_to_cents(raw):
    """Converte BRL em centavos, aceitando 1234,56 e 1.234,56."""
    if not isinstance(raw, str):
        raise ValueError("Informe um valor válido maior que zero.")

    value_text = raw.strip().replace("R$", "").replace(" ", "")
    if not value_text:
        raise ValueError("Informe um valor válido maior que zero.")

    try:
        if "," in value_text:
            if value_text.count(",") != 1:
                raise ValueError
            integer_part, decimal_part = value_text.split(",", 1)
            if not decimal_part.isdigit() or len(decimal_part) not in (1, 2):
                raise ValueError
            groups = integer_part.split(".")
            if len(groups) > 1:
                if not (groups[0].isdigit() and 1 <= len(groups[0]) <= 3):
                    raise ValueError
                if any(not group.isdigit() or len(group) != 3 for group in groups[1:]):
                    raise ValueError
                integer_part = "".join(groups)
            elif not integer_part.isdigit():
                raise ValueError
            normalized = f"{integer_part}.{decimal_part}"
        else:
            if value_text.count(".") > 1:
                raise ValueError
            if not re.fullmatch(r"\d+(?:\.\d{1,2})?", value_text):
                raise ValueError
            normalized = value_text

        value = Decimal(normalized)
        if not value.is_finite() or value <= 0:
            raise ValueError
        cents = int(value * 100)
        if cents <= 0 or cents > 9_000_000_000_000_000:
            raise ValueError
        return cents
    except (InvalidOperation, ValueError, OverflowError):
        raise ValueError("Informe um valor válido maior que zero, com até duas casas decimais.") from None


def current_account():
    account_row = get_db().execute(
        "SELECT * FROM accounts WHERE user_id = ?", (session["uid"],)
    ).fetchone()
    if account_row is None:
        abort(404)
    return account_row


@app.route("/")
def home():
    if "uid" in session:
        return redirect(url_for("dashboard"))
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or len(name) > 100 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            flash("Informe um nome e um e-mail válidos.", "error")
        elif len(email) > 254 or len(password) < 8 or len(password) > 128:
            flash("Use um e-mail válido e uma senha de 8 a 128 caracteres.", "error")
        else:
            db = get_db()
            try:
                cursor = db.execute(
                    "INSERT INTO users(name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password)),
                )
                user_id = cursor.lastrowid
                db.execute(
                    "INSERT INTO accounts(user_id, number) VALUES (?, ?)",
                    (user_id, f"SB{user_id:08d}"),
                )
                db.commit()
                session.clear()
                session["uid"] = user_id
                session["name"] = name
                session.permanent = True
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                db.rollback()
                flash("Este e-mail já está cadastrado.", "error")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["uid"] = user["id"]
            session["name"] = user["name"]
            session.permanent = True
            return redirect(url_for("dashboard"))

        flash("E-mail ou senha inválidos.", "error")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@require_login
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/dashboard")
@require_login
def dashboard():
    account_row = current_account()
    transactions = get_db().execute(
        "SELECT * FROM transactions WHERE account_id = ? ORDER BY id DESC LIMIT 10",
        (account_row["id"],),
    ).fetchall()
    return render_template(
        "dashboard.html", account=account_row, transactions=transactions
    )


@app.route("/transaction/<kind>", methods=["POST"])
@require_login
def transaction(kind):
    if kind not in ("deposit", "withdrawal"):
        abort(404)

    db = get_db()
    try:
        amount = money_to_cents(request.form.get("amount", ""))
        db.execute("BEGIN IMMEDIATE")
        account_row = current_account()

        if kind == "deposit":
            db.execute(
                "UPDATE accounts SET balance = balance + ? WHERE id = ?",
                (amount, account_row["id"]),
            )
            description = "Depósito"
        else:
            result = db.execute(
                "UPDATE accounts SET balance = balance - ? "
                "WHERE id = ? AND balance >= ?",
                (amount, account_row["id"], amount),
            )
            if result.rowcount != 1:
                raise ValueError("Saldo insuficiente.")
            description = "Levantamento"

        db.execute(
            "INSERT INTO transactions(account_id, kind, amount, description) "
            "VALUES (?, ?, ?, ?)",
            (account_row["id"], kind, amount, description),
        )
        db.commit()
        flash("Operação realizada com sucesso.", "success")
    except ValueError as exc:
        db.rollback()
        flash(str(exc), "error")
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Falha ao processar operação bancária")
        flash("Não foi possível concluir a operação. Tente novamente.", "error")

    return redirect(url_for("dashboard"))


@app.route("/transfer", methods=["POST"])
@require_login
def transfer():
    db = get_db()
    try:
        amount = money_to_cents(request.form.get("amount", ""))
        destination_number = request.form.get("account_number", "").strip()
        if not destination_number:
            raise ValueError("Informe a conta de destino.")

        db.execute("BEGIN IMMEDIATE")
        source = current_account()
        destination = db.execute(
            "SELECT * FROM accounts WHERE number = ?", (destination_number,)
        ).fetchone()

        if destination is None:
            raise ValueError("Conta de destino não encontrada.")
        if destination["id"] == source["id"]:
            raise ValueError("Não pode transferir para a própria conta.")

        debit = db.execute(
            "UPDATE accounts SET balance = balance - ? "
            "WHERE id = ? AND balance >= ?",
            (amount, source["id"], amount),
        )
        if debit.rowcount != 1:
            raise ValueError("Saldo insuficiente.")

        db.execute(
            "UPDATE accounts SET balance = balance + ? WHERE id = ?",
            (amount, destination["id"]),
        )
        db.execute(
            "INSERT INTO transactions(account_id, kind, amount, description) "
            "VALUES (?, ?, ?, ?)",
            (
                source["id"], "transfer_out", amount,
                f"Transferência enviada para {destination_number}",
            ),
        )
        db.execute(
            "INSERT INTO transactions(account_id, kind, amount, description) "
            "VALUES (?, ?, ?, ?)",
            (
                destination["id"], "transfer_in", amount,
                f"Transferência recebida de {source['number']}",
            ),
        )
        db.commit()
        flash("Transferência realizada.", "success")
    except ValueError as exc:
        db.rollback()
        flash(str(exc), "error")
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("Falha ao processar transferência")
        flash("Não foi possível concluir a transferência. Tente novamente.", "error")

    return redirect(url_for("dashboard"))


@app.route("/statement")
@require_login
def statement():
    account_row = current_account()
    transactions = get_db().execute(
        "SELECT * FROM transactions WHERE account_id = ? ORDER BY id DESC",
        (account_row["id"],),
    ).fetchall()
    return render_template(
        "statement.html", account=account_row, transactions=transactions
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=(APP_ENV != "production"))
