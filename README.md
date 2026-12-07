# SmartBank Python

A demonstrative banking web application built with **Python**, **Flask**, **SQLite**, HTML and CSS.

SmartBank Python is an educational full-stack project that simulates common banking operations. It was created to practise backend development, authentication, data persistence, transaction handling and responsive web interfaces.

> **Educational project only.** This software is not a real bank, payment service or financial institution. Do not use real money, real banking credentials or sensitive personal information.

## Features

- User registration and login
- Password hashing
- Automatic account creation
- Account balance overview
- Deposits and withdrawals
- Transfers between registered accounts
- Transaction statement / history
- SQLite persistence
- Brazilian Real (BRL) amount validation using integer cents
- Responsive HTML/CSS interface

## Technology stack

- Python 3.12+
- Flask 3.x
- SQLite
- HTML5
- CSS3
- Jinja templates

## Project structure

```text
smartbank-python/
├── app.py
├── requirements.txt
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── register.html
│   ├── login.html
│   ├── dashboard.html
│   └── statement.html
├── static/
│   └── style.css
└── tests/
    └── test_money.py
```

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/SidneyRezende/smartbank-python.git
cd smartbank-python
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script activation, invoke the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Start the development server

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## Security and production status

This repository is an educational prototype and has **not** been audited or prepared for production. Before any public deployment, it requires, at minimum:

- CSRF protection for state-changing forms
- Secure secret management and production session-cookie settings
- Authentication rate limiting and abuse protection
- Database transaction and concurrency review
- Input validation and authorization review
- Automated integration and security tests
- A production WSGI server, HTTPS and secure deployment configuration

The Flask development server and development secret settings must not be used in production.

## Testing

The project includes a focused test module for monetary input validation. Run the tests with:

```bash
python -m unittest discover -s tests -v
```

Only tests actually executed in a given environment should be described as passing. Feature walkthroughs in a local browser are manual checks and are not a substitute for automated integration or security testing.

## Author

**Sidney Rezende**  
GitHub: [@SidneyRezende](https://github.com/SidneyRezende)

## License

No license has been added yet. All rights are reserved unless a license is explicitly added to this repository.
