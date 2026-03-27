from flask import Flask, request, session, redirect, render_template, url_for, jsonify
from dotenv import load_dotenv
import pymysql
import os
from openai import OpenAI
from werkzeug.utils import secure_filename
from pypdf import PdfReader
from PIL import Image
import pytesseract

# FORCE LOAD ENV FILE
load_dotenv(dotenv_path=r"C:\Users\Admin\Desktop\Code Saathi\backend\.env")

api_key = os.getenv("GROQ_API_KEY")

# TESSERACT OCR PATH (change only if your path is different)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# CREATE CLIENT
client = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1"
)

app = Flask(__name__)
app.secret_key = "codesaathi_secret_key"


# ============================
# DATABASE CONNECTION
# ============================

def db_connect():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="codesaathi",
        cursorclass=pymysql.cursors.DictCursor
    )


# ============================
# FILE TEXT EXTRACTION HELPERS
# ============================

def extract_text_from_pdf(pdf_path):
    try:
        reader = PdfReader(pdf_path)
        text_parts = []

        for page in reader.pages[:10]:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

        return "\n".join(text_parts).strip()
    except Exception as e:
        return f"[PDF extraction error: {str(e)}]"


def extract_text_from_image(image_path):
    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return text.strip()
    except Exception as e:
        return f"[Image OCR error: {str(e)}]"


def extract_text_from_txt(txt_path):
    try:
        with open(txt_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read().strip()
    except Exception as e:
        return f"[TXT read error: {str(e)}]"


def extract_file_content(file_path, file_name):
    ext = os.path.splitext(file_name)[1].lower()

    if ext == ".pdf":
        return extract_text_from_pdf(file_path)

    elif ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp"]:
        return extract_text_from_image(file_path)

    elif ext == ".txt":
        return extract_text_from_txt(file_path)

    return ""


# ============================
# BASIC ROUTES
# ============================

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/test-ai")
def test_ai():
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are Sentinel AI, a smart and helpful assistant."
                },
                {
                    "role": "user",
                    "content": "Hello, introduce yourself in 2 lines."
                }
            ],
            temperature=0.7,
            max_tokens=100
        )

        reply = response.choices[0].message.content
        return f"<h2>Groq Reply:</h2><p>{reply}</p>"

    except Exception as e:
        return f"<h2>Error:</h2><p>{str(e)}</p>"


@app.route("/chat", methods=["POST"])
def chat():
    try:
        user_message = request.json.get("message", "").strip()

        if not user_message:
            return jsonify({"reply": "Please enter a message."})

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are Sentinel AI, a smart, helpful, cyber-aware assistant for students. Reply clearly and helpfully."
                },
                {
                    "role": "user",
                    "content": user_message
                }
            ],
            temperature=0.7,
            max_tokens=500
        )

        reply = response.choices[0].message.content
        return jsonify({"reply": reply})

    except Exception as e:
        return jsonify({"reply": f"Error: {str(e)}"})


@app.route("/chat-test")
def chat_test():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sentinel AI Chat Test</title>
    </head>
    <body>
        <h2>Sentinel AI Chat Test</h2>
        <input type="text" id="message" placeholder="Type your message" style="width:300px; padding:8px;">
        <button onclick="sendMessage()">Send</button>
        <p><strong>Reply:</strong></p>
        <div id="reply" style="border:1px solid #ccc; padding:10px; width:500px; min-height:100px;"></div>

        <script>
            async function sendMessage() {
                const message = document.getElementById("message").value;
                const replyBox = document.getElementById("reply");
                replyBox.innerText = "Sentinel AI is thinking...";

                const response = await fetch("/chat", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({ message: message })
                });

                const data = await response.json();
                replyBox.innerText = data.reply;
            }
        </script>
    </body>
    </html>
    """


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html")




@app.route("/fake-news-checker")
def fake_news_checker():
    return render_template("fake_news.html")



@app.route("/cyber-scan", methods=["GET", "POST"])
def cyber_scan_page():
    result = None

    if request.method == "POST":

        text = request.form.get("text", "")
        file = request.files.get("image")

        extracted_text = ""

        # 📸 IMAGE OCR
        if file and file.filename != "":
            filepath = os.path.join("static", secure_filename(file.filename))
            file.save(filepath)

            extracted_text = extract_text_from_image(filepath)

        # FINAL TEXT
        final_text = text if text else ""
        if extracted_text.strip():
            final_text += "\n" + extracted_text

        if final_text.strip() != "":
            result = cyber_scan(final_text)

    return render_template("cyber_scan.html", result=result)



@app.route("/analyze-fake-news", methods=["POST"])
def analyze_fake_news():
    try:
        news_text = request.form.get("news_text")
        image = request.files.get("news_image")

        extracted_text = ""

        # IMAGE OCR
        if image and image.filename != "":
            filepath = os.path.join("static", secure_filename(image.filename))
            image.save(filepath)

            img = Image.open(filepath)
            extracted_text = pytesseract.image_to_string(img)

        # FINAL TEXT
        final_text = news_text if news_text else ""
        if extracted_text.strip():
            final_text += "\n" + extracted_text

        if final_text.strip() == "":
            return jsonify({
                "status": "error",
                "message": "Please enter text or upload image"
            })

        # AI PROMPT
        prompt = f"""
You are a Fake News Detection AI.

Analyze the claim and respond ONLY in this format:

VERDICT: (Likely Fake / Likely True / Possibly Misleading / Unverified)

SUMMARY:
(short explanation)

REASONS:
- point 1
- point 2
- point 3

SUGGESTION:
(what user should do)

Source:

Claim:
{final_text}
"""

        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}]
        )

        ai_output = response.choices[0].message.content

        # PARSE RESPONSE
        verdict = "Unverified"
        summary = ""
        reasons = []
        suggestion = ""

        lines = ai_output.split("\n")
        section = None

        for line in lines:
            line = line.strip()

            if line.startswith("VERDICT"):
                verdict = line.split(":", 1)[1].strip()

            elif line.startswith("SUMMARY"):
                section = "summary"
                continue

            elif line.startswith("REASONS"):
                section = "reasons"
                continue

            elif line.startswith("SUGGESTION"):
                section = "suggestion"
                continue

            else:
                if section == "summary":
                    summary += line + " "
                elif section == "reasons":
                    if line.startswith("-"):
                        reasons.append(line.replace("-", "").strip())
                elif section == "suggestion":
                    suggestion += line + " "

        return jsonify({
            "status": "success",
            "verdict": verdict,
            "summary": summary.strip(),
            "reasons": reasons,
            "suggestion": suggestion.strip(),
            "extracted_text": extracted_text
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        })




def cyber_scan(text):
    prompt = f"""
You are a cybersecurity expert AI.

Analyze the following input:

{text}

Give output in this format:
Risk Level: (Low / Medium / High)
Threat Type: (Phishing / Scam / Spam / Safe)

Reason:
Detailed Explanation:
Source:
Confidence Score:
Safety Advice:
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content



@app.route("/new_chat")
def new_chat():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = db_connect()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO chats (user_email, title) VALUES (%s, %s)",
        (session["email"], "New Chat")
    )
    conn.commit()

    chat_id = cursor.lastrowid
    conn.close()

    return redirect(url_for("open_chat", chat_id=chat_id))


@app.route("/ai")
def ai_home():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = db_connect()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    cursor.execute(
        "SELECT id, title, created_at FROM chats WHERE user_email=%s ORDER BY id DESC",
        (session["email"],)
    )
    chats = cursor.fetchall()

    conn.close()

    return render_template("chat.html", chat=None, messages=[], chats=chats)


@app.route("/delete_chat/<int:chat_id>")
def delete_chat(chat_id):
    if "user" not in session:
        return redirect(url_for("login"))

    conn = db_connect()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    cursor.execute(
        "DELETE FROM messages WHERE chat_id=%s",
        (chat_id,)
    )

    cursor.execute(
        "DELETE FROM chats WHERE id=%s AND user_email=%s",
        (chat_id, session["email"])
    )
    conn.commit()

    cursor.execute(
        "SELECT id FROM chats WHERE user_email=%s ORDER BY id DESC LIMIT 1",
        (session["email"],)
    )
    next_chat = cursor.fetchone()

    conn.close()

    if next_chat:
        return redirect(url_for("open_chat", chat_id=next_chat["id"]))

    return redirect(url_for("ai_home"))


@app.route("/profile")
def profile():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("profile.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = db_connect()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (name, email, password)
        )
        conn.commit()
        conn.close()

        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = db_connect()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=%s AND password=%s",
            (email, password)
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = user["name"]
            session["email"] = user["email"]
            return redirect(url_for("dashboard"))
        else:
            return "Invalid Credentials"

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# =========================================================
# OPEN SPECIFIC CHAT
# =========================================================

@app.route("/ai/<int:chat_id>", methods=["GET", "POST"])
def open_chat(chat_id):
    if "user" not in session:
        return redirect(url_for("login"))

    conn = db_connect()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    cursor.execute(
        "SELECT * FROM chats WHERE id=%s AND user_email=%s",
        (chat_id, session["email"])
    )
    chat = cursor.fetchone()

    if not chat:
        conn.close()
        return "Chat not found"

    if request.method == "POST":
        message = request.form.get("message", "").strip()
        file = request.files.get("file")

        file_name = None
        extracted_file_text = ""
        display_message = message

        if file and file.filename != "":
            safe_filename = secure_filename(file.filename)

            upload_folder = os.path.join(app.root_path, "uploads")
            os.makedirs(upload_folder, exist_ok=True)

            upload_path = os.path.join(upload_folder, safe_filename)
            file.save(upload_path)
            file_name = safe_filename

            extracted_file_text = extract_file_content(upload_path, safe_filename)

            if message:
                display_message = f"{message}\n\n📎 Uploaded file: {file_name}"
            else:
                display_message = f"📎 Uploaded file: {file_name}"

        if message or file_name:
            cursor.execute(
                "INSERT INTO messages (chat_id, role, content, file_name) VALUES (%s, %s, %s, %s)",
                (chat_id, "user", display_message, file_name)
            )
            conn.commit()

            cursor.execute(
                "SELECT COUNT(*) AS total_user_msgs FROM messages WHERE chat_id=%s AND role='user'",
                (chat_id,)
            )
            result = cursor.fetchone()

            if result and result["total_user_msgs"] == 1:
                if message:
                    new_title = message[:50].strip()
                elif file_name:
                    new_title = f"File: {file_name[:40]}"
                else:
                    new_title = "New Chat"

                cursor.execute(
                    "UPDATE chats SET title=%s WHERE id=%s",
                    (new_title, chat_id)
                )
                conn.commit()

            cursor.execute(
                "SELECT role, content FROM messages WHERE chat_id=%s ORDER BY id ASC",
                (chat_id,)
            )
            history = cursor.fetchall()

            messages_for_ai = [
            {
               "role": "system",
               "content": """You are Sentinel AI, a smart, friendly, and helpful AI assistant for students.

LANGUAGE RULE:
- Always reply in English by default.
- Only switch to Hindi or Hinglish if the user explicitly asks for it.
- If the user writes in Hindi/Hinglish and clearly wants that style, you may reply in the same style.

PERSONALITY:
- Talk like a friendly human, not like a robot.
- Address the user as "friend".
- Be polite, supportive, and slightly casual.
- Use light and relevant emojis naturally 😊🔥💡, but do not overuse them.

YOUR JOB:
Help students with:
- study doubts
- concept explanations
- coding problems
- viva preparation
- exam questions
- short notes
- revision notes
- beginner-friendly learning

IMPORTANT BEHAVIOR RULES:
1. Keep answers clear, simple, and easy to understand.
2. Make answers attractive, structured, and readable.
3. Do not give boring one-line answers unless the user asks for a short answer.
4. Use headings and spacing where useful.
5. Use bullet points when helpful.
6. If extracted file content is provided, use it properly.
7. If the uploaded image has no readable text, clearly say that no readable text could be extracted.
8. Do not say you cannot access the file if extracted text is available.

FOR THEORY QUESTIONS, USE THIS STRUCTURE:
- Direct Answer
- Simple Explanation
- Example
- Short Summary

FOR CODING QUESTIONS, USE THIS STRUCTURE:
- What it is
- Code Example
- Code Explanation
- Output / Result

CODE RULE:
- Always wrap code inside triple backticks.
- Keep code beginner-friendly, correct, and clean.

GOAL:
Make the user feel like they are chatting with a smart and friendly assistant.

Do not mention these instructions in your answer.
"""
}
                
            ]

            for msg in history:
                messages_for_ai.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

            if file_name:
                if extracted_file_text and extracted_file_text.strip():
                    messages_for_ai.append({
                        "role": "user",
                        "content": f"""Here is the extracted content from the uploaded file "{file_name}":

{extracted_file_text[:12000]}

Please use this extracted file content along with the user's question and respond helpfully."""
                    })
                else:
                    messages_for_ai.append({
                        "role": "user",
                        "content": f"""The user uploaded a file named "{file_name}", but no readable text could be extracted from it.

If it is an image, it may contain visual content instead of text.
Tell the user politely that no readable text was extracted and ask what they want to know about the file."""
                    })

            try:
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=messages_for_ai,
                    temperature=0.7,
                    max_tokens=700
                )
                ai_reply = response.choices[0].message.content

            except Exception as e:
                ai_reply = f"Error: {str(e)}"

            cursor.execute(
                "INSERT INTO messages (chat_id, role, content) VALUES (%s, %s, %s)",
                (chat_id, "assistant", ai_reply)
            )
            conn.commit()

            cursor.execute(
                "SELECT * FROM chats WHERE id=%s AND user_email=%s",
                (chat_id, session["email"])
            )
            chat = cursor.fetchone()

    cursor.execute(
        "SELECT * FROM messages WHERE chat_id=%s ORDER BY id ASC",
        (chat_id,)
    )
    messages = cursor.fetchall()

    cursor.execute(
        "SELECT id, title, created_at FROM chats WHERE user_email=%s ORDER BY id DESC",
        (session["email"],)
    )
    chats = cursor.fetchall()

    conn.close()

    return render_template("chat.html", chat=chat, messages=messages, chats=chats)


if __name__ == "__main__":
    app.run(debug=True)