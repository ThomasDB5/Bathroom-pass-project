# 🚽 Bathroom Pass System

A Python Flask web app for classroom bathroom pass tracking.

## Features
- Check students out with name + timestamp
- Live timer per student (turns amber at 80%, red at 100% of limit)
- Auto email alert to teacher + AP if student exceeds time limit
- Check-in records duration
- Full pass history log with color-coded durations
- Per-quarter pass count stats per student
- Fully configurable (time limit, emails, SMTP)

## Setup

1. **Install dependencies**
```bash
pip install flask
```

2. **Run the app**
```bash
python app.py
```

3. **Open your browser to** `http://localhost:5000`

4. **Configure settings** via the ⚙️ Settings tab:
   - Set teacher name, quarter, and alert time limit
   - Add teacher + AP email addresses
   - Configure SMTP (Gmail: use an App Password)

## Email Setup (Gmail)
1. Enable 2-Factor Auth on your Google account
2. Go to: Google Account → Security → App Passwords
3. Generate a password for "Mail"
4. Use that password in the SMTP Password field
5. SMTP Host: `smtp.gmail.com`, Port: `587`

## Data
All data is saved to `data.json` and `config.json` in the same folder.
These persist across restarts.

## Quarters
Change the current quarter in Settings. Stats tab shows pass counts
per student filtered by quarter.
