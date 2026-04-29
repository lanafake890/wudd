from flask import Flask, request, jsonify, send_file
from datetime import datetime
import os
import json
import requests
from google.oauth2 import service_account
from google.auth.transport.requests import Request

app = Flask(__name__)

MSG_FILE = "messages.txt"
LIKE_FILE = "likes.txt"
USERS_FILE = "users.txt"   # ملف المستخدمين
TOKENS_FILE = "tokens.txt"

def save_token(token):
    token = token.strip()
    if not token:
        return

    try:
        with open(TOKENS_FILE, "r", encoding="utf-8") as f:
            if token in f.read():
                return
    except:
        pass

    with open(TOKENS_FILE, "a", encoding="utf-8") as f:
        f.write(token + "\n")

@app.route("/save_token", methods=["POST"])
def save_token_route():
    data = request.get_json(silent=True) or {}
    token = data.get("token", "")
    save_token(token)
    return jsonify({"status": "ok"})

def notify_all(title, body):
    try:
        with open("tokens.txt", "r", encoding="utf-8") as f:
            tokens = [t.strip() for t in f.readlines()]
    except:
        tokens = []

    for t in tokens:
        if t:
            send_notification(title, body, t)
            
# -----------------------------
# تحميل المستخدمين
# -----------------------------
def load_users():
    users = []
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            for line in f.readlines():
                line = line.strip()
                if "|||" in line:
                    user_id, username = line.split("|||")
                    users.append({"id": int(user_id), "username": username})
    except:
        pass
    return users

# -----------------------------
# إضافة مستخدم جديد
# -----------------------------
def add_user(username):
    username = username.strip()
    if not username:
        return False

    users = load_users()
    new_id = users[-1]["id"] + 1 if users else 1

    with open(USERS_FILE, "a", encoding="utf-8") as f:
        f.write(f"{new_id}|||{username}\n")

    return True

# -----------------------------
# حذف مستخدم حسب ID
# -----------------------------
def delete_user_by_id(uid):
    uid = str(uid)
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        with open(USERS_FILE, "w", encoding="utf-8") as f:
            for line in lines:
                if not line.startswith(uid + "|||"):
                    f.write(line)
    except:
        pass

# -----------------------------
# قراءة اللايكات
# -----------------------------
def load_likes():
    likes = {}
    try:
        with open(LIKE_FILE, "r", encoding="utf-8") as f:
            for line in f.readlines():
                line = line.strip()
                if "|||" in line:
                    msg_id, user = line.split("|||")
                    msg_id = int(msg_id)
                    if msg_id not in likes:
                        likes[msg_id] = []
                    likes[msg_id].append(user)
    except:
        pass
    return likes

# -----------------------------
# قراءة الرسائل
# -----------------------------
def load_messages():
    messages = []
    try:
        with open(MSG_FILE, "r", encoding="utf-8") as f:
            for line in f.readlines():
                line = line.strip()
                if "|||" in line:
                    msg_id, msg, time = line.split("|||")
                    messages.append({"id": int(msg_id), "text": msg, "time": time})
    except:
        pass
    return messages

# -----------------------------
# إضافة رسالة جديدة
# -----------------------------
def add_message(msg):
    msg = msg.strip()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    messages = load_messages()
    new_id = (messages[0]["id"] + 1) if messages else 1

    full = f"{new_id}|||{msg}|||{timestamp}"

    try:
        with open(MSG_FILE, "r", encoding="utf-8") as f:
            old = f.read()
    except:
        old = ""

    with open(MSG_FILE, "w", encoding="utf-8") as f:
        f.write(full + "\n" + old)

# -----------------------------
# تسجيل لايك
# -----------------------------
def add_like(msg_id, user):
    entry = f"{msg_id}|||{user}"

    try:
        with open(LIKE_FILE, "r", encoding="utf-8") as f:
            if entry in f.read():
                return
    except:
        pass

    with open(LIKE_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")

# -----------------------------
# حذف لايك
# -----------------------------
def remove_like(msg_id, user):
    entry = f"{msg_id}|||{user}"
    try:
        with open(LIKE_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
        with open(LIKE_FILE, "w", encoding="utf-8") as f:
            for line in lines:
                if line.strip() != entry:
                    f.write(line)
    except:
        pass

# -----------------------------
# الصفحة الرئيسية
# -----------------------------
@app.route("/")
def home():
    return send_file("panel.html")

# -----------------------------
# إضافة رسالة
# -----------------------------
@app.route("/set_message", methods=["POST"])
def set_message():
    data = request.get_json(silent=True) or {}
    msg = data.get("message", "").strip()

    if not msg:
        return jsonify({"status": "error"}), 400

    add_message(msg)

    # إرسال إشعار لكل المستخدمين
    notify_all("رسالة جديدة", msg)

    return jsonify({"status": "ok"})

# -----------------------------
# جلب الرسائل
# -----------------------------
@app.route("/get_messages", methods=["GET"])
def get_messages():
    messages = load_messages()
    likes = load_likes()

    for m in messages:
        msg_id = m["id"]
        m["likes"] = likes.get(msg_id, [])

    return jsonify({"messages": messages})

# -----------------------------
# إرسال إشعار FCM v1
# -----------------------------
def send_notification(title, body, token):
    try:
        # تحميل ملف الخدمة
        credentials = service_account.Credentials.from_service_account_file(
            "service-account.json",  # ← غيري الاسم حسب ملفك
            scopes=["https://www.googleapis.com/auth/firebase.messaging"]
        )

        credentials.refresh(Request())
        access_token = credentials.token

        project_id = credentials.project_id

        url = f"https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"

        message = {
            "message": {
                "token": token,
                "notification": {
                    "title": title,
                    "body": body
                }
            }
        }

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; UTF-8",
        }

        response = requests.post(url, headers=headers, json=message)
        return response.json()

    except Exception as e:
        return {"error": str(e)}

# -----------------------------
# ⭐ حذف رسالة
# -----------------------------
@app.route("/delete_message", methods=["POST"])
def delete_message():
    data = request.get_json(silent=True) or {}
    msg_id = str(data.get("id"))

    try:
        # حذف الرسالة من messages.txt
        with open(MSG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        with open(MSG_FILE, "w", encoding="utf-8") as f:
            for line in lines:
                if not line.startswith(msg_id + "|||"):
                    f.write(line)

        # حذف اللايكات المرتبطة بالرسالة
        with open(LIKE_FILE, "r", encoding="utf-8") as f:
            likes = f.readlines()

        with open(LIKE_FILE, "w", encoding="utf-8") as f:
            for line in likes:
                if not line.startswith(msg_id + "|||"):
                    f.write(line)

        return jsonify({"status": "ok"})
    except:
        return jsonify({"status": "error"})

# -----------------------------
# جلب المستخدمين
# -----------------------------
@app.route("/get_users", methods=["GET"])
def get_users():
    users = load_users()
    usernames = [u["username"] for u in users]
    return jsonify({"users": usernames})

# -----------------------------
# إضافة مستخدم من التطبيق
# -----------------------------
@app.route("/add_user", methods=["POST"])
def add_user_route():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    ok = add_user(username)
    return jsonify({"status": "ok" if ok else "empty"})

# -----------------------------
# حذف مستخدم
# -----------------------------
@app.route("/delete_user", methods=["POST"])
def delete_user():
    data = request.get_json(silent=True) or {}
    uid = data.get("id")
    delete_user_by_id(uid)
    return jsonify({"status": "ok"})

# -----------------------------
# التحقق من وجود المستخدم (للـ Logout)
# -----------------------------
@app.route("/check_user", methods=["POST"])
def check_user():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()

    users = load_users()
    usernames = [u["username"] for u in users]

    return jsonify({"exists": username in usernames})

# -----------------------------
# وضع لايك
# -----------------------------
@app.route("/like_message", methods=["POST"])
def like_message():
    data = request.get_json(silent=True) or {}
    msg_id = data.get("id")
    user = data.get("user")
    like = data.get("like")

    if msg_id is None or user is None:
        return jsonify({"status": "error"}), 400

    if like:
        add_like(msg_id, user)
    else:
        remove_like(msg_id, user)

    return jsonify({"status": "ok"})

# -----------------------------
# تشغيل السيرفر
# -----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)