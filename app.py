from flask import Flask, render_template, request, jsonify
import json
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import threading

app = Flask(__name__)

DATA_FILE = "data.json"
CONFIG_FILE = "config.json"

# ── helpers ──────────────────────────────────────────────────────────────────

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"active_passes": [], "pass_history": [], "alert_timers": {}}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {
        "teacher_name": "Teacher",
        "teacher_email": "",
        "ap_email": "",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "smtp_user": "",
        "smtp_password": "",
        "current_quarter": "Q1",
        "alert_minutes": 10
    }

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)

def get_quarter_counts(history, quarter):
    counts = {}
    for rec in history:
        if rec.get("quarter") == quarter:
            name = rec["name"]
            counts[name] = counts.get(name, 0) + 1
    return counts

def send_alert_email(student_name, time_out, minutes_out, cfg):
    if not cfg.get("smtp_user") or not cfg.get("teacher_email"):
        print(f"[EMAIL SKIPPED] No SMTP config. Would alert: {student_name} out {minutes_out} min")
        return
    try:
        msg = MIMEMultipart()
        msg["From"] = cfg["smtp_user"]
        recipients = [cfg["teacher_email"]]
        if cfg.get("ap_email"):
            recipients.append(cfg["ap_email"])
        msg["To"] = ", ".join(recipients)
        msg["Subject"] = f"⚠️ Bathroom Pass Alert — {student_name}"
        body = f"""
Hello {cfg.get('teacher_name', 'Teacher')},

This is an automated alert from your Bathroom Pass system.

Student: {student_name}
Time Left: {time_out}
Time Out: {minutes_out} minutes and counting

Please verify the student's location.

— Bathroom Pass System
        """.strip()
        msg.attach(MIMEText(body, "plain"))
        with smtplib.SMTP(cfg["smtp_host"], cfg["smtp_port"]) as server:
            server.starttls()
            server.login(cfg["smtp_user"], cfg["smtp_password"])
            server.sendmail(cfg["smtp_user"], recipients, msg.as_string())
        print(f"[EMAIL SENT] Alert for {student_name}")
    except Exception as e:
        print(f"[EMAIL ERROR] {e}")

# ── routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/config", methods=["GET", "POST"])
def config():
    if request.method == "POST":
        cfg = request.json
        save_config(cfg)
        return jsonify({"ok": True})
    return jsonify(load_config())

@app.route("/api/checkout", methods=["POST"])
def checkout():
    data = load_data()
    cfg = load_config()
    body = request.json
    name = body.get("name", "").strip()
    if not name:
        return jsonify({"error": "Name required"}), 400

    # check not already out
    for p in data["active_passes"]:
        if p["name"].lower() == name.lower():
            return jsonify({"error": f"{name} is already checked out"}), 400

    now = datetime.now()
    pass_rec = {
        "id": int(now.timestamp() * 1000),
        "name": name,
        "time_out": now.isoformat(),
        "quarter": cfg.get("current_quarter", "Q1"),
        "alerted": False
    }
    data["active_passes"].append(pass_rec)
    save_data(data)

    # schedule alert
    alert_min = cfg.get("alert_minutes", 10)
    def _alert():
        d = load_data()
        still_out = any(p["id"] == pass_rec["id"] and not p.get("alerted") for p in d["active_passes"])
        if still_out:
            send_alert_email(name, now.strftime("%I:%M %p"), alert_min, cfg)
            for p in d["active_passes"]:
                if p["id"] == pass_rec["id"]:
                    p["alerted"] = True
            save_data(d)
    t = threading.Timer(alert_min * 60, _alert)
    t.daemon = True
    t.start()

    return jsonify({"ok": True, "pass": pass_rec})

@app.route("/api/checkin", methods=["POST"])
def checkin():
    data = load_data()
    body = request.json
    pass_id = body.get("id")
    now = datetime.now()

    target = next((p for p in data["active_passes"] if p["id"] == pass_id), None)
    if not target:
        return jsonify({"error": "Pass not found"}), 404

    time_out = datetime.fromisoformat(target["time_out"])
    duration_sec = (now - time_out).total_seconds()
    duration_min = round(duration_sec / 60, 1)

    history_rec = {**target, "time_in": now.isoformat(), "duration_min": duration_min}
    data["pass_history"].append(history_rec)
    data["active_passes"] = [p for p in data["active_passes"] if p["id"] != pass_id]
    save_data(data)
    return jsonify({"ok": True, "duration_min": duration_min})

@app.route("/api/status")
def status():
    data = load_data()
    cfg = load_config()
    now = datetime.now()
    active = []
    for p in data["active_passes"]:
        out = datetime.fromisoformat(p["time_out"])
        elapsed = (now - out).total_seconds()
        active.append({**p, "elapsed_sec": int(elapsed)})

    quarter = cfg.get("current_quarter", "Q1")
    counts = get_quarter_counts(data["pass_history"], quarter)

    return jsonify({
        "active": active,
        "history": list(reversed(data["pass_history"][-50:])),
        "quarter_counts": counts,
        "current_quarter": quarter,
        "alert_minutes": cfg.get("alert_minutes", 10)
    })

@app.route("/api/history/clear", methods=["POST"])
def clear_history():
    data = load_data()
    data["pass_history"] = []
    save_data(data)
    return jsonify({"ok": True})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n🚽  Bathroom Pass System running at http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
