from flask import Flask, request, render_template, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required, current_user
)
from flask_bcrypt import Bcrypt
import os
import re
import pandas as pd
from io import BytesIO
from werkzeug.utils import secure_filename
from mimetypes import guess_type


# -------------------- App Configuration --------------------
app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = "defaultsecret"
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+mysqlconnector://root:yourpassword@localhost/email'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB limit

# Hardcoded Gmail Credentials (Only for local testing)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'your_gmail@gmail.com'
app.config['MAIL_PASSWORD'] = 'your_app_passowrd'  # App password, not Gmail login password
app.config['MAIL_DEFAULT_SENDER'] = app.config['MAIL_USERNAME']

mail = Mail(app)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


# -------------------- Database Models --------------------
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), default='user')


class EmailTemplate(db.Model):
    __tablename__ = 'email_template'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    image_filename = db.Column(db.String(200))


class SentEmail(db.Model):
    __tablename__ = 'sent_email'

    id = db.Column(db.Integer, primary_key=True)
    recipient_name = db.Column(db.String(100), nullable=False)
    recipient_email = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey('email_template.id'))


# -------------------- Login Manager --------------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# -------------------- Routes --------------------
@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')


# -------------------- User Authentication --------------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        # Password validation
        if password != confirm_password:
            flash("Passwords do not match")
            return redirect(url_for('signup'))

        if (not re.search(r'[A-Z]', password) or
            not re.search(r'[a-z]', password) or
            not re.search(r'[!@#$%^&*(),.?\":{}|<>]', password) or
            len(password) < 8):
            flash("Password must contain at least 1 uppercase, 1 lowercase, 1 special character, and be 8+ characters long")
            return redirect(url_for('signup'))

        # Check existing user
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered')
            return redirect(url_for('signup'))

        # Create user
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        new_user = User(email=email, password=hashed_password, name=name)
        db.session.add(new_user)
        db.session.commit()
        flash('Account created successfully! Please log in.')
        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()
        if user and bcrypt.check_password_hash(user.password, request.form['password']):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials")

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# -------------------- Email Template --------------------
@app.route('/create-template', methods=['GET', 'POST'])
@login_required
def create_template():
    if request.method == 'POST':
        title = request.form.get('title')
        subject = request.form.get('subject')
        body = request.form.get('body')
        image = request.files.get('image')

        if not title or not subject or not body:
            flash("All fields are required")
            return redirect(url_for('create_template'))

        # Save image if uploaded
        image_filename = None
        if image and image.filename:
            filename = secure_filename(image.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image.save(image_path)
            image_filename = filename

        # Save template
        template = EmailTemplate(title=title, subject=subject, body=body, image_filename=image_filename)
        db.session.add(template)
        db.session.commit()
        flash("Template created successfully")
        return redirect(url_for('send_email_page'))

    return render_template('create_template.html')


# -------------------- Send Email --------------------
@app.route('/send-email', methods=['GET', 'POST'])
@login_required
def send_email_page():
    message = None
    recipients_raw = ""

    if request.method == 'POST':
        template_id = request.form.get('template_id')
        template = db.session.get(EmailTemplate, template_id)

        if not template:
            return render_template('send_email.html', templates=EmailTemplate.query.all(), message="Template not found")

        file = request.files.get('file')

        # If Excel uploaded
        if file and file.filename.endswith(('.xls', '.xlsx')):
            try:
                df = pd.read_excel(BytesIO(file.read()))
                if 'Name' not in df.columns or 'Email' not in df.columns:
                    message = "Excel must have 'Name' and 'Email' columns"
                else:
                    recipients_raw = '\n'.join(f"{row['Name']} <{row['Email']}>" for _, row in df.iterrows())
                    return render_template('send_email.html', templates=EmailTemplate.query.all(), recipients=recipients_raw)
            except Exception as e:
                message = f"Error reading Excel file: {e}"

        # If sending manually
        elif request.form.get('recipients') and request.form.get('send') == 'yes':
            recipients_raw = request.form.get('recipients')
            pattern = r'(.*?)<(.+?)>'
            matches = re.findall(pattern, recipients_raw)

            if not matches:
                return render_template('send_email.html', templates=EmailTemplate.query.all(), message="Invalid input format.", recipients=recipients_raw)

            email_pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
            sent_count = 0
            invalid_emails = []

            with mail.connect() as conn:
                for name, email in matches:
                    name, email = name.strip(), email.strip()

                    if not re.match(email_pattern, email):
                        invalid_emails.append(f"{name} <{email}>")
                        continue

                    email_body = f"Hi {name},<br>{template.body.replace('\n', '<br>')}"

                    msg = Message(
                        subject=template.subject,
                        recipients=[email],
                        sender=app.config['MAIL_USERNAME']
                    )
                    msg.html = email_body

                    # Attach image if exists
                    if template.image_filename:
                        try:
                            image_path = os.path.join(app.config['UPLOAD_FOLDER'], template.image_filename)
                            with open(image_path, 'rb') as img_file:
                                img_data = img_file.read()
                                mime_type, _ = guess_type(image_path)
                                mime_type = mime_type or 'application/octet-stream'
                                msg.attach(template.image_filename, mime_type, img_data)
                        except Exception as e:
                            print(f"Image attach failed: {e}")

                    conn.send(msg)

                    # Save sent email
                    sent_email = SentEmail(
                        recipient_name=name,
                        recipient_email=email,
                        subject=template.subject,
                        body=email_body,
                        template_id=template.id
                    )
                    db.session.add(sent_email)
                    sent_count += 1

                db.session.commit()

            message = f"{sent_count} emails sent successfully!"
            if invalid_emails:
                message += "<br><strong>Invalid emails:</strong><br>" + "<br>".join(invalid_emails)

    return render_template('send_email.html', templates=EmailTemplate.query.all(), message=message, recipients=recipients_raw)


# -------------------- Sent Emails --------------------
@app.route('/sent-emails')
@login_required
def view_sent_emails():
    emails = SentEmail.query.all()
    return render_template('sent_emails.html', emails=emails)


# -------------------- Run App --------------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
