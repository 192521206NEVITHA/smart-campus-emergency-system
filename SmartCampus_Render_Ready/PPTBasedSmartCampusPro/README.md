# Cloud-Based Smart Campus Emergency Communication and Response System

A Flask + SQLite prototype organized around the three modules in the supplied PPT:

1. **Module 1 – User Management:** registration, login, campus profile details, roles and admin user directory.
2. **Module 2 – Emergency Reporting:** incident form, emergency type, priority, building/location, optional browser GPS and IoT sensor reading simulation.
3. **Module 3 – Cloud-Based Emergency Communication and Response:** alert queue, response-team assignment, status updates, response notes, dashboard and incident history.

## Run in VS Code
1. Extract this ZIP.
2. Open the `PPTBasedSmartCampusPro` folder in VS Code.
3. Open Terminal → New Terminal.
4. Run `python -m venv .venv`
5. Activate it on Windows: `.venv\\Scripts\\activate`
6. Run `pip install -r requirements.txt`
7. Run `python app.py`
8. Open `http://127.0.0.1:5000` in your browser.

Demo admin login: `admin@campus.demo` / `admin123`

The app is a student project prototype. GPS requires browser permission and a secure context (localhost is supported). Sensor readings are simulated; no physical IoT sensors are connected. SMS/email/push are shown as planned channels but are not actually sent. Do not use this prototype for real emergency dispatch.

## Real SMS and Email notification setup (optional, requires external accounts)
The app now attempts to send a real SMS and email whenever a new emergency report is submitted, if configured. It cannot send these without your own provider credentials and recipient numbers/emails.

1. Copy `.env.example` to `.env` and fill the values. Never share your credentials or commit `.env`.
2. Install dependencies: `pip install -r requirements.txt`
3. Set environment variables before starting Flask. VS Code can load them using a Python environment extension, or you can set them in the terminal. Example PowerShell:
   - `$env:TWILIO_ACCOUNT_SID="your_sid"`
   - `$env:TWILIO_AUTH_TOKEN="your_token"`
   - `$env:TWILIO_FROM="+1xxx"`
   - `$env:SMS_TO="+91xxxxxxxxxx"`
   - `$env:SMTP_HOST="smtp.gmail.com"`
   - `$env:SMTP_PORT="587"`
   - `$env:SMTP_USER="youraddress@gmail.com"`
   - `$env:SMTP_PASSWORD="your Gmail app password"`
   - `$env:EMAIL_FROM="youraddress@gmail.com"`
   - `$env:EMAIL_TO="campussecurity@example.com"`
4. Run `python app.py` and submit a test report. The success message shows whether each channel sent or is missing configuration.

Twilio may require account verification, billing/credits, approved sender setup and recipient verification depending on account/region. For Gmail SMTP, use an app password where supported, not your normal account password. Test with consenting recipients. The app does not contact emergency services automatically and is not suitable for real-life emergency dispatch.


## UI corrections (Option A)
- The dashboard no longer displays the GPS incident map.
- The three project-module navigation items remain available.
- Module 1 opens the User Directory directly; its separate PPT-style overview page is removed from the navigation flow.
- Module 2 and Module 3 pages remain available.

## Deploy on Render
1. Extract the ZIP and open the `PPTBasedSmartCampusPro` folder.
2. Upload the project to a new GitHub repository (include `app.py`, `requirements.txt`, `templates/`, `static/`, and `render.yaml`).
3. In Render, choose **New + → Blueprint** and connect that GitHub repository.
4. Render reads `render.yaml`, installs requirements, and starts the Flask app with Gunicorn. Wait for deployment, then open the generated `https://...onrender.com` URL.
5. Sign in with the demo admin: `admin@campus.demo` / `admin123`.

**Important:** This prototype uses SQLite stored in the app folder. On Render's free web service, local files may be ephemeral and data can reset after redeploy/restart. For persistent user/report records, attach a supported persistent disk (paid service) or migrate SQLite to a managed PostgreSQL database. Change the demo admin password and configure a strong `SECRET_KEY` before public use. Never use this prototype for real emergency dispatch.
