import os
import csv
import pickle
import re
import datetime 
import random  # Required for generating the 6-digit OTP code
import pandas as pd 

# --- FIX FOR YOUR ERROR ---
import matplotlib
matplotlib.use('Agg')         # Anti Grain Geometry
import matplotlib.pyplot as plt
# --------------------------

from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'sasikumar_secret_key' 

# Mock Database for illustration (Replace this with your actual database query)
MOCK_USER_DATABASE = {
    "messi@football.com": {"username": "MESSI", "role": "Premium Athlete", "country": "Argentina"},
    "ronaldo@football.com": {"username": "CR7", "role": "Elite Athlete", "country": "Portugal"},
    "sasikumar@email.com": {"username": "SASIKUMAR M", "role": "System Administrator", "country": "India"}
}

# Constants
HISTORY_FILE = 'history.csv'
USERS_FILE = 'users.csv'

# --- NEW CSV CONSTANTS FOR PASSWORD RECOVERY RECORD TRACKING ---
FORGOT_PASSWORD_CSV = 'forgot_password.csv'
OTP_CSV = 'otp_generation.csv'
RECOVERY_HISTORY_CSV = 'forgot_password_otp_history.csv'

# Load ML Model
with open('spam_model.pkl', 'rb') as f: model = pickle.load(f)
with open('vectorizer.pkl', 'rb') as f: vectorizer = pickle.load(f)

def clean_text(text): return re.sub(r'[^a-zA-Z0-9\s]', '', str(text).lower())

# Helper function to initialize new CSV tracking logs with headers
def initialize_recovery_logs():
    if not os.path.exists(FORGOT_PASSWORD_CSV):
        with open(FORGOT_PASSWORD_CSV, mode='w', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow(['Timestamp', 'Username', 'Email'])
            
    if not os.path.exists(OTP_CSV):
        with open(OTP_CSV, mode='w', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow(['Timestamp', 'Email', 'OTP_Generated', 'Status'])

    if not os.path.exists(RECOVERY_HISTORY_CSV):
        with open(RECOVERY_HISTORY_CSV, mode='w', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow(['Timestamp', 'Username', 'Email', 'OTP_Generated', 'Status'])

initialize_recovery_logs()


@app.route('/')
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user, email, pwd = request.form['username'], request.form['email'], request.form['password']
        with open(USERS_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([user, email, pwd])
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        email = request.form['email']
        pwd = request.form['password']
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, 'r') as f:
                reader = csv.reader(f)
                for row in reader:
                    if len(row) >= 3 and row[1].strip() == email and row[2].strip() == pwd:
                        session['user'] = row[0]
                        return redirect(url_for('dashboard'))
        error = "Invalid email or password. If you don't remember your credentials, click Forgot Password."
    return render_template('login.html', error=error)

# --- ROUTE: FORGOT PASSWORD (STORES PENDING ENTRIES TO NEW CSV FILES) ---

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username_input = request.form.get('username')
        email_input = request.form.get('email').strip().lower()
        
        # 1. Generate a completely unique random 6-digit OTP
        generated_otp = str(random.randint(100000, 999999))
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 2. Look up the specific user profile based on the submitted email
        user_profile = MOCK_USER_DATABASE.get(email_input)
        
        if user_profile and user_profile['username'].lower() == username_input.lower():
            display_name = user_profile['username']
            user_role = user_profile['role']
            user_country = user_profile['country']
        else:
            display_name = username_input.upper()
            user_role = "Guest / Unverified Account"
            user_country = "Unknown Location"

        # 3. Print the distinct user data dynamically to your terminal
        print("\n" + "="*50)
        print("🔒 SECURITY OPERATIONS MONITORING: UNIQUE OTP GENERATED")
        print(f"👤 User Profile Name : {display_name}")
        print(f"📧 Registered Email  : {email_input}")
        print(f"🎖️ Account Role     : {user_role}")
        print(f"🌐 Access Region     : {user_country}")
        print(f"🔑 Active Token Code : {generated_otp}")
        print("="*50 + "\n")
        
        # 4. Write data transactions to your new files
        with open(FORGOT_PASSWORD_CSV, mode='a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow([timestamp, display_name, email_input])

        with open(OTP_CSV, mode='a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow([timestamp, email_input, generated_otp, 'Pending'])

        with open(RECOVERY_HISTORY_CSV, mode='a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow([timestamp, display_name, email_input, generated_otp, 'Pending'])
        
        # 5. Save metadata to browser session state
        session['secure_otp'] = generated_otp
        session['reset_email'] = email_input 
        session['reset_timestamp'] = timestamp
        
        return redirect(url_for('verify_otp'))
        
    return render_template('forgot_password.html')

# --- ROUTE: VERIFY OTP AND COMMIT NEW PASSWORD (UPDATES CSV STATUSES) ---

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    error = None
    success = None
    
    if request.method == 'POST':
        if 'otp_verified' in request.form:
            # Complete the workflow and update the user data file
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            
            if new_password != confirm_password:
                error = "Passwords do not match."
                return render_template('verify_otp.html', otp_verified=True, error=error)
            
            email_target = session.get('reset_email')
            
            # Update password record inside users.csv
            if os.path.exists(USERS_FILE) and email_target:
                rows = []
                with open(USERS_FILE, 'r') as f:
                    reader = csv.reader(f)
                    for row in reader:
                        if len(row) >= 3 and row[1].strip().lower() == email_target.lower():
                            row[2] = new_password  # Modify the password field entry
                        rows.append(row)
                with open(USERS_FILE, 'w', newline='') as f:
                    csv.writer(f).writerows(rows)
            
            # Clean up the operational tokens
            session.pop('secure_otp', None)
            session.pop('reset_timestamp', None)
            
            success = "Your password has been successfully updated!"
            return render_template('verify_otp.html', success=success)
            
        else:
            entered_otp = request.form.get('otp')
            actual_otp = session.get('secure_otp')
            target_timestamp = session.get('reset_timestamp')
            
            if actual_otp and entered_otp.strip() == actual_otp.strip():
                # OPTIONAL: Flip tracking status parameters from 'Pending' to 'Verified' inside CSVs
                for target_file in [OTP_CSV, RECOVERY_HISTORY_CSV]:
                    if os.path.exists(target_file):
                        updated_rows = []
                        with open(target_file, 'r', encoding='utf-8') as f:
                            reader = csv.reader(f)
                            headers = next(reader)
                            updated_rows.append(headers)
                            for row in reader:
                                # Match transaction session using exact unique timestamp signature
                                if row[0] == target_timestamp:
                                    row[-1] = 'Verified'
                                updated_rows.append(row)
                        with open(target_file, 'w', newline='', encoding='utf-8') as f:
                            csv.writer(f).writerows(updated_rows)

                return render_template('verify_otp.html', otp_verified=True)
            else:
                error = "Invalid OTP token. Please try again."
                return render_template('verify_otp.html', otp_verified=False, error=error)

    return render_template('verify_otp.html', otp_verified=False)


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/detection', methods=['GET', 'POST'])
def detection():
    if 'user' not in session: 
        return redirect(url_for('login'))
        
    result, confidence, input_message = None, None, ""
    
    if request.method == 'POST':
        input_message = request.form['message']
        vec = vectorizer.transform([clean_text(input_message)])
        prob = model.predict_proba(vec).max()
        result, confidence = model.predict(vec)[0].upper(), f"{prob * 100:.2f}%"
        
        # --- ADDED 'user' COLUMN HERE ---
        new_data = pd.DataFrame({
            'user': [session['user']],  # Saves logged-in user name (e.g., MESSI, SASIKUMAR M)
            'timestamp': [datetime.datetime.now().strftime("%Y-%m-%d %H:%M")],
            'payload': [input_message], 
            'result': [result], 
            'accuracy': [confidence]
        })
        new_data.to_csv(HISTORY_FILE, mode='a', header=not os.path.exists(HISTORY_FILE), index=False)
        
    return render_template('detection.html', result=result, confidence=confidence, input_message=input_message)

@app.route('/history')
def history():
    if 'user' not in session:
        return redirect(url_for('login'))
        
    if not os.path.exists(HISTORY_FILE):
        return render_template('history.html', history_records=None)
    
    # 1. Read the global CSV file
    df = pd.read_csv(HISTORY_FILE)
    
    # 2. FILTER: Keep only rows belonging to the current logged-in user
    if 'user' in df.columns:
        user_df = df[df['user'] == session['user']]
    else:
        # Fallback for older CSV files that don't have the 'user' column yet
        user_df = pd.DataFrame(columns=['user', 'timestamp', 'payload', 'result', 'accuracy'])
    
    # 3. Generate chart using ONLY this specific user's filtered counts
    counts = user_df['result'].value_counts()
    
    # Reset Matplotlib's global styling state for a modern look
    plt.clf() 
    plt.rcParams.update({
        'font.sans-serif': 'sans-serif',
        'text.color': '#1e293b',        # Sleek slate-800 text
        'axes.labelcolor': '#64748b',   # Cool muted slate-500 for axis labels
        'xtick.color': '#64748b',
        'ytick.color': '#64748b'
    })
    
    fig, ax = plt.subplots(figsize=(6.5, 4), facecolor='white')
    ax.set_facecolor('white') # Keeping canvas clean
    
    # Trending modern palette (Tailwind-inspired vibrant Rose and Emerald)
    colors = {'SPAM': '#f43f5e', 'HAM': '#10b981'}
    bar_colors = [colors.get(x, '#64748b') for x in counts.index]
    
    if len(counts) > 0:
        # Create bars with elegant rounded edges (capstyle='round' + joining attributes)
        bars = ax.bar(
            counts.index, counts.values, 
            color=bar_colors, 
            width=0.4,
            edgecolor=bar_colors,
            linewidth=4,
            joinstyle='round'
        )
        
        # Sleek value labels positioned right above the bars
        ax.bar_label(bars, padding=6, fontsize=11, fontweight='bold', color='#1e293b')
    
    # Modern Minimalist detailing: strip away unnecessary boxed border spines
    for spine in ['top', 'right', 'left']:
        ax.spines[spine].set_visible(False)
    
    # Keep only a faint bottom axis line
    ax.spines['bottom'].set_color('#e2e8f0')
    ax.spines['bottom'].set_linewidth(1.5)
    
    # Subtle horizontal dash gridlines (layers behind the bars)
    ax.grid(axis='y', linestyle='--', alpha=0.5, color='#cbd5e1')
    ax.set_axisbelow(True)
    
    # Labels & Layout configuration
    ax.set_ylabel('Number of Messages', fontsize=10, fontweight='medium', labelpad=10)
    
    # Smooth tick adjustments to eliminate tick-mark stubs
    ax.tick_params(axis='both', which='both', length=0, pad=8)
    
    # Smart calculation for safe headroom overhead
    max_val = max(counts.values) if len(counts) > 0 else 10
    ax.set_ylim(0, max_val + max(2, int(max_val * 0.2)))
    
    plt.tight_layout()
    
    if not os.path.exists('static'): 
        os.makedirs('static')
    plt.savefig('static/history_chart.png', dpi=300, bbox_inches='tight')
    plt.close('all')

    # 4. Drop the 'user' column before rendering so your HTML table matches the old format
    if 'user' in user_df.columns:
        display_df = user_df.drop(columns=['user'])
    else:
        display_df = user_df

    # 5. Send only this user's records to the HTML template
    return render_template('history.html', 
                           history_records=display_df.iloc[::-1].values.tolist())

@app.route('/about')
def about(): return render_template('about.html')

if __name__ == '__main__': app.run(debug=True)