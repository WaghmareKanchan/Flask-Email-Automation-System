# Flask-Email-Automation-System
Flask Email Automation System is a web-based application built with Flask that allows users to create email templates, upload recipient lists, and send personalized bulk emails easily. It’s designed for businesses and individuals to automate newsletters, announcements, and other mass email communications efficiently.
<br>

# Overview
<br>
This project is a Flask-based email automation system that allows registered users to:
<br>
Sign up and log in securely
<br>
Create and manage email templates
<br>
Upload Excel files containing recipient lists
<br>
Send personalized emails (with optional image attachments)
<br>
View the list of all sent emails
<br>

# Features
<br>
User signup and login (with password hashing using Bcrypt)
<br>
Create and save email templates with optional images
<br>
Upload Excel files containing recipient names and emails
<br>
Send personalized bulk emails through Gmail SMTP
<br>
Store sent email history in the database
<br>
Secure authentication using Flask-Login
<br>

# Key Highlights
<br>
User Authentication:
Secure sign-up and login system using Flask-Login and Flask-Bcrypt for password encryption.
<br>
Email Template Management:
Users can create, save, and reuse email templates with HTML formatting and optional image attachments.
<br>
Bulk Email Sending:
Upload an Excel file containing recipient names and email addresses to send personalized messages in bulk.
<br>
Gmail SMTP Integration:
Uses Flask-Mail and Gmail’s SMTP server for reliable email delivery. (Supports TLS encryption.)
<br>
Database Management:
Built with SQLAlchemy ORM and MySQL, storing users, templates, and sent email history securely.
<br>
Responsive UI:
User-friendly interface built with HTML templates (Jinja2) and Bootstrap styling.
<br>

# How It Works
<br>
User Registration & Login:
Users register with their name, email, and password. Secure authentication ensures that only logged-in users can access email features.
<br>
Template Creation:
Create new email templates by entering a title, subject, message body, and optional image.
<br>
Recipient Upload:
Upload an Excel sheet containing recipient Name and Email columns.
<br>
Email Sending:
Select a saved template, preview the recipient list, and send bulk emails — each personalized with the recipient’s name.
<br>
Email Tracking:
View previously sent emails with their subject, body, and recipients in the “Sent Emails” section.