from flask import Flask, render_template, request, redirect, session
from datetime import datetime, timezone, timedelta
from functools import wraps
import time

app = Flask(__name__)
app.secret_key = "atm_secret_key"

# ---------------- SESSION TIMEOUT (1 MINUTE) ----------------
app.permanent_session_lifetime = timedelta(minutes=1)

# ---------------- ACCOUNT DETAILS ----------------
IPPB_account = {
    "account_no": 52210084905,
    "last5": 84905,
    "account_holder": "Ponnuru Nithin",
    "ATM PIN": 2005,
    "balance": 5000,
    "Dollars": 10000,
    "otp": 1234
}

# ---------------- PIN ATTEMPTS TRACKING ----------------
MAX_ATTEMPTS = 3

# ---------------- IST TIME FUNCTION ----------------
def get_ist_time():
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    return now.strftime("%d-%m-%Y"), now.strftime("%H:%M:%S")

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    if session.get("blocked"):
        return render_template("login.html", error="Card Blocked. Contact Bank.")

    if request.method == "POST":
        pin = request.form["pin"]

        if len(pin) != 4 or not pin.isdigit():
            return render_template("login.html", error="PIN must be 4 digits")

        if int(pin) == IPPB_account["ATM PIN"]:
            session.permanent = True
            session["user"] = IPPB_account["account_holder"]
            session["attempts"] = 0
            return redirect("/transactiontype")
        else:
            session["attempts"] = session.get("attempts", 0) + 1

            if session["attempts"] >= MAX_ATTEMPTS:
                session["blocked"] = True
                return render_template("login.html",
                                       error="Card Blocked After 3 Wrong Attempts")

            return render_template("login.html",
                                   error=f"Invalid PIN. Attempts Left: {MAX_ATTEMPTS - session['attempts']}")

    return render_template("login.html")

# ---------------- TRANSACTION TYPE ----------------
@app.route("/transactiontype", methods=["GET", "POST"])
def transaction_type():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        choice = request.form["type"]

        if choice == "domestic":
            session["mode"] = "domestic"
            return redirect("/menu")

        elif choice == "international":
            session["mode"] = "international"
            return redirect("/international")

    return render_template("transactiontype.html")

# ---------------- DOMESTIC MENU ----------------
@app.route("/menu")
def menu():
    if "user" not in session or session.get("mode") != "domestic":
        return redirect("/")
    return render_template("menu.html")

# ---------------- INTERNATIONAL MENU ----------------
@app.route("/international")
def international():
    if "user" not in session or session.get("mode") != "international":
        return redirect("/")
    return render_template("international.html")

# ---------------- BALANCE ----------------
@app.route("/balance")
def balance():
    if "user" not in session:
        return redirect("/")

    date, time_now = get_ist_time()

    return render_template("receipt.html",
                           transaction="Balance Inquiry",
                           amount="",
                           balance=IPPB_account["balance"],
                           date=date,
                           time_now=time_now)

# ---------------- INTERNATIONAL BALANCE ----------------
@app.route("/intl_balance")
def intl_balance():
    if "user" not in session:
        return redirect("/")

    date, time_now = get_ist_time()

    return render_template("intl_balance.html",
                           balance=IPPB_account["Dollars"],
                           date=date,
                           time_now=time_now)

# ---------------- DOMESTIC WITHDRAW ----------------
@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        amount = int(request.form["amount"])

        if amount % 100 != 0:
            return render_template("withdraw.html",
                                   error="Enter amount in multiples of 100")

        if amount > IPPB_account["balance"]:
            return render_template("withdraw.html",
                                   error="Insufficient Balance")

        IPPB_account["balance"] -= amount

        date, time_now = get_ist_time()

        return render_template("receipt.html",
                               transaction="Cash Withdraw",
                               amount=amount,
                               balance=IPPB_account["balance"],
                               date=date,
                               time_now=time_now)

    return render_template("withdraw.html")

# ---------------- INTERNATIONAL WITHDRAW ----------------
@app.route("/intl_withdraw", methods=["GET", "POST"])
def intl_withdraw():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        dollars = int(request.form["amount"])

        if dollars > IPPB_account["Dollars"]:
            return render_template("intl_withdraw.html",
                                   error="Insufficient Dollars")

        exchange_rate = 90
        conversion_fee = dollars * 2
        gst = conversion_fee * 0.18
        platform_fee = 50

        total_charges = conversion_fee + gst + platform_fee
        indian_amount = dollars * exchange_rate - total_charges

        IPPB_account["Dollars"] -= dollars

        date, time_now = get_ist_time()

        return render_template("intl_receipt.html",
                               dollars=dollars,
                               indian_amount=indian_amount,
                               conversion_fee=conversion_fee,
                               gst=gst,
                               platform_fee=platform_fee,
                               remaining=IPPB_account["Dollars"],
                               date=date,
                               time_now=time_now)

    return render_template("intl_withdraw.html")

# ---------------- DEPOSIT ----------------
@app.route("/deposit", methods=["GET", "POST"])
def deposit():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        amount = int(request.form["amount"])
        IPPB_account["balance"] += amount

        date, time_now = get_ist_time()

        return render_template("receipt.html",
                               transaction="Cash Deposit",
                               amount=amount,
                               balance=IPPB_account["balance"],
                               date=date,
                               time_now=time_now)

    return render_template("deposit.html")

# ---------------- TRANSFER ----------------
@app.route("/transfer", methods=["GET", "POST"])
def transfer():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        amount = int(request.form["amount"])

        if amount > IPPB_account["balance"]:
            return render_template("transfer.html",
                                   error="Insufficient Balance")

        IPPB_account["balance"] -= amount

        date, time_now = get_ist_time()

        return render_template("receipt.html",
                               transaction="Money Transfer",
                               amount=amount,
                               balance=IPPB_account["balance"],
                               date=date,
                               time_now=time_now)

    return render_template("transfer.html")

# ---------------- PIN GENERATION ----------------
@app.route("/pingeneration", methods=["GET", "POST"])
def pingeneration():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        IPPB_account["ATM PIN"] = int(request.form["new_pin"])

        date, time_now = get_ist_time()

        return render_template("receipt.html",
                               transaction="PIN Generation",
                               balance=IPPB_account["balance"],
                               date=date,
                               time_now=time_now)

    return render_template("pingeneration.html")

# ---------------- PIN CHANGE ----------------
@app.route("/pinchange", methods=["GET", "POST"])
def pinchange():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        IPPB_account["ATM PIN"] = int(request.form["new_pin"])

        date, time_now = get_ist_time()

        return render_template("receipt.html",
                               transaction="PIN Change",
                               balance=IPPB_account["balance"],
                               date=date,
                               time_now=time_now)

    return render_template("pinchange.html")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
