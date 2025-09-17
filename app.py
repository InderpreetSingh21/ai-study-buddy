from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from dotenv import load_dotenv
import os, json

# AI helper functions
from ai_provider import chat_with_ai, generate_flashcards, generate_quiz

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "supersecret")

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///studybuddy.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# ---------------- MODELS ----------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    date_registered = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)

class Flashcard(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, nullable=False)  # switched to Text for longer notes
    answer = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, nullable=False)
    options = db.Column(db.Text, nullable=False)  # stored as JSON
    correct = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

with app.app_context():
    db.create_all()

# ---------------- LOGIN MANAGER ----------------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- ROUTES ----------------
@app.get("/")
def home():
    return render_template("index.html")

@app.get("/chat")
@login_required
def chat_page():
    return render_template("chat.html")

@app.get("/flashcards")
@login_required
def flashcards_page():
    return render_template("flashcards.html")

@app.get("/quiz")
@login_required
def quiz_page():
    return render_template("quiz.html")

# ---------------- API: Chat ----------------
@app.post("/api/chat")
@login_required
def api_chat():
    data = request.get_json(force=True, silent=True)
    message = ""
    if isinstance(data, dict):
        message = data.get("message", "")
    else:
        message = str(data)

    reply = chat_with_ai(message)
    return jsonify({"reply": reply})

# ---------------- API: Flashcards ----------------
@app.post("/api/flashcards")
@login_required
def api_flashcards():
    try:
        data = request.get_json()
        notes = data.get("notes", "").strip()

        if not notes:
            return jsonify({"error": "No notes provided"}), 400

        # Call AI provider
        flashcards = generate_flashcards(notes)

        if not isinstance(flashcards, list):
            return jsonify({"error": "AI did not return valid flashcards"}), 500

        saved_cards = []
        for card in flashcards:
            if isinstance(card, dict) and "question" in card and "answer" in card:
                new_card = Flashcard(
                    question=card["question"],
                    answer=card["answer"],
                    user_id=current_user.id
                )
                db.session.add(new_card)
                saved_cards.append(card)

        db.session.commit()

        return jsonify({"flashcards": saved_cards})

    except Exception as e:
        print("❌ Error in /api/flashcards:", e)
        return jsonify({"error": str(e)}), 500

# ---------------- API: Quiz ----------------
@app.post("/api/quiz")
@login_required
def api_quiz():
    try:
        data = request.get_json()
        notes = data.get("notes", "").strip()

        if not notes:
            return jsonify({"error": "No notes provided"}), 400

        quiz = generate_quiz(notes)

        if not isinstance(quiz, list):
            return jsonify({"error": "AI did not return valid quiz"}), 500

        saved_quiz = []
        for q in quiz:
            if isinstance(q, dict) and "question" in q and "options" in q and "answer" in q:
                new_quiz = Quiz(
                    question=q["question"],
                    options=json.dumps(q["options"]),  # store options as JSON string
                    correct=q["answer"],
                    user_id=current_user.id
                )
                db.session.add(new_quiz)
                saved_quiz.append(q)

        db.session.commit()

        return jsonify({"quiz": saved_quiz})

    except Exception as e:
        print("❌ Error in /api/quiz:", e)
        return jsonify({"error": str(e)}), 500


# ---------------- AUTH ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if User.query.filter_by(username=username).first():
            flash("Username already exists", "danger")
            return redirect(url_for("register"))

        hashed_pw = generate_password_hash(password, method="pbkdf2:sha256")
        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            user.last_login = datetime.utcnow()
            db.session.commit()
            login_user(user)
            return redirect(url_for("home"))
        else:
            flash("Invalid username or password", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002, debug=True)
