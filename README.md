# SmartBank Python

A demonstrative banking web application built with **Python**, **Flask**, **SQLite**, HTML and CSS.

SmartBank Python is an educational full-stack project that simulates common banking operations. It demonstrates backend development, authentication, persistent data, transaction handling and a responsive web interface.

> **Educational project only.** This software is not a real bank, payment service or financial institution. Do not use real money, real banking credentials or sensitive personal information.

## Features

- User registration and login with password hashing
- Automatic account creation
- Account balance overview
- Deposits, withdrawals and transfers between registered accounts
- Transaction statement / history
- SQLite persistence and transaction records
- Brazilian Real input validation, including thousands separators
- CSRF protection for state-changing forms
- Safer session cookie defaults and production secret-key requirement
- Atomic database updates for withdrawals and transfers

## Technology stack

- Python 3.12+
- Flask 3.x
- Flask-WTF (CSRF protection)
- SQLite
- HTML5, CSS3 and Jinja

## Project structure

```text
smartbank-python/
├── app.py
├── requirements.txt
├── templates/
├── static/
└── tests/
```

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/SidneyRezende/smartbank-python.git
cd smartbank-python
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script activation, run the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Start the development server

```bash
python app.py
```

Open http://127.0.0.1:5000.

## Configuration

For local development, the application uses a development-only fallback secret. Before deployment, set:

- `APP_ENV=production`
- `SECRET_KEY` to a long, random secret value
- `SMARTBANK_DATABASE` to a database file path (for local SQLite use)

In production, the application refuses to start when `SECRET_KEY` is missing. Production cookies are configured as HTTP-only, SameSite=Lax and Secure.

## Security and production status

This is an educational prototype and has **not** been audited or prepared for production. Remaining work includes authentication rate limiting, deployment hardening, monitoring, backup strategy, security review and broader integration tests. Use a production WSGI server and HTTPS for any deployment; never expose Flask's development server.

## Tests

Run the unit tests with:

```bash
python -m unittest discover -s tests -v
```

The suite includes monetary input unit tests and integration tests for registration, deposits, withdrawals, insufficient balance, transfers between two accounts, self-transfer rejection and CSRF enforcement. GitHub Actions runs the test suite on pushes to the main and feature branches and on pull requests.

## Author

**Sidney Rezende**  
GitHub: [@SidneyRezende](https://github.com/SidneyRezende)

## License

No license has been added. All rights reserved unless a license is explicitly added to this repository.
