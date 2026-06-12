from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from flask_login import (
    LoginManager,
    login_user,
    login_required,
    logout_user,
    current_user
)
import shutil
import os
from openpyxl import Workbook
from datetime import datetime
from flask import send_file
import io
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_file
)

from openpyxl import Workbook
import io
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from datetime import datetime

from models import (
    db,
    Admin,
    Customer,
    Payment
)

app = Flask(__name__)

app.secret_key = "finance_secret_key"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///finance.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return Admin.query.get(int(user_id))


@app.route("/")
def home():
    return redirect(url_for("login"))

# ==========================
# COMPANY SETTINGS
# ==========================

class CompanySettings(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    company_name = db.Column(
        db.String(200)
    )

    address = db.Column(
        db.String(500)
    )

    phone = db.Column(
        db.String(50)
    )
# ==========================
# LOGIN
# ==========================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        admin = Admin.query.filter_by(
            username=username
        ).first()

        if admin and check_password_hash(
            admin.password,
            password
        ):
            login_user(admin)

            return redirect(
                url_for("dashboard")
            )

        flash("Invalid Username or Password")

    return render_template(
        "login.html"
    )

#regisration route#
@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if request.method == "POST":

        username = request.form[
            "username"
        ]

        password = request.form[
            "password"
        ]

        existing = Admin.query.filter_by(
            username=username
        ).first()

        if existing:

            flash(
                "Username already exists"
            )

            return redirect(
                url_for("register")
            )

        admin = Admin(
    username=username,
    password=generate_password_hash(
        password
    )
)

        db.session.add(admin)

        db.session.commit()

        flash(
            "Account Created Successfully"
        )

        return redirect(
            url_for("login")
        )

    return render_template(
        "register.html"
    )
# ==========================
# DASHBOARD
# ==========================

# ==========================
# DASHBOARD
# ==========================

@app.route("/dashboard")
@login_required
def dashboard():

    customers = Customer.query.filter_by(
    user_id=current_user.id
).all()

    total_customers = len(customers)

    active_customers = len([
        c for c in customers
        if c.status == "Active"
    ])

    closed_customers = len([
        c for c in customers
        if c.status == "Closed"
    ])

    total_loan = sum(
        c.loan_amount
        for c in customers
    )

    total_paid = sum(
        c.total_paid
        for c in customers
    )

    total_balance = sum(
        c.remaining_balance
        for c in customers
    )

    today = datetime.now().strftime("%Y-%m-%d")

    current_month = datetime.now().strftime("%Y-%m")

    payments = Payment.query.filter_by(
    user_id=current_user.id
).all()

    today_collection = sum(
        p.amount
        for p in payments
        if p.payment_date == today
    )

    month_collection = sum(
        p.amount
        for p in payments
        if p.payment_date.startswith(
            current_month
        )
    )

    return render_template(
        "dashboard.html",
        customers=customers,
        total_customers=total_customers,
        active_customers=active_customers,
        closed_customers=closed_customers,
        total_loan=total_loan,
        total_paid=total_paid,
        total_balance=total_balance,
        today_collection=today_collection,
        month_collection=month_collection
    )
# # ==========================
# ADD CUSTOMER
# ==========================

@app.route(
    "/add_customer",
    methods=["POST"]
)
@login_required
def add_customer():

    loan_amount = float(
        request.form["loan_amount"]
    )

    customer = Customer(

        customer_id=request.form[
            "customer_id"
        ],

        name=request.form[
            "name"
        ],

        mobile=request.form[
            "mobile"
        ],

        loan_amount=loan_amount,

        daily_due=float(
            request.form["daily_due"]
        ),

        total_paid=0,

        remaining_balance=loan_amount,

        status="Active",

        start_date=request.form[
            "start_date"
        ],

        user_id=current_user.id

    )

    db.session.add(customer)

    db.session.commit()

    flash(
        "Customer Added Successfully"
    )

    return redirect(
        url_for("dashboard")
    )
# ==========================
# ADD PAYMENT
# ==========================

@app.route(
    "/add_payment",
    methods=["POST"]
)
@login_required
def add_payment():

    amount = float(
        request.form["amount"]
    )

    payment = Payment(

    customer_id=request.form[
        "customer_id"
    ],

    payment_date=request.form[
        "payment_date"
    ],

    amount=amount,

    user_id=current_user.id

)

    db.session.add(payment)

    customer = Customer.query.filter_by(
        customer_id=request.form[
            "customer_id"
        ]
    ).first()

    if customer:

        customer.total_paid += amount

        customer.remaining_balance = (
            customer.loan_amount -
            customer.total_paid
        )

        if customer.remaining_balance <= 0:

            customer.remaining_balance = 0

            customer.status = "Closed"

    db.session.commit()

    flash(
        "Payment Added Successfully"
    )

    return redirect(
        url_for("dashboard")
    )


# ==========================
# COLLECTION SHEET
# ==========================

@app.route("/collection_sheet")
@login_required
def collection_sheet():

    selected_month = request.args.get(
        "month",
        datetime.now().strftime("%Y-%m")
    )

    customers = Customer.query.filter_by(
    user_id=current_user.id
).all()

    payments = Payment.query.filter_by(
    user_id=current_user.id
).all()

    return render_template(
        "collection_sheet.html",
        customers=customers,
        payments=payments,
        selected_month=selected_month
    )
# ==========================

# DAILY REPORT

# ==========================

@app.route("/daily_report")
@login_required
def daily_report():

    selected_date = request.args.get(
        "date",
        datetime.now().strftime("%Y-%m-%d")
    )

    payments = Payment.query.filter_by(
    payment_date=selected_date,
    user_id=current_user.id
).all()
    total_collection = sum(
        payment.amount
        for payment in payments
    )

    return render_template(
        "daily_report.html",
        payments=payments,
        selected_date=selected_date,
        total_collection=total_collection
    )
# ==========================
# PENDING REPORT
# ==========================

@app.route("/pending_report")
@login_required
def pending_report():

    customers = Customer.query.filter(
        Customer.remaining_balance > 0,
        Customer.user_id == current_user.id
    ).all()

    total_pending = sum(
        customer.remaining_balance
        for customer in customers
    )

    return render_template(
        "pending_report.html",
        customers=customers,
        total_pending=total_pending
    )

    total_pending = sum(
        customer.remaining_balance
        for customer in customers
    )

    return render_template(
        "pending_report.html",
        customers=customers,
        total_pending=total_pending
    )
# ==========================
# EXPORT DAILY REPORT EXCEL
# ==========================

@app.route("/export_daily_report_excel/<date>")
@login_required
def export_daily_report_excel(date):

    payments = Payment.query.filter_by(
    payment_date=date,
    user_id=current_user.id
).all()

    wb = Workbook()

    ws = wb.active

    ws.title = "Daily Report"

    ws.append([
        "Date",
        "Customer ID",
        "Amount"
    ])

    for payment in payments:

        ws.append([
            payment.payment_date,
            payment.customer_id,
            payment.amount
        ])

    output = io.BytesIO()

    wb.save(output)

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name=f"Daily_Report_{date}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# ==========================
# EXPORT DAILY REPORT PDF
# ==========================

@app.route("/export_collection/<month>")
@login_required
def export_collection(month):

    wb = Workbook()

    ws = wb.active

    ws.title = "Collection Sheet"

    headers = [
        "ID",
        "Name",
        "Loan"
    ]

    for day in range(1, 32):
        headers.append(str(day))

    headers.extend([
        "Month Total",
        "Total Paid",
        "Balance",
        "Status"
    ])

    ws.append(headers)

    customers = Customer.query.filter_by(
        user_id=current_user.id
    ).all()

    for customer in customers:

        row = [
            customer.customer_id,
            customer.name,
            customer.loan_amount
        ]

        month_total = 0

        payments = Payment.query.filter_by(
            customer_id=customer.customer_id,
            user_id=current_user.id
        ).all()

        for day in range(1, 32):

            value = "-"

            for payment in payments:

                if payment.payment_date.startswith(month):

                    payment_day = int(
                        payment.payment_date.split("-")[2]
                    )

                    if payment_day == day:

                        value = payment.amount
                        month_total += payment.amount

            row.append(value)

        row.extend([
            month_total,
            customer.total_paid,
            customer.remaining_balance,
            customer.status
        ])

        ws.append(row)

    # ==========================
    # DAY TOTAL SUMMARY ROW
    # ==========================

    month_total_all = sum(
        payment.amount
        for payment in Payment.query.filter_by(
            user_id=current_user.id
        ).all()
        if payment.payment_date.startswith(month)
    )

    total_paid_all = sum(
        customer.total_paid
        for customer in customers
    )

    total_balance_all = sum(
        customer.remaining_balance
        for customer in customers
    )

    summary_row = [
        "DAY TOTAL",
        "",
        ""
    ]

    for day in range(1, 32):

        day_total = 0

        payments = Payment.query.filter_by(
            user_id=current_user.id
        ).all()

        for payment in payments:

            if payment.payment_date.startswith(month):

                payment_day = int(
                    payment.payment_date.split("-")[2]
                )

                if payment_day == day:

                    day_total += payment.amount

        summary_row.append(day_total)

    summary_row.extend([
        month_total_all,
        total_paid_all,
        total_balance_all,
        "-"
    ])

    ws.append(summary_row)

    output = io.BytesIO()

    wb.save(output)

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name=f"Monthly_Collection_{month}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# ==========================
# EXPORT MONTHLY COLLECTION PDF
# ==========================

@app.route("/export_collection_pdf/<month>")
@login_required
def export_collection_pdf(month):

    from reportlab.platypus import (
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer
    )

    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import landscape, A3

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A3)
    )

    styles = getSampleStyleSheet()

    elements = []

    elements.append(
        Paragraph(
            f"Monthly Collection Sheet - {month}",
            styles["Title"]
        )
    )

    elements.append(
        Spacer(1, 10)
    )

    headers = [
        "ID",
        "Name",
        "Loan"
    ]

    for day in range(1, 32):
        headers.append(str(day))

    headers.extend([
        "Month Total",
        "Total Paid",
        "Balance",
        "Status"
    ])

    data = [headers]

    customers = Customer.query.filter_by(
        user_id=current_user.id
    ).all()

    for customer in customers:

        row = [
            customer.customer_id,
            customer.name,
            customer.loan_amount
        ]

        month_total = 0

        payments = Payment.query.filter_by(
            customer_id=customer.customer_id,
            user_id=current_user.id
        ).all()

        for day in range(1, 32):

            value = "-"

            for payment in payments:

                if payment.payment_date.startswith(month):

                    payment_day = int(
                        payment.payment_date.split("-")[2]
                    )

                    if payment_day == day:

                        value = payment.amount
                        month_total += payment.amount

            row.append(value)

        row.extend([
            month_total,
            customer.total_paid,
            customer.remaining_balance,
            customer.status
        ])

        data.append(row)

    # DAY TOTAL ROW

    total_row = ["DAY TOTAL", "", ""]

    for day in range(1, 32):

        day_total = 0

        payments = Payment.query.filter_by(
            user_id=current_user.id
        ).all()

        for payment in payments:

            if payment.payment_date.startswith(month):

                payment_day = int(
                    payment.payment_date.split("-")[2]
                )

                if payment_day == day:

                    day_total += payment.amount

        total_row.append(day_total)

    month_total_all = sum(
        payment.amount
        for payment in Payment.query.filter_by(
            user_id=current_user.id
        ).all()
        if payment.payment_date.startswith(month)
    )

    total_paid_all = sum(
        customer.total_paid
        for customer in customers
    )

    total_balance_all = sum(
        customer.remaining_balance
        for customer in customers
    )

    total_row.extend([
        month_total_all,
        total_paid_all,
        total_balance_all,
        "-"
    ])

    data.append(total_row)

    table = Table(data)

    table.setStyle(
    TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.lightgrey),
        ('BACKGROUND',(0,-1),(-1,-1),colors.lightgreen),
        ('GRID',(0,0),(-1,-1),0.5,colors.black),
        ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
        ('FONTNAME',(0,-1),(-1,-1),'Helvetica-Bold'),
        ('ALIGN',(0,0),(-1,-1),'CENTER'),
        ('FONTSIZE',(0,0),(-1,-1),10),
    ])
)

    elements.append(table)

    doc.build(elements)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"Monthly_Collection_{month}.pdf",
        mimetype="application/pdf"
    )
# ==========================
# CUSTOMER LEDGER
# ==========================

@app.route("/customer_ledger")
@login_required
def customer_ledger():

    customers = Customer.query.filter_by(
    user_id=current_user.id
).all()

    return render_template(
        "customer_ledger.html",
        customers=customers
    )
# ==========================
# EXPORT CUSTOMER LEDGER
# ==========================

@app.route("/export_customers")
@login_required
def export_customers():

    wb = Workbook()

    ws = wb.active

    ws.title = "Customers"

    headers = [
        "Customer ID",
        "Name",
        "Mobile",
        "Loan Amount",
        "Daily Due",
        "Total Paid",
        "Balance",
        "Status"
    ]

    ws.append(headers)

    customers = Customer.query.all()

    for customer in customers:

        ws.append([

            customer.customer_id,
            customer.name,
            customer.mobile,
            customer.loan_amount,
            customer.daily_due,
            customer.total_paid,
            customer.remaining_balance,
            customer.status

        ])

    output = io.BytesIO()

    wb.save(output)

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="customer_ledger.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
# ==========================
# CUSTOMER DETAILS
# ==========================

@app.route("/customer/<customer_id>")
@login_required
def customer_details(customer_id):

    customer = Customer.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
).first_or_404()

    payments = Payment.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
).all()

    return render_template(
        "customer_details.html",
        customer=customer,
        payments=payments
    )
# ==========================
# EDIT PAYMENT
# ==========================

@app.route(
    "/edit_payment/<int:payment_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_payment(payment_id):

    payment = Payment.query.filter_by(
    id=payment_id,
    user_id=current_user.id
).first_or_404()

    customer = Customer.query.filter_by(
        customer_id=payment.customer_id
    ).first()

    if request.method == "POST":

        old_amount = payment.amount

        new_amount = float(
            request.form["amount"]
        )

        payment.payment_date = request.form[
            "payment_date"
        ]

        payment.amount = new_amount

        customer.total_paid = (
            customer.total_paid
            - old_amount
            + new_amount
        )

        customer.remaining_balance = (
            customer.loan_amount
            - customer.total_paid
        )

        if customer.remaining_balance <= 0:

            customer.remaining_balance = 0

            customer.status = "Closed"

        else:

            customer.status = "Active"

        db.session.commit()

        flash(
            "Payment Updated Successfully"
        )

        return redirect(
            url_for(
                "customer_details",
                customer_id=customer.customer_id
            )
        )

    return render_template(
        "edit_payment.html",
        payment=payment
    )
# ==========================
# DELETE PAYMENT
# ==========================

@app.route(
    "/delete_payment/<int:payment_id>"
)
@login_required
def delete_payment(payment_id):

    payment = Payment.query.filter_by(
    id=payment_id,
    user_id=current_user.id
).first_or_404()

    customer = Customer.query.filter_by(
        customer_id=payment.customer_id
    ).first()

    customer.total_paid -= payment.amount

    customer.remaining_balance = (
        customer.loan_amount
        - customer.total_paid
    )

    customer.status = "Active"

    db.session.delete(payment)

    db.session.commit()

    flash(
        "Payment Deleted Successfully"
    )

    return redirect(
        url_for(
            "customer_details",
            customer_id=customer.customer_id
        )
    )
# ==========================
# EXPORT SINGLE CUSTOMER
# ==========================

@app.route("/export_customer/<customer_id>")
@login_required
def export_customer(customer_id):

    customer = Customer.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
).first_or_404()

    payments = Payment.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
).all()

    wb = Workbook()

    ws = wb.active

    ws.title = "Customer Statement"

    ws.append(["Customer ID", customer.customer_id])
    ws.append(["Name", customer.name])
    ws.append(["Mobile", customer.mobile])
    ws.append(["Loan Amount", customer.loan_amount])
    ws.append(["Daily Due", customer.daily_due])
    ws.append(["Total Paid", customer.total_paid])
    ws.append(["Balance", customer.remaining_balance])
    ws.append(["Status", customer.status])

    ws.append([])
    ws.append(["Payment History"])
    ws.append(["Date", "Amount"])

    for payment in payments:

        ws.append([
            payment.payment_date,
            payment.amount
        ])

    output = io.BytesIO()

    wb.save(output)

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name=f"{customer.customer_id}_statement.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
# ==========================
# CUSTOMER STATEMENT PDF
# ==========================

@app.route(
    "/customer_statement_pdf/<customer_id>"
)
@login_required
def customer_statement_pdf(customer_id):
    customer = Customer.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
).first_or_404()
    payments = Payment.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
    ).all()

    import io

    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle
    )

    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(buffer)

    styles = getSampleStyleSheet()

    elements = []

    elements.append(
        Paragraph(
            "CUSTOMER STATEMENT",
            styles["Title"]
        )
    )

    elements.append(
        Spacer(1,12)
    )

    elements.append(
        Paragraph(
            f"Customer ID: {customer.customer_id}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"Name: {customer.name}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"Mobile: {customer.mobile}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"Loan Amount: RS-{customer.loan_amount}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"Total Paid: RS-{customer.total_paid}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"Balance: RS-{customer.remaining_balance}",
            styles["Normal"]
        )
    )

    elements.append(
        Spacer(1,15)
    )

    data = [
        [
            "No",
            "Date",
            "Amount"
        ]
    ]

    for index, payment in enumerate(
        payments,
        start=1
    ):

        data.append([
            index,
            payment.payment_date,
            f"RS-{payment.amount}"
        ])

    table = Table(data)

    table.setStyle(
        TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.lightgrey),
            ('GRID',(0,0),(-1,-1),1,colors.black),
            ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold')
        ])
    )

    elements.append(table)

    doc.build(elements)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=
        f"{customer.customer_id}_statement.pdf",
        mimetype="application/pdf"
    )
# ==========================
# EDIT CUSTOMER
# ==========================

@app.route(
    "/edit_customer/<customer_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_customer(customer_id):

    customer = Customer.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
).first_or_404()

    if request.method == "POST":

        customer.name = request.form["name"]

        customer.mobile = request.form["mobile"]

        customer.loan_amount = float(
            request.form["loan_amount"]
        )

        customer.daily_due = float(
            request.form["daily_due"]
        )

        customer.remaining_balance = (
            customer.loan_amount -
            customer.total_paid
        )

        db.session.commit()

        flash(
            "Customer Updated Successfully"
        )

        return redirect(
            url_for("customer_ledger")
        )

    return render_template(
        "edit_customer.html",
        customer=customer
    )

# ==========================
# DELETE CUSTOMER
# ==========================

@app.route("/delete_customer/<customer_id>")
@login_required
def delete_customer(customer_id):

    customer = Customer.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
).first()

    if customer:

        Payment.query.filter_by(
    customer_id=customer_id,
    user_id=current_user.id
).delete()

        db.session.delete(customer)

        db.session.commit()

        flash(
            "Customer Deleted Successfully"
        )

    return redirect(
        url_for("customer_ledger")
    )
# ==========================
# BACKUP DATABASE
# ==========================

@app.route("/backup_database")
@login_required
def backup_database():

    db_file = "instance/finance.db"

    if not os.path.exists(db_file):
        db_file = "finance.db"

    return send_file(
        db_file,
        as_attachment=True,
        download_name="finance_backup.db"
    )
# ==========================
# RESTORE DATABASE
# ==========================

@app.route("/restore_database", methods=["GET", "POST"])
@login_required
def restore_database():

    if request.method == "POST":

        backup_file = request.files.get("backup_file")

        if backup_file and backup_file.filename.endswith(".db"):

            db.session.remove()
            db.engine.dispose()

            db_path = os.path.join(
                app.instance_path,
                "finance.db"
            )

            os.makedirs(
                app.instance_path,
                exist_ok=True
            )

            backup_file.save(db_path)

            flash(
                "Database Restored Successfully"
            )

            return redirect(
                url_for("dashboard")
            )

        flash(
            "Please upload a valid .db file"
        )

    return render_template(
        "restore_database.html"
    )
# ==========================
# COMPANY SETTINGS
# ==========================

@app.route(
    "/company_settings",
    methods=["GET", "POST"]
)
@login_required
def company_settings():

    settings = CompanySettings.query.first()

    if not settings:

        settings = CompanySettings()

        db.session.add(settings)

        db.session.commit()

    if request.method == "POST":

        settings.company_name = request.form[
            "company_name"
        ]

        settings.address = request.form[
            "address"
        ]

        settings.phone = request.form[
            "phone"
        ]

        db.session.commit()

        flash(
            "Settings Saved Successfully"
        )

        return redirect(
            url_for("company_settings")
        )

    return render_template(
        "company_settings.html",
        settings=settings
    )
# ==========================
# LOGOUT
# ==========================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(
        url_for("login")
    )


# ==========================
# DATABASE INIT
# ==========================

with app.app_context():

    db.create_all()

    admin = Admin.query.filter_by(
        username="admin"
    ).first()

    if not admin:

        admin = Admin(
            username="admin",
            password=generate_password_hash(
                "admin123"
            )
        )

        db.session.add(admin)

        db.session.commit()

        print(
            "Default Admin Created"
        )


# ==========================
# RUN APP
# ==========================

if __name__ == "__main__":
    app.run(debug=True)
    