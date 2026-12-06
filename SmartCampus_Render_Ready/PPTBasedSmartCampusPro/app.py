from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3, os, datetime

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'demo-only-change-this-key')
DB = os.path.join(os.path.dirname(__file__), 'campus.db')

TEAMS = ['Campus Security', 'Medical Team', 'Fire Response', 'Maintenance']
TYPES = ['Fire', 'Medical', 'Security', 'Natural Disaster', 'Accident', 'Other']


def send_emergency_notifications(report_id, reporter, emergency_type, location, description, priority, latitude, longitude):
    """Send real SMS/email when provider credentials and recipients are configured."""
    message = (f"CAMPUS EMERGENCY #{report_id}\\nType: {emergency_type}\\nPriority: {priority}\\n"
               f"Location: {location}\\nReported by: {reporter}\\nDetails: {description}")
    if latitude and longitude:
        message += f"\\nMap: https://maps.google.com/?q={latitude},{longitude}"

    results = []
    # Real SMS via Twilio (needs account credentials, verified sender and recipient).
    sid = os.environ.get('TWILIO_ACCOUNT_SID')
    token = os.environ.get('TWILIO_AUTH_TOKEN')
    from_phone = os.environ.get('TWILIO_FROM')
    to_phones = [x.strip() for x in os.environ.get('SMS_TO', '').split(',') if x.strip()]
    if sid and token and from_phone and to_phones:
        try:
            from twilio.rest import Client
            client = Client(sid, token)
            for phone in to_phones:
                client.messages.create(body=message, from_=from_phone, to=phone)
            results.append(f"SMS sent to {len(to_phones)} configured recipient(s)")
        except Exception as exc:
            app.logger.exception("SMS notification failed")
            results.append("SMS failed: " + str(exc))
    else:
        results.append("SMS not configured (Twilio credentials/sender/SMS_TO missing)")

    # Real email via SMTP.
    smtp_host = os.environ.get('SMTP_HOST')
    smtp_port = int(os.environ.get('SMTP_PORT', '587'))
    smtp_user = os.environ.get('SMTP_USER')
    smtp_pass = os.environ.get('SMTP_PASSWORD')
    email_from = os.environ.get('EMAIL_FROM') or smtp_user
    email_to = [x.strip() for x in os.environ.get('EMAIL_TO', '').split(',') if x.strip()]
    if smtp_host and smtp_user and smtp_pass and email_from and email_to:
        try:
            import smtplib
            from email.message import EmailMessage
            mail = EmailMessage()
            mail['Subject'] = f"Campus Emergency #{report_id}: {emergency_type} ({priority})"
            mail['From'] = email_from
            mail['To'] = ', '.join(email_to)
            mail.set_content(message)
            with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(mail)
            results.append(f"Email sent to {len(email_to)} configured recipient(s)")
        except Exception as exc:
            app.logger.exception("Email notification failed")
            results.append("Email failed: " + str(exc))
    else:
        results.append("Email not configured (SMTP settings/EMAIL_TO missing)")
    return results


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE,
            college_id TEXT, department TEXT, role TEXT, emergency_contact TEXT,
            password TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS reports(
            id INTEGER PRIMARY KEY AUTOINCREMENT, reporter TEXT, emergency_type TEXT,
            location TEXT, description TEXT, priority TEXT, status TEXT DEFAULT 'Active',
            latitude REAL, longitude REAL, created_at TEXT, team TEXT DEFAULT '', response_notes TEXT DEFAULT '')''')
        c.execute('''CREATE TABLE IF NOT EXISTS sensor_events(
            id INTEGER PRIMARY KEY AUTOINCREMENT, sensor TEXT, value REAL, unit TEXT,
            location TEXT, status TEXT, created_at TEXT)''')
        if c.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0:
            c.execute('INSERT INTO users(name,email,college_id,department,role,emergency_contact,password) VALUES(?,?,?,?,?,?,?)',
                      ('Demo Administrator','admin@campus.demo','ADMIN-001','Administration','Admin','', 'admin123'))
        if c.execute('SELECT COUNT(*) FROM reports').fetchone()[0] == 0:
            now=datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
            examples=[('Demo Student','Fire','Main Block','Smoke alarm triggered; demo record.','High','Active',13.0827,80.2707),
                      ('Demo Staff','Medical','Hostel A','Medical support requested; demo record.','Medium','Responding',13.0840,80.2715),
                      ('Demo Student','Security','Library','Security assistance requested; demo record.','Low','Resolved',13.0819,80.2698)]
            for row in examples:
                c.execute('INSERT INTO reports(reporter,emergency_type,location,description,priority,status,latitude,longitude,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(*row,now))

init_db()

@app.context_processor
def inject_globals():
    return {'current_user': session.get('user'), 'teams': TEAMS, 'types': TYPES}


@app.route('/')
def index():
    return redirect(url_for('dashboard') if session.get('user') else url_for('login'))


@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        with db() as c: user=c.execute('SELECT * FROM users WHERE email=? AND password=?',(email,password)).fetchone()
        if user:
            session['user']={'name':user['name'],'email':user['email'],'role':user['role']}
            flash('Welcome back, '+user['name']+'!','success'); return redirect(url_for('dashboard'))
        flash('Email or password not recognized. Try the demo admin credentials.','danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear(); return redirect(url_for('login'))

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        fields=[request.form.get(x,'').strip() for x in ['name','email','college_id','department','role','emergency_contact','password']]
        if not all(fields): flash('Please complete all fields.','warning')
        else:
            try:
                with db() as c: c.execute('INSERT INTO users(name,email,college_id,department,role,emergency_contact,password) VALUES(?,?,?,?,?,?,?)',fields)
                flash('Registration completed. You can now sign in.','success'); return redirect(url_for('login'))
            except sqlite3.IntegrityError: flash('This email is already registered.','danger')
    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    if not session.get('user'): return redirect(url_for('login'))
    with db() as c:
        total=c.execute('SELECT COUNT(*) FROM reports').fetchone()[0]
        active=c.execute("SELECT COUNT(*) FROM reports WHERE status!='Resolved'").fetchone()[0]
        resolved=c.execute("SELECT COUNT(*) FROM reports WHERE status='Resolved'").fetchone()[0]
        high=c.execute("SELECT COUNT(*) FROM reports WHERE priority='High' AND status!='Resolved'").fetchone()[0]
        reports=c.execute('SELECT * FROM reports ORDER BY id DESC LIMIT 12').fetchall()
        sensors=c.execute('SELECT * FROM sensor_events ORDER BY id DESC LIMIT 4').fetchall()
    return render_template('dashboard.html',total=total,active=active,resolved=resolved,high=high,reports=reports,sensors=sensors)

@app.route('/report',methods=['GET','POST'])
def report():
    if not session.get('user'): return redirect(url_for('login'))
    if request.method=='POST':
        lat=request.form.get('latitude') or None; lon=request.form.get('longitude') or None
        typ=request.form.get('emergency_type','Other'); priority=request.form.get('priority','Medium')
        reporter=session['user']['name']; location=request.form.get('location','').strip(); description=request.form.get('description','').strip()
        if not location or not description: flash('Please enter a location and incident description.','warning')
        else:
            with db() as c:
                cur=c.execute('INSERT INTO reports(reporter,emergency_type,location,description,priority,status,latitude,longitude,created_at) VALUES(?,?,?,?,?,?,?,?,?)',
                 (reporter,typ,location,description,priority,'Active',lat,lon,datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
                report_id=cur.lastrowid
            results=send_emergency_notifications(report_id,reporter,typ,location,description,priority,lat,lon)
            flash('Emergency report saved. Notification result: ' + ' | '.join(results),'success')
            return redirect(url_for('dashboard'))
    return render_template('report.html')

@app.route('/reports')
def reports():
    if not session.get('user'): return redirect(url_for('login'))
    with db() as c: rows=c.execute('SELECT * FROM reports ORDER BY id DESC').fetchall()
    return render_template('reports.html',reports=rows)

@app.route('/report/<int:rid>/update',methods=['POST'])
def update_report(rid):
    if not session.get('user'): return redirect(url_for('login'))
    status=request.form.get('status','Active'); team=request.form.get('team',''); notes=request.form.get('notes','')
    if status not in ['Active','Responding','Resolved']: status='Active'
    with db() as c: c.execute('UPDATE reports SET status=?,team=?,response_notes=? WHERE id=?',(status,team,notes,rid))
    flash(f'Report #{rid} updated.','success'); return redirect(request.referrer or url_for('reports'))

@app.route('/users')
def users():
    if not session.get('user'): return redirect(url_for('login'))
    with db() as c: rows=c.execute('SELECT id,name,email,college_id,department,role,emergency_contact FROM users ORDER BY id').fetchall()
    return render_template('users.html',users=rows)

@app.route('/users/<int:uid>/role',methods=['POST'])
def user_role(uid):
    if not session.get('user') or session['user']['role']!='Admin': return redirect(url_for('dashboard'))
    role=request.form.get('role','Student')
    if role in ['Student','Staff','Security','Admin']:
        with db() as c: c.execute('UPDATE users SET role=? WHERE id=?',(role,uid))
    flash('User role updated.','success'); return redirect(url_for('users'))

@app.route('/sensors',methods=['GET','POST'])
def sensors():
    if not session.get('user'): return redirect(url_for('login'))
    if request.method=='POST':
        sensor=request.form.get('sensor'); value=request.form.get('value'); unit=request.form.get('unit'); location=request.form.get('location','Sensor Zone')
        try:
            val=float(value); status='Warning' if (sensor=='Smoke' and val>50) or (sensor=='Gas' and val>400) or (sensor=='Temperature' and val>40) else 'Normal'
            with db() as c: c.execute('INSERT INTO sensor_events(sensor,value,unit,location,status,created_at) VALUES(?,?,?,?,?,?)',(sensor,val,unit,location,status,datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
            flash('Demo sensor reading recorded.','success')
        except (ValueError,TypeError): flash('Enter a valid sensor value.','warning')
        return redirect(url_for('sensors'))
    with db() as c: rows=c.execute('SELECT * FROM sensor_events ORDER BY id DESC LIMIT 30').fetchall()
    return render_template('sensors.html',sensor_events=rows)

@app.route('/alerts')
def alerts():
    if not session.get('user'): return redirect(url_for('login'))
    with db() as c: rows=c.execute("SELECT * FROM reports WHERE status!='Resolved' ORDER BY id DESC").fetchall()
    return render_template('alerts.html',reports=rows)


@app.route('/module/1')
def module1():
    # Module 1 is integrated into the User Directory, not a separate PPT-style page.
    if not session.get('user'): return redirect(url_for('login'))
    return redirect(url_for('users'))


@app.route('/module/2')
def module2():
    if not session.get('user'): return redirect(url_for('login'))
    with db() as c:
        count=c.execute('SELECT COUNT(*) FROM reports').fetchone()[0]
        active=c.execute("SELECT COUNT(*) FROM reports WHERE status!='Resolved'").fetchone()[0]
    return render_template('module2.html', report_count=count, active_count=active)

@app.route('/module/3')
def module3():
    if not session.get('user'): return redirect(url_for('login'))
    with db() as c:
        active=c.execute("SELECT * FROM reports WHERE status!='Resolved' ORDER BY id DESC").fetchall()
        resolved=c.execute("SELECT COUNT(*) FROM reports WHERE status='Resolved'").fetchone()[0]
    return render_template('module3.html', active_reports=active, resolved_count=resolved)

if __name__=='__main__':
    app.run(debug=False, host='127.0.0.1', port=5000)
