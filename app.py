from flask import Flask, render_template, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
import smtplib

app = Flask(__name__)
app.secret_key = "smart_study_planner_secret_key"

app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///user.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# ---------------- MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(200), nullable=False, unique=True)
    password = db.Column(db.String(250), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task_name = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    deadline = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default="Pending")
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


with app.app_context():
    db.create_all()


# ---------------- HELPER ----------------

def is_logged_in():
    return 'user_id' in session


# ---------------- ROUTES ----------------

@app.route('/')
def home():
    if not is_logged_in():
        return render_template('index.html', tasks=[], today_tasks=[], total_tasks=0,
                               completed_tasks=0, pending_tasks=0, progress=0)

    tasks = Task.query.filter_by(user_id=session['user_id']).all()
    today_str = date.today().strftime("%Y-%m-%d")

    today_tasks = Task.query.filter_by(user_id=session['user_id'], deadline=today_str).all()

    total_tasks = len(tasks)
    completed_tasks = len([task for task in tasks if task.status == "Completed"])
    pending_tasks = len([task for task in tasks if task.status == "Pending"])

    progress = 0
    if total_tasks > 0:
        progress = int((completed_tasks / total_tasks) * 100)

    return render_template(
        'index.html',
        tasks=tasks,
        today_tasks=today_tasks,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        progress=progress
    )


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash("User already exists. Please login.")
            return redirect('/login')

        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful. Please login.")
        return redirect('/login')

    return render_template('register.html')


@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username, password=password).first()

        if user:
            session['user_id'] = user.id
            session['username'] = user.username
            flash("Login successful.")
            return redirect('/')

        flash("Invalid username or password.")
        return redirect('/login')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.")
    return redirect('/login')


@app.route('/addtask', methods=["POST"])
def addtask():
    if not is_logged_in():
        return redirect('/login')

    task_name = request.form['task_name']
    subject = request.form['subject']
    deadline = request.form['deadline']

    new_task = Task(
        task_name=task_name,
        subject=subject,
        deadline=deadline,
        status="Pending",
        user_id=session['user_id']
    )

    db.session.add(new_task)
    db.session.commit()
    flash("Task added successfully.")
    return redirect('/')


@app.route('/complete/<int:id>')
def complete(id):
    if not is_logged_in():
        return redirect('/login')

    task = Task.query.filter_by(id=id, user_id=session['user_id']).first_or_404()
    task.status = "Completed"
    db.session.commit()
    flash("Task marked as completed.")
    return redirect('/')


@app.route('/delete_task/<int:id>')
def delete_task(id):
    if not is_logged_in():
        return redirect('/login')

    task = Task.query.filter_by(id=id, user_id=session['user_id']).first_or_404()
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted successfully.")
    return redirect('/')


@app.route('/update_task/<int:id>', methods=["GET", "POST"])
def update_task(id):
    if not is_logged_in():
        return redirect('/login')

    task = Task.query.filter_by(id=id, user_id=session['user_id']).first_or_404()

    if request.method == 'POST':
        task.task_name = request.form['task_name']
        task.subject = request.form['subject']
        task.deadline = request.form['deadline']
        task.status = request.form['status']

        db.session.commit()
        flash("Task updated successfully.")
        return redirect('/')

    return render_template('update_task.html', task=task)


@app.route('/sendmail')
def sendmail():
    if not is_logged_in():
        return redirect('/login')

    try:
        sender_email = "muskanydv480@gmail.com"
        app_password = "qgvh wkss rnuf oosv"
        receiver_email = session['username']

        tasks = Task.query.filter_by(user_id=session['user_id'], status="Pending").all()

        if tasks:
            task_lines = "\n".join(
                [f"- {task.task_name} ({task.subject}) | Deadline: {task.deadline}" for task in tasks]
            )
        else:
            task_lines = "No pending tasks for today."

        message = f"""Subject: Smart Study Planner Reminder

Hello,
Here is your study reminder.

Pending Tasks:
{task_lines}

Stay focused and complete your study goals.
"""

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, receiver_email, message)
        server.quit()

        flash("Reminder email sent successfully.")
    except Exception as e:
        flash(f"Mail sending failed: {e}")

    return redirect('/')


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )