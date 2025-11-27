"""
Esprit Grades Monitor - Professional Auto-Checker
Monitors grades every 30 seconds and sends beautiful email notifications
"""

import os
import time
import json
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager


# ==========================================
# CONFIGURATION LOADER
# ==========================================
def load_config():
    """Load configuration from .env file"""
    config = {}
    env_file = '.env'  # Docker mounts .env in /app directory
    if not os.path.exists(env_file):
        raise FileNotFoundError("❌ .env file not found!")
    
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                config[key.strip()] = value.strip()
    
    return config


CONFIG = load_config()


# ==========================================
# CHROME DRIVER SETUP
# ==========================================
def create_driver():
    """Create Chrome driver with anti-detection"""
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-gpu')
    options.add_argument('--ignore-certificate-errors')
    options.add_argument('--disable-logging')
    options.add_argument('--log-level=3')
    options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36')
    
    options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    options.add_experimental_option('useAutomationExtension', False)
    
    prefs = {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
    }
    options.add_experimental_option("prefs", prefs)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver


# ==========================================
# SCRAPING
# ==========================================
def scrape_grades():
    """Scrape grades from Esprit portal"""
    driver = None
    timeout = int(CONFIG.get('TIMEOUT_SECONDS', 60))
    
    try:
        driver = create_driver()
        wait = WebDriverWait(driver, timeout)
        
        log("→ Login...")
        driver.get(CONFIG['LOGIN_URL'])
        
        # Enter student ID
        student_id_field = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#ContentPlaceHolder1_TextBox3"))
        )
        student_id_field.clear()
        student_id_field.send_keys(CONFIG['STUDENT_ID'])
        time.sleep(0.3)
        
        # Check checkbox
        checkbox = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#ContentPlaceHolder1_chkImage")))
        if not checkbox.is_selected():
            checkbox.click()
        time.sleep(0.3)
        
        # Click next
        next_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#ContentPlaceHolder1_Button3")))
        next_button.click()
        
        # Enter password
        password_field = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#ContentPlaceHolder1_TextBox7"))
        )
        password_field.clear()
        password_field.send_keys(CONFIG['PASSWORD'])
        time.sleep(0.3)
        
        # Login
        login_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#ContentPlaceHolder1_ButtonEtudiant")))
        login_button.click()
        time.sleep(2)
        
        # Navigate to results
        log("→ Loading grades...")
        driver.get(CONFIG['RESULTS_URL'])
        
        # Extract table
        grades_table = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#ContentPlaceHolder1_GridView1"))
        )
        
        rows = grades_table.find_elements(By.TAG_NAME, "tr")
        grades_data = []
        
        for row in rows[1:]:  # Skip header
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) >= 6:
                # Table structure: DESIGNATION, COEF, NOM_ENS, NOTE_CC, NOTE_TP, NOTE_EXAM
                grade_entry = {
                    "module": cells[0].text.strip(),
                    "coef": cells[1].text.strip(),
                    "enseignant": cells[2].text.strip(),
                    "note_cc": cells[3].text.strip() if cells[3].text.strip() else "N/A",
                    "note_tp": cells[4].text.strip() if cells[4].text.strip() else "N/A",
                    "note_exam": cells[5].text.strip() if cells[5].text.strip() else "N/A"
                }
                grades_data.append(grade_entry)
        
        # Logout
        log("→ Logout...")
        try:
            logout_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#LinkButton1")))
            logout_button.click()
            time.sleep(1)
        except:
            pass
        
        log(f"✓ {len(grades_data)} grades extracted")
        return grades_data
        
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass


# ==========================================
# DATA COMPARISON
# ==========================================
def load_previous_grades():
    """Load previous grades"""
    if os.path.exists('grades_data.json'):
        with open('grades_data.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_grades(grades_data):
    """Save grades"""
    with open('grades_data.json', 'w', encoding='utf-8') as f:
        json.dump(grades_data, f, ensure_ascii=False, indent=2)


def find_new_grades(old_grades, new_grades):
    """Find new grades"""
    old_set = {json.dumps(g, sort_keys=True) for g in old_grades}
    new_items = []
    
    for grade in new_grades:
        grade_str = json.dumps(grade, sort_keys=True)
        if grade_str not in old_set:
            new_items.append(grade)
    
    return new_items


# ==========================================
# EMAIL
# ==========================================
def create_email_html(new_grades):
    """Create beautiful HTML email"""
    html = f"""
<!DOCTYPE html>
<html>
<head>
<style>
body {{font-family:'Segoe UI',sans-serif;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);padding:20px;margin:0}}
.container {{max-width:600px;margin:0 auto;background:#fff;border-radius:15px;box-shadow:0 10px 40px rgba(0,0,0,0.2);overflow:hidden}}
.header {{background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);color:#fff;padding:30px;text-align:center}}
.header h1 {{margin:0;font-size:28px}}
.header p {{margin:10px 0 0;opacity:0.9;font-size:14px}}
.content {{padding:30px}}
.alert {{background:#f0f9ff;border-left:4px solid #0ea5e9;padding:15px;margin-bottom:25px;border-radius:5px}}
.alert h2 {{margin:0 0 10px;color:#0369a1;font-size:18px}}
.grade-card {{background:#f8fafc;border:2px solid #e2e8f0;border-radius:10px;padding:20px;margin-bottom:15px}}
.module-name {{font-size:18px;font-weight:600;color:#1e293b;margin-bottom:10px}}
.grade-info {{display:flex;justify-content:space-between;margin-top:10px}}
.info-item {{flex:1}}
.info-label {{font-size:11px;color:#64748b;text-transform:uppercase;margin-bottom:5px}}
.info-value {{font-size:16px;color:#0f172a;font-weight:600}}
.note-highlight {{background:linear-gradient(135deg,#10b981 0%,#059669 100%);color:#fff;padding:8px 15px;border-radius:20px;display:inline-block;font-size:20px;font-weight:700}}
.footer {{background:#f1f5f9;padding:20px;text-align:center;font-size:12px;color:#64748b}}
.timestamp {{color:#94a3b8;font-size:12px;margin-top:5px}}
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1>🎓 Nouvelle Note!</h1>
<p>ESPRIT - Espace Étudiant</p>
</div>
<div class="content">
<div class="alert">
<h2>📢 Notification</h2>
<p>Nouvelle(s) note(s) ajoutée(s) à votre relevé</p>
<p class="timestamp">{datetime.now().strftime('%d/%m/%Y à %H:%M:%S')}</p>
</div>
<h3 style="color:#1e293b;margin-bottom:20px">Détails:</h3>
"""
    
    for grade in new_grades:
        html += f"""
<div class="grade-card">
<div class="module-name">{grade.get('module','N/A')}</div>
<div style="margin:10px 0;color:#64748b;font-size:14px">
<strong>Enseignant:</strong> {grade.get('enseignant','N/A')} | <strong>Coef:</strong> {grade.get('coef','N/A')}
</div>
<div class="grade-info">
<div class="info-item">
<div class="info-label">Note CC</div>
<div class="info-value">
{f'<span class="note-highlight">{grade.get("note_cc")}</span>' if grade.get('note_cc') != 'N/A' else '<span style="color:#94a3b8">-</span>'}
</div>
</div>
<div class="info-item">
<div class="info-label">Note TP</div>
<div class="info-value">
{f'<span class="note-highlight">{grade.get("note_tp")}</span>' if grade.get('note_tp') != 'N/A' else '<span style="color:#94a3b8">-</span>'}
</div>
</div>
<div class="info-item">
<div class="info-label">Note Examen</div>
<div class="info-value">
{f'<span class="note-highlight">{grade.get("note_exam")}</span>' if grade.get('note_exam') != 'N/A' else '<span style="color:#94a3b8">-</span>'}
</div>
</div>
</div>
</div>
"""
    
    html += """
</div>
<div class="footer">
<p>🤖 Esprit Grades Monitor</p>
</div>
</div>
</body>
</html>
"""
    return html


def send_email(new_grades):
    """Send email notification"""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"🎓 Nouvelle Note ESPRIT - {datetime.now().strftime('%d/%m/%Y')}"
        msg['From'] = CONFIG['EMAIL_SENDER']
        msg['To'] = CONFIG['EMAIL_RECEIVER']
        
        text = "Nouvelle(s) note(s) détectée(s)!\n\n"
        for g in new_grades:
            notes = []
            if g.get('note_cc') != 'N/A':
                notes.append(f"CC: {g.get('note_cc')}")
            if g.get('note_tp') != 'N/A':
                notes.append(f"TP: {g.get('note_tp')}")
            if g.get('note_exam') != 'N/A':
                notes.append(f"Examen: {g.get('note_exam')}")
            notes_str = " | ".join(notes) if notes else "Aucune note"
            text += f"{g.get('module')}: {notes_str}\n"
        
        html = create_email_html(new_grades)
        
        msg.attach(MIMEText(text, 'plain', 'utf-8'))
        msg.attach(MIMEText(html, 'html', 'utf-8'))
        
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(CONFIG['EMAIL_SENDER'], CONFIG['EMAIL_PASSWORD'])
            server.send_message(msg)
        
        log(f"✓ Email sent")
        return True
        
    except Exception as e:
        log(f"❌ Email failed: {str(e)}")
        return False


# ==========================================
# LOGGING
# ==========================================
def log(message):
    """Timestamped log"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")


# ==========================================
# MAIN LOOP
# ==========================================
def monitor():
    """Main monitoring loop"""
    log("="*70)
    log("🚀 ESPRIT GRADES MONITOR")
    log("="*70)
    log(f"Student: {CONFIG['STUDENT_ID']}")
    log(f"Interval: {CONFIG['CHECK_INTERVAL_SECONDS']}s")
    log(f"Email: {CONFIG['EMAIL_RECEIVER']}")
    log("="*70)
    log("Ctrl+C to stop\n")
    
    errors = 0
    max_errors = 5
    
    while True:
        try:
            log("🔍 Checking...")
            
            current_grades = None
            for attempt in range(int(CONFIG.get('MAX_RETRIES', 3))):
                try:
                    current_grades = scrape_grades()
                    break
                except (TimeoutException, WebDriverException) as e:
                    log(f"⚠️  Attempt {attempt+1} failed")
                    if attempt < 2:
                        time.sleep(5)
            
            if not current_grades:
                log("❌ Failed after retries")
                errors += 1
                if errors >= max_errors:
                    log("❌ Too many errors, stopping")
                    break
                time.sleep(int(CONFIG['CHECK_INTERVAL_SECONDS']))
                continue
            
            errors = 0
            previous_grades = load_previous_grades()
            
            if not previous_grades:
                # First run - send email with all current grades
                save_grades(current_grades)
                log(f"✓ First run - {len(current_grades)} grades found")
                if current_grades:
                    log("📧 Sending initial email with all grades...")
                    send_email(current_grades)
            else:
                new_grades = find_new_grades(previous_grades, current_grades)
                
                if new_grades:
                    log(f"🔔 {len(new_grades)} NEW GRADE(S)!")
                    send_email(new_grades)
                    save_grades(current_grades)
                else:
                    log("✓ No changes")
            
            log(f"⏱️  Next check in {CONFIG['CHECK_INTERVAL_SECONDS']}s\n")
            time.sleep(int(CONFIG['CHECK_INTERVAL_SECONDS']))
            
        except KeyboardInterrupt:
            log("\n"+"="*70)
            log("🛑 Stopped")
            log("="*70)
            break
            
        except Exception as e:
            log(f"❌ Error: {str(e)}")
            errors += 1
            if errors >= max_errors:
                break
            time.sleep(int(CONFIG['CHECK_INTERVAL_SECONDS']))


if __name__ == "__main__":
    try:
        monitor()
    except Exception as e:
        log(f"❌ Fatal: {str(e)}")
        exit(1)
