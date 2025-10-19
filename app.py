from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from openai import OpenAI
from dotenv import load_dotenv
import os
from werkzeug.security import generate_password_hash, check_password_hash

# ---------------- Load environment variables ----------------
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ---------------- Flask app setup ----------------
app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///scripts.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# ---------------- Database Models ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    scripts = db.relationship("ScriptHistory", backref="user", lazy=True)

class ScriptHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    mode = db.Column(db.String(20))
    input_text = db.Column(db.Text)
    output_text = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))

# ---------------- Authentication Routes ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            return redirect(url_for("home"))
        return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")

@app.route("/register", methods=["POST"])
def register_user():
    username = request.form["username"]
    password = generate_password_hash(request.form["password"])
    if User.query.filter_by(username=username).first():
        return render_template("login.html", error="Username already exists")
    
    user = User(username=username, password=password)
    db.session.add(user)
    db.session.commit()
    
    # Pass registered=True so JS shows login form
    return render_template("login.html", registered=True)

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("login"))

# ---------------- Page Routes ----------------
@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("index.html")

@app.route("/script")
def script_page():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("script.html")

@app.route("/dialogue")
def dialogue_page():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("dialogue.html")

@app.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect(url_for("login"))
    history = ScriptHistory.query.filter_by(user_id=session["user_id"]).all()
    return render_template("profile.html", history=history)

# ---------------- AI Generate & Edit Routes ----------------
@app.route("/generate", methods=["POST"])
def generate_output():
    data = request.get_json()
    mode = data.get("mode")
    text = data.get("text")

    if not text:
        return jsonify({"error": "Please enter some text"}), 400

    if mode == "script":
        prompt = f"""
You are an expert movie scriptwriter.
Based on the idea below, write a structured movie script with:
1. Title
2. Genre
3. Logline
4. Main Characters
5. Scene-by-scene breakdown (5 scenes max)
6. One sample dialogue scene.

Idea: {text}
"""
    elif mode == "dialogue":
        prompt = f"""
You are a professional screenplay formatter.
Convert the following raw text into a properly formatted movie script dialogue.
Add appropriate scene headers, character names in uppercase, and realistic punctuation.
Maintain original meaning and tone.

Raw dialogue: {text}
"""
    else:
        return jsonify({"error": "Invalid mode"}), 400

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
        )
        result = response.choices[0].message.content

        # Save to DB
        history = ScriptHistory(
            mode=mode,
            input_text=text,
            output_text=result,
            user_id=session["user_id"]
        )
        db.session.add(history)
        db.session.commit()

        return jsonify({"output": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/edit_ai", methods=["POST"])
def edit_ai():
    data = request.get_json()
    original = data.get("original")
    instruction = data.get("instruction")

    if not instruction:
        return jsonify({"error": "Please provide an instruction"}), 400

    prompt = f"""
You are an expert movie script editor.
Original script: {original}
Instruction: {instruction}

Edit and rewrite the script accordingly with proper screenplay formatting.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
        )
        edited = response.choices[0].message.content
        return jsonify({"output": edited})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ---------------- Main ----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
