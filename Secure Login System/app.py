import os
import io
import qrcode
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from functools import wraps

from utils.db import init_db, get_user_by_username, get_user_by_id, create_user, enable_2fa
from utils.auth import hash_password, check_password, generate_totp_secret, get_totp_uri, verify_totp

app = Flask(__name__)
# In production, use a strong random secret key from environment variables
app.secret_key = os.environ.get('SECRET_KEY', 'super-secret-development-key-change-me')

# Initialize the database on startup
init_db()

# Decorator to protect routes
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template('register.html')
        
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('register.html')
            
        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "danger")
            return render_template('register.html')

        user = get_user_by_username(username)
        if user:
            flash("Username already exists.", "danger")
            return render_template('register.html')

        # Hash password and create user
        hashed = hash_password(password)
        user_id = create_user(username, hashed)
        
        if user_id:
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for('login'))
        else:
            flash("Error creating user.", "danger")
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # SQL Injection prevention relies on the parameterized query in db.py
        user = get_user_by_username(username)
        
        if user and check_password(password, user['password_hash']):
            if user['is_2fa_enabled']:
                # Store temporary user ID in session for 2FA verification step
                session['temp_user_id'] = user['id']
                return redirect(url_for('verify_2fa'))
            else:
                # Login directly if 2FA is not enabled
                session.clear() # Prevent session fixation
                session['user_id'] = user['id']
                session['username'] = user['username']
                return redirect(url_for('dashboard'))
        else:
            flash("Invalid username or password.", "danger")
            
    return render_template('login.html')

@app.route('/verify_2fa', methods=['GET', 'POST'])
def verify_2fa():
    if 'temp_user_id' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        token = request.form.get('token')
        user = get_user_by_id(session['temp_user_id'])
        
        if user and verify_totp(user['totp_secret'], token):
            session.clear() # Prevent session fixation
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid 2FA token.", "danger")
            
    return render_template('verify_2fa.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    user = get_user_by_id(session['user_id'])
    return render_template('dashboard.html', user=user)

@app.route('/setup_2fa', methods=['GET', 'POST'])
@login_required
def setup_2fa():
    user = get_user_by_id(session['user_id'])
    
    if user['is_2fa_enabled']:
        flash("2FA is already enabled.", "info")
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        token = request.form.get('token')
        secret = session.get('new_totp_secret')
        
        if secret and verify_totp(secret, token):
            enable_2fa(user['id'], secret)
            session.pop('new_totp_secret', None)
            flash("2FA has been successfully enabled!", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid token. Please try again.", "danger")
            
    # Generate new secret if not already in session
    if 'new_totp_secret' not in session:
        session['new_totp_secret'] = generate_totp_secret()
        
    secret = session['new_totp_secret']
    uri = get_totp_uri(user['username'], secret)
    
    return render_template('setup_2fa.html', secret=secret)

@app.route('/qrcode')
@login_required
def get_qrcode():
    if 'new_totp_secret' not in session:
        return "Not found", 404
        
    user = get_user_by_id(session['user_id'])
    uri = get_totp_uri(user['username'], session['new_totp_secret'])
    
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    
    return send_file(buf, mimetype='image/png')

if __name__ == '__main__':
    # Running in debug mode for development only
    app.run(debug=True, port=5000)
