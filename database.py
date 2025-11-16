import sqlite3
import os
import shutil
import datetime
import boto3
from botocore.exceptions import ClientError

# AWS S3 Configuration (loaded safely)
try:
    from aws_config import AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_S3_BUCKET_NAME, AWS_REGION
    AWS_CONFIGURED = True
except ImportError:
    AWS_CONFIGURED = False

def get_connection():
    return sqlite3.connect("salon.db")

def create_table():
    """Create database tables, handle corrupted files gracefully"""
    db_path = "salon.db"
    
    # Check if database file exists and is valid
    if os.path.exists(db_path):
        try:
            # Try to open and validate database
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM sqlite_master LIMIT 1")
            conn.close()
        except sqlite3.DatabaseError as e:
            # Database is corrupted, backup and recreate
            print(f"⚠️ Database corrupted: {e}")
            backup_path = f"salon_corrupted_{datetime.datetime.now():%Y%m%d_%H%M%S}.db"
            print(f"📦 Backing up corrupted file to: {backup_path}")
            try:
                shutil.copy(db_path, backup_path)
                os.remove(db_path)
                print(f"✓ Corrupted database moved to {backup_path}")
            except Exception as copy_err:
                print(f"✗ Error backing up corrupted file: {copy_err}")
                raise
    
    # Create or initialize database
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                seq INTEGER,
                full_name TEXT NOT NULL,
                phone TEXT,
                birthdate TEXT,
                last_visit TEXT,
                service TEXT,
                visit_count INTEGER DEFAULT 0,
                avg_visit_frequency INTEGER DEFAULT 0
            )
        """)
        
        # Create visits history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                visit_date TEXT NOT NULL,
                service TEXT,
                notes TEXT,
                FOREIGN KEY(customer_id) REFERENCES customers(id)
            )
        """)
        
        # Add missing columns if they don't exist (for existing databases)
        cursor.execute("PRAGMA table_info(customers)")
        columns = [column[1] for column in cursor.fetchall()]
        if 'service' not in columns:
            cursor.execute("ALTER TABLE customers ADD COLUMN service TEXT")
        if 'birthdate' not in columns:
            cursor.execute("ALTER TABLE customers ADD COLUMN birthdate TEXT")
        if 'visit_count' not in columns:
            cursor.execute("ALTER TABLE customers ADD COLUMN visit_count INTEGER DEFAULT 0")
        if 'avg_visit_frequency' not in columns:
            cursor.execute("ALTER TABLE customers ADD COLUMN avg_visit_frequency INTEGER DEFAULT 0")
        
        # Add seq column if missing and populate with sequential numbers based on id
        if 'seq' not in columns:
            cursor.execute("ALTER TABLE customers ADD COLUMN seq INTEGER")
            # populate seq from current ids (ordered by id ASC)
            cursor.execute("SELECT id FROM customers ORDER BY id ASC")
            rows = cursor.fetchall()
            for idx, row in enumerate(rows, start=1):
                cid = row[0]
                cursor.execute("UPDATE customers SET seq = ? WHERE id = ?", (idx, cid))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"✗ Error creating/updating database: {e}")
        raise

def insert_customer(name, phone, date, service, birthdate=None):
    conn = get_connection()
    cursor = conn.cursor()
    # determine next seq value
    cursor.execute("SELECT MAX(seq) FROM customers")
    row = cursor.fetchone()
    next_seq = (row[0] or 0) + 1
    cursor.execute("""
        INSERT INTO customers (seq, full_name, phone, birthdate, last_visit, service)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (next_seq, name, phone, birthdate, date, service))
    
    # Get the new customer's ID
    customer_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    
    # Also log this as a visit in the visits table if date is provided
    if date and date.strip():
        log_visit(customer_id, service or "", "", date)

def get_all_customers():
    """Get all customers from the database"""
    conn = get_connection()
    cursor = conn.cursor()
    # Select all columns: id, seq, full_name, phone, birthdate, last_visit, service, visit_count, avg_visit_frequency
    cursor.execute("SELECT id, seq, full_name, phone, birthdate, last_visit, service, visit_count, avg_visit_frequency FROM customers ORDER BY id DESC")
    customers = cursor.fetchall()
    conn.close()
    return customers


def search_customers(query):
    """Search for customers by name or phone"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, seq, full_name, phone, birthdate, last_visit, service, visit_count, avg_visit_frequency FROM customers
        WHERE full_name LIKE ? OR phone LIKE ?
        ORDER BY id DESC
    """, (f"%{query}%", f"%{query}%"))
    customers = cursor.fetchall()
    conn.close()
    return customers


def delete_customer(customer_id):
    """Delete a customer by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
    conn.commit()
    conn.close()
    # After deleting a single customer, resequence seq numbers so they remain contiguous
    try:
        resequence_seq_numbers()
    except Exception:
        # If resequence fails, don't raise here; deletion already occurred.
        pass


def update_customer(customer_id, full_name, phone, last_visit, service, birthdate=None):
    """Update a customer's data by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE customers
        SET full_name = ?, phone = ?, birthdate = ?, last_visit = ?, service = ?
        WHERE id = ?
    """, (full_name, phone, birthdate, last_visit, service, customer_id))
    conn.commit()
    conn.close()


def clear_customers_and_reset_sequence():
    """
    Delete all rows from `customers` and reset the SQLite AUTOINCREMENT sequence
    so the next inserted row will start from id=1 again.

    This is a destructive operation. Call only after explicit user confirmation
    and/or backup.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM customers")
    # Reset AUTOINCREMENT counter for SQLite (sqlite_sequence table)
    try:
        cursor.execute("DELETE FROM sqlite_sequence WHERE name='customers'")
    except Exception:
        # Some SQLite deployments may not have sqlite_sequence; ignore errors
        pass
    conn.commit()
    conn.close()


def resequence_customer_ids(backup=True):
    """
    Rebuild the `customers` table so that IDs are renumbered sequentially
    starting from 1 in the current ordering (ordered by current id ASC).

    This is a destructive operation (it recreates the table). By default a
    backup of the database file is created before the operation.
    """
    db_path = "salon.db"
    if backup:
        try:
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"salon_backup_{ts}.db"
            shutil.copy(db_path, backup_name)
        except Exception:
            # If backup fails, continue but warn caller (we don't raise here)
            pass

    conn = get_connection()
    cursor = conn.cursor()

    # Create a new table and copy rows in order so new IDs start at 1
    cursor.execute("PRAGMA foreign_keys = OFF")
    cursor.execute("BEGIN TRANSACTION")
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                phone TEXT,
                birthdate TEXT,
                last_visit TEXT,
                service TEXT
            )
        """)

        cursor.execute("SELECT full_name, phone, birthdate, last_visit, service FROM customers ORDER BY id ASC")
        rows = cursor.fetchall()

        if rows:
            cursor.executemany(
                "INSERT INTO customers_new (full_name, phone, birthdate, last_visit, service) VALUES (?, ?, ?, ?, ?)",
                rows
            )

        cursor.execute("DROP TABLE customers")
        cursor.execute("ALTER TABLE customers_new RENAME TO customers")

        # Clear sqlite_sequence for good measure
        try:
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='customers'")
        except Exception:
            pass

        cursor.execute("COMMIT")
    except Exception:
        cursor.execute("ROLLBACK")
        conn.close()
        raise

    conn.close()


def resequence_seq_numbers(backup=True):
    """
    Recalculate the `seq` column so it contains contiguous integers starting at 1
    ordered by the immutable `id` (ascending). Creates a backup by default.
    """
    db_path = "salon.db"
    if backup:
        try:
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"salon_backup_seq_{ts}.db"
            shutil.copy(db_path, backup_name)
        except Exception:
            pass

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM customers ORDER BY id ASC")
    rows = cursor.fetchall()
    for idx, row in enumerate(rows, start=1):
        cid = row[0]
        cursor.execute("UPDATE customers SET seq = ? WHERE id = ?", (idx, cid))
    conn.commit()
    conn.close()


# ============ AWS S3 CLOUD BACKUP FUNCTIONS ============

def generate_pdf_report(filename="customers_report.pdf"):
    """
    Generate a PDF report of all customers.
    Returns (success: bool, filepath: str)
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        return False, None
    
    try:
        customers = get_all_customers()
        
        # Find a font that supports Greek
        font_path_candidates = [
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\ARIALUNI.TTF",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf"
        ]
        font_path = next((p for p in font_path_candidates if os.path.exists(p)), None)
        pdf_font = "Helvetica"
        if font_path:
            try:
                pdfmetrics.registerFont(TTFont('AppFont', font_path))
                pdf_font = 'AppFont'
            except Exception:
                pdf_font = "Helvetica"

        c = canvas.Canvas(filename, pagesize=A4)
        w, h = A4
        y = h - 50
        c.setFont(pdf_font, 14)
        c.drawString(50, y, "Λίστα Πελατών")
        y -= 30
        c.setFont(pdf_font, 9)
        header = "Α/Α  Όνομα  Τηλέφωνο  Ημ. Γέννησης  Τελευταία Επίσκεψη  Υπηρεσία"
        c.drawString(50, y, header)
        y -= 18

        for cust in customers:
            if y < 80:
                c.showPage()
                y = h - 50
                c.setFont(pdf_font, 9)
            # cust: id, seq, full_name, phone, birthdate, last_visit, service
            birth_val = format_greek_date(cust[4]) if cust[4] else "-"
            last_val = format_greek_date(cust[5]) if cust[5] else "-"
            service_val = cust[6] if cust[6] else "-"
            line = f"{cust[1]}  {cust[2]}  {cust[3]}  {birth_val}  {last_val}  {service_val}"
            max_len = 160
            if len(line) > max_len:
                line = line[:max_len-3] + "..."
            c.drawString(50, y, line)
            y -= 14

        c.save()
        return True, filename
    except Exception as e:
        return False, None


def format_greek_date(date_str):
    """Helper to format date for display"""
    if not date_str or date_str == "":
        return "-"
    parts = date_str.split('-')
    if len(parts) == 3:
        d, m, y = parts
        try:
            return f"{int(d)}-{int(m)}-{int(y)}"
        except ValueError:
            return date_str
    return date_str


def backup_to_aws_s3():
    """
    Upload salon.db to AWS S3 with timestamp.
    Also generates and uploads a PDF report of customers.
    Returns (success: bool, message: str, backup_key: str)
    """
    if not AWS_CONFIGURED:
        return False, "AWS not configured. Please fill in aws_config.py with your credentials.", None
    
    try:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        db_path = "salon.db"
        if not os.path.exists(db_path):
            return False, "Database file not found.", None
        
        # Create backup filename with timestamp
        ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_key = f"backups/salon_backup_{ts}.db"
        
        # Upload database to S3
        s3_client.upload_file(db_path, AWS_S3_BUCKET_NAME, backup_key)
        
        # Generate and upload PDF report
        pdf_filename = f"customers_report_{ts}.pdf"
        success, pdf_path = generate_pdf_report(pdf_filename)
        
        if success and os.path.exists(pdf_path):
            try:
                pdf_key = f"backups/reports/{pdf_filename}"
                s3_client.upload_file(pdf_path, AWS_S3_BUCKET_NAME, pdf_key)
                # Clean up local PDF after upload
                os.remove(pdf_path)
                message = f"Backup successful: {backup_key}\nPDF report also uploaded: {pdf_key}"
            except Exception as e:
                message = f"Database backup successful: {backup_key}\nPDF upload failed: {str(e)}"
        else:
            message = f"Backup successful: {backup_key}\n(PDF generation skipped - reportlab not installed)"
        
        return True, message, backup_key
    
    except ClientError as e:
        error_msg = f"AWS Error: {str(e)}"
        return False, error_msg, None
    except Exception as e:
        error_msg = f"Backup failed: {str(e)}"
        return False, error_msg, None


def restore_from_aws_s3(backup_key):
    """
    Download and restore a backup from AWS S3.
    Closes all DB connections before replacing the file.
    Returns (success: bool, message: str)
    """
    if not AWS_CONFIGURED:
        return False, "AWS not configured. Please fill in aws_config.py with your credentials."
    
    # Validate backup key is a .db file
    if not backup_key.endswith('.db'):
        return False, f"Invalid backup file: {backup_key} is not a database file. Only .db files can be restored."
    
    try:
        # Close any existing DB connection to prevent file locks
        # This is important because we're about to replace the database file
        try:
            conn = get_connection()
            if conn:
                conn.close()
        except Exception:
            pass
        
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        # Create backup of current DB before restoring
        if os.path.exists("salon.db"):
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            shutil.copy("salon.db", f"salon_backup_before_restore_{ts}.db")
        
        # Download from S3
        s3_client.download_file(AWS_S3_BUCKET_NAME, backup_key, "salon.db")
        
        # Reinitialize the database connection (ensures fresh connection to restored DB)
        create_table()
        
        message = f"Restore successful from {backup_key}"
        return True, message
    
    except ClientError as e:
        error_msg = f"AWS Error: {str(e)}"
        return False, error_msg
    except Exception as e:
        error_msg = f"Restore failed: {str(e)}"
        return False, error_msg


def list_backups_on_aws():
    """
    List all backups in AWS S3.
    Returns (success: bool, backups: list of dicts with 'key' and 'date')
    """
    if not AWS_CONFIGURED:
        return False, []
    
    try:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        response = s3_client.list_objects_v2(
            Bucket=AWS_S3_BUCKET_NAME,
            Prefix='backups/'
        )
        
        backups = []
        if 'Contents' in response:
            for obj in response['Contents']:
                # Only list .db files (database backups), skip PDF reports
                if obj['Key'].endswith('.db'):
                    backups.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'date': obj['LastModified'].strftime('%Y-%m-%d %H:%M:%S')
                    })
        
        return True, sorted(backups, key=lambda x: x['date'], reverse=True)
    
    except ClientError as e:
        return False, []
    except Exception as e:
        return False, []


def delete_backup_from_aws_s3(backup_key):
    """
    Delete a single backup from AWS S3.
    Returns (success: bool, message: str)
    """
    if not AWS_CONFIGURED:
        return False, "AWS not configured"
    
    try:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        s3_client.delete_object(Bucket=AWS_S3_BUCKET_NAME, Key=backup_key)
        return True, f"Backup '{backup_key}' deleted successfully"
    
    except ClientError as e:
        return False, f"AWS Error: {str(e)}"
    except Exception as e:
        return False, f"Delete failed: {str(e)}"


def delete_all_backups_from_aws_s3():
    """
    Delete all backups from AWS S3.
    Returns (success: bool, message: str, deleted_count: int)
    """
    if not AWS_CONFIGURED:
        return False, "AWS not configured", 0
    
    try:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        # List all backups
        response = s3_client.list_objects_v2(
            Bucket=AWS_S3_BUCKET_NAME,
            Prefix='backups/'
        )
        
        deleted_count = 0
        if 'Contents' in response:
            for obj in response['Contents']:
                s3_client.delete_object(Bucket=AWS_S3_BUCKET_NAME, Key=obj['Key'])
                deleted_count += 1
        
        return True, f"Deleted {deleted_count} backup(s) from cloud", deleted_count
    
    except ClientError as e:
        return False, f"AWS Error: {str(e)}", 0
    except Exception as e:
        return False, f"Delete all failed: {str(e)}", 0


def get_aws_config():
    """
    Read AWS configuration from aws_config.py
    Returns dict with keys: access_key_id, secret_access_key, bucket_name, region
    """
    try:
        from aws_config import AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_S3_BUCKET_NAME, AWS_REGION
        return {
            'access_key_id': AWS_ACCESS_KEY_ID,
            'secret_access_key': AWS_SECRET_ACCESS_KEY,
            'bucket_name': AWS_S3_BUCKET_NAME,
            'region': AWS_REGION
        }
    except ImportError:
        return {
            'access_key_id': '',
            'secret_access_key': '',
            'bucket_name': '',
            'region': 'eu-north-1'
        }


def save_aws_config(access_key_id, secret_access_key, bucket_name, region):
    """
    Save AWS configuration to aws_config.py
    Returns (success: bool, message: str)
    """
    try:
        config_content = f"""# AWS S3 Configuration for Hair Salon App
# Get these values from AWS IAM console (https://console.aws.amazon.com/iam/)

AWS_ACCESS_KEY_ID = "{access_key_id}"
AWS_SECRET_ACCESS_KEY = "{secret_access_key}"
AWS_S3_BUCKET_NAME = "{bucket_name}"
AWS_REGION = "{region}"

# SETUP INSTRUCTIONS:
# 1. Create AWS Account: https://aws.amazon.com
# 2. Go to S3 console and create a bucket
# 3. Go to IAM -> Users -> Create New User for this app
# 4. Attach "AmazonS3FullAccess" policy to the user
# 5. Generate access keys and update them in Settings
# 6. DO NOT commit this file to GitHub (it's in .gitignore)
"""
        with open('aws_config.py', 'w', encoding='utf-8') as f:
            f.write(config_content)
        return True, "AWS configuration saved successfully"
    except Exception as e:
        return False, f"Failed to save config: {str(e)}"


def test_aws_connection():
    """
    Test if AWS S3 connection is working
    Returns (success: bool, message: str)
    """
    if not AWS_CONFIGURED:
        return False, "AWS not configured"
    
    try:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        # Try to list buckets as a connection test
        s3_client.list_buckets()
        return True, "✓ AWS connection successful!"
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'InvalidAccessKeyId':
            return False, "Invalid AWS Access Key ID"
        elif error_code == 'SignatureDoesNotMatch':
            return False, "Invalid AWS Secret Access Key"
        else:
            return False, f"AWS Error: {error_code}"
    except Exception as e:
        return False, f"Connection failed: {str(e)}"


# SMS Configuration (loaded safely)
try:
    from sms_config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER
    SMS_CONFIGURED = bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER)
except ImportError:
    SMS_CONFIGURED = False
    TWILIO_ACCOUNT_SID = ""
    TWILIO_AUTH_TOKEN = ""
    TWILIO_PHONE_NUMBER = ""


def get_sms_config():
    """
    Read SMS configuration from sms_config.py
    Returns dict with keys: account_sid, auth_token, phone_number
    """
    try:
        from sms_config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER
        return {
            'account_sid': TWILIO_ACCOUNT_SID,
            'auth_token': TWILIO_AUTH_TOKEN,
            'phone_number': TWILIO_PHONE_NUMBER
        }
    except ImportError:
        return {
            'account_sid': '',
            'auth_token': '',
            'phone_number': ''
        }


def save_sms_config(account_sid, auth_token, phone_number):
    """
    Save SMS configuration to sms_config.py
    Returns (success: bool, message: str)
    """
    try:
        config_content = f"""# Twilio SMS Configuration
# Get these values from https://www.twilio.com/console

TWILIO_ACCOUNT_SID = "{account_sid}"
TWILIO_AUTH_TOKEN = "{auth_token}"
TWILIO_PHONE_NUMBER = "{phone_number}"

# SETUP INSTRUCTIONS:
# 1. Create a Twilio account: https://www.twilio.com/console
# 2. Get your Account SID and Auth Token from dashboard
# 3. Get a Twilio phone number (or use trial number)
# 4. Update values above
# 5. DO NOT commit this file to GitHub (it's in .gitignore)
"""
        with open('sms_config.py', 'w', encoding='utf-8') as f:
            f.write(config_content)
        return True, "SMS configuration saved successfully"
    except Exception as e:
        return False, f"Failed to save SMS config: {str(e)}"


def test_sms_connection():
    """
    Test if Twilio SMS connection is working
    Returns (success: bool, message: str)
    """
    if not SMS_CONFIGURED:
        return False, "SMS not configured"
    
    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        # Try to get account info as a connection test
        account = client.api.accounts.get()
        return True, f"✓ SMS connection successful! Account: {account.friendly_name}"
    except ImportError:
        return False, "Twilio library not installed. Run: pip install twilio"
    except Exception as e:
        return False, f"SMS connection failed: {str(e)}"


def send_sms(phone_number, message):
    """
    Send SMS message using Twilio
    Returns (success: bool, message: str, sms_sid: str)
    """
    if not SMS_CONFIGURED:
        return False, "SMS not configured", None
    
    try:
        from twilio.rest import Client
        from twilio.base.exceptions import TwilioRestException
    except ImportError:
        return False, "Twilio library not installed. Run: pip install twilio", None
    
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        
        # Format phone number (ensure it starts with +)
        if not phone_number.startswith('+'):
            phone_number = '+' + phone_number
        
        message_obj = client.messages.create(
            body=message,
            from_=TWILIO_PHONE_NUMBER,
            to=phone_number
        )
        
        # Log SMS to database
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sms_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone_number TEXT,
                message TEXT,
                sms_sid TEXT,
                status TEXT,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            INSERT INTO sms_log (phone_number, message, sms_sid, status)
            VALUES (?, ?, ?, ?)
        """, (phone_number, message, message_obj.sid, message_obj.status))
        conn.commit()
        conn.close()
        
        return True, f"✓ SMS sent successfully (SID: {message_obj.sid})", message_obj.sid
    
    except TwilioRestException as e:
        return False, f"Twilio Error: {e.msg}", None
    except Exception as e:
        return False, f"SMS send failed: {str(e)}", None


def get_sms_log():
    """
    Get SMS sending history
    Returns list of SMS records
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, phone_number, message, status, sent_at
            FROM sms_log
            ORDER BY sent_at DESC
            LIMIT 50
        """)
        records = cursor.fetchall()
        conn.close()
        return records
    except Exception:
        return []


# ==================== VISIT TRACKING ====================

def log_visit(customer_id, service="", notes="", visit_date=None):
    """
    Log a customer visit
    Returns (success: bool, message: str)
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Normalize and set visit_date; allow passing older visit dates for testing
        def _normalize_date(s):
            if not s:
                return None
            s = s.strip()
            s = s.replace('/', '-').replace('.', '-')
            parts = s.split('-')
            if len(parts) != 3:
                raise ValueError('Invalid date format')
            # detect yyyy-mm-dd
            if len(parts[0]) == 4 and parts[0].isdigit():
                y = parts[0]; m = parts[1]; d = parts[2]
            else:
                d = parts[0]; m = parts[1]; y = parts[2]
            if not (y.isdigit() and m.isdigit() and d.isdigit()):
                raise ValueError('Invalid date parts')
            yi = int(y); mi = int(m); di = int(d)
            if yi < 1900 or yi > 9999: raise ValueError('Invalid year')
            if mi < 1 or mi > 12: raise ValueError('Invalid month')
            if di < 1 or di > 31: raise ValueError('Invalid day')
            return f"{di}-{mi}-{yi}"

        if visit_date:
            visit_date_norm = _normalize_date(visit_date)
        else:
            visit_date_norm = datetime.datetime.now().strftime('%d-%m-%Y')
        
        # Insert visit record
        cursor.execute("""
            INSERT INTO visits (customer_id, visit_date, service, notes)
            VALUES (?, ?, ?, ?)
        """, (customer_id, visit_date_norm, service, notes))
        
        # Update customer's last_visit and visit_count
        cursor.execute("SELECT visit_count, last_visit FROM customers WHERE id = ?", (customer_id,))
        result = cursor.fetchone()
        current_count = result[0] if result else 0
        current_last = result[1] if result and len(result) > 1 else None
        
        # Update last_visit to the most recent date between existing and the new visit
        try:
            if current_last:
                old_dt = datetime.datetime.strptime(current_last, '%d-%m-%Y')
                new_dt = datetime.datetime.strptime(visit_date_norm, '%d-%m-%Y')
                most_recent = visit_date_norm if new_dt >= old_dt else current_last
            else:
                most_recent = visit_date_norm
        except ValueError:
            most_recent = visit_date_norm

        cursor.execute("""
            UPDATE customers 
            SET last_visit = ?, visit_count = ?
            WHERE id = ?
        """, (most_recent, current_count + 1, customer_id))
        
        conn.commit()
        conn.close()
        
        # Recalculate average visit frequency (after commit to avoid lock)
        update_visit_frequency(customer_id)
        
        return True, f"✓ Κλείσιμο visit καταγράφηκε"
    except Exception as e:
        return False, f"Error logging visit: {str(e)}"


def update_visit_frequency(customer_id):
    """
    Calculate average days between visits for a customer
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get all visits then sort them chronologically by parsing the date strings
        cursor.execute("""
            SELECT visit_date FROM visits 
            WHERE customer_id = ?
        """, (customer_id,))
        raw_visits = cursor.fetchall()
        visits = []
        for r in raw_visits:
            try:
                dt = datetime.datetime.strptime(r[0], '%d-%m-%Y')
                visits.append((dt, r[0]))
            except Exception:
                continue
        # sort by datetime ascending
        visits.sort(key=lambda x: x[0])
        
        if len(visits) < 2:
            # Not enough data to calculate frequency
            conn.close()
            return
        
        # Calculate average days between visits
        total_days = 0
        for i in range(1, len(visits)):
            try:
                date1 = visits[i-1][0]
                date2 = visits[i][0]
                diff = (date2 - date1).days
                if diff > 0:
                    total_days += diff
            except ValueError:
                continue
        
        avg_frequency = total_days // (len(visits) - 1) if len(visits) > 1 else 0
        
        cursor.execute("""
            UPDATE customers SET avg_visit_frequency = ?
            WHERE id = ?
        """, (avg_frequency, customer_id))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error updating frequency: {e}")


def get_visit_history(customer_id):
    """
    Get all visits for a customer
    Returns list of visit records (id, customer_id, visit_date, service, notes)
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, customer_id, visit_date, service, notes
            FROM visits
            WHERE customer_id = ?
        """, (customer_id,))
        raw = cursor.fetchall()
        # Sort by visit_date descending
        records = []
        for row in raw:
            try:
                dt = datetime.datetime.strptime(row[2], '%d-%m-%Y')
                records.append((dt, row))
            except Exception:
                # if parse fails, place at the end
                records.append((datetime.datetime.min, row))
        records.sort(key=lambda x: x[0], reverse=True)
        visits = [r[1] for r in records]
        conn.close()
        return visits
    except Exception as e:
        print(f"Error in get_visit_history: {e}")
        return []


def get_due_for_visit(days_threshold=30):
    """
    Get customers due for a visit (based on their frequency)
    Returns list of full customer records for customers who should visit soon
    Includes customers with visit_count >= 1 where days_since_last_visit >= avg_visit_frequency (or if no frequency yet, use threshold)
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, seq, full_name, phone, birthdate, last_visit, service, visit_count, avg_visit_frequency
            FROM customers
            WHERE visit_count > 0
            ORDER BY last_visit ASC
        """)
        
        customers = cursor.fetchall()
        conn.close()
        
        due_customers = []
        today = datetime.datetime.now()
        
        for cust in customers:
            cust_id, seq, name, phone, birthdate, last_visit, service, visit_count, avg_freq = cust
            
            if not last_visit:
                continue
            
            try:
                last_visit_date = datetime.datetime.strptime(last_visit, '%d-%m-%Y')
                days_since = (today - last_visit_date).days
                
                # If customer has established frequency, use it; otherwise use threshold
                threshold = avg_freq if avg_freq and avg_freq > 0 else days_threshold
                
                # If days since last visit >= threshold, customer is due
                if days_since >= threshold:
                    due_customers.append(cust)
            except ValueError:
                continue
        
        return due_customers
    except Exception as e:
        print(f"Error in get_due_for_visit: {e}")
        return []


def get_customer_analytics():
    """
    Get analytics data for dashboard
    Returns dict with analytics - full customer records for both top and at-risk
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Total customers
        cursor.execute("SELECT COUNT(*) FROM customers")
        total_customers = cursor.fetchone()[0]
        
        # Customers with visits
        cursor.execute("SELECT COUNT(*) FROM customers WHERE visit_count > 0")
        active_customers = cursor.fetchone()[0]
        
        # Most frequent customers (top 5) - return full customer record
        cursor.execute("""
            SELECT id, seq, full_name, phone, birthdate, last_visit, service, visit_count, avg_visit_frequency
            FROM customers
            WHERE visit_count > 0
            ORDER BY visit_count DESC
            LIMIT 5
        """)
        top_customers = cursor.fetchall()
        
        # Least frequent (at-risk) customers - return full customer record
        cursor.execute("""
            SELECT id, seq, full_name, phone, birthdate, last_visit, service, visit_count, avg_visit_frequency
            FROM customers
            WHERE visit_count > 0
            ORDER BY last_visit ASC
            LIMIT 5
        """)
        at_risk = cursor.fetchall()
        
        # Average visit frequency
        cursor.execute("SELECT AVG(avg_visit_frequency) FROM customers WHERE avg_visit_frequency > 0")
        avg_freq_result = cursor.fetchone()[0]
        avg_frequency = int(avg_freq_result) if avg_freq_result else 0
        
        conn.close()
        
        return {
            'total_customers': total_customers,
            'active_customers': active_customers,
            'inactive_customers': total_customers - active_customers,
            'top_customers': top_customers,
            'at_risk': at_risk,
            'avg_frequency': avg_frequency
        }
    except Exception as e:
        print(f"Error in get_customer_analytics: {e}")
        return {}


# Δημιουργεί τον πίνακα όταν γίνεται import
create_table()
