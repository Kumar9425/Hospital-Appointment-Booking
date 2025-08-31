import cx_Oracle
import getpass
from datetime import datetime, date
import hashlib

# ---------- Utility Functions ----------

def hash_password(password):
    """Return SHA-256 hashed password."""
    return hashlib.sha256(password.encode()).hexdigest()

def connect_to_db():
    print("Enter Oracle DB connection details.")
    username = input("DB username: ")
    password = getpass.getpass("DB password: ")
    host = input("DB host (default: localhost): ") or "localhost"
    port = input("DB port (default: 1521): ") or "1521"
    service = input("DB service name/SID (e.g. XEPDB1 or xe): ")

    dsn = cx_Oracle.makedsn(host, port, service_name=service)
    try:
        conn = cx_Oracle.connect(user=username, password=password, dsn=dsn)
        print("✅ Connected to the database successfully.")
        return conn
    except cx_Oracle.DatabaseError as e:
        print("❌ Database connection failed:", e)
        exit(1)

def ensure_sample_doctors(cursor, conn):
    """Insert sample doctors if table is empty."""
    try:
        cursor.execute("SELECT COUNT(*) FROM doctors")
    except cx_Oracle.DatabaseError:
        print("❌ 'doctors' table not found. Please create tables before running.")
        return

    count = cursor.fetchone()[0]
    if count == 0:
        doctors = [
            ("Dr. Priya", "Cardiology", "Mon, Wed, Fri"),
            ("Dr. Arjun", "Dermatology", "Tue, Thu"),
            ("Dr. Meena", "Neurology", "Mon, Thu, Sat"),
        ]
        cursor.executemany(
            "INSERT INTO doctors (name, specialization, available_days) VALUES (:1, :2, :3)",
            doctors
        )
        conn.commit()
        print("✅ Inserted sample doctors.")

# ---------- Authentication ----------

def register_user(cursor, conn):
    username = input("Enter username: ")
    password = getpass.getpass("Enter password: ")
    hashed_pwd = hash_password(password)

    try:
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (:1, :2)",
            (username, hashed_pwd)
        )
        conn.commit()
        print("✅ User registered successfully.")
    except cx_Oracle.IntegrityError:
        print("❌ Username already exists.")

def login_user(cursor):
    username = input("Enter username: ")
    password = getpass.getpass("Enter password: ")
    hashed_pwd = hash_password(password)

    cursor.execute(
        "SELECT user_id FROM users WHERE username = :1 AND password = :2",
        (username, hashed_pwd)
    )
    row = cursor.fetchone()
    return row[0] if row else None

# ---------- Booking System ----------

def view_doctors(cursor):
    cursor.execute("SELECT doctor_id, name, specialization, available_days FROM doctors")
    doctors = cursor.fetchall()
    if not doctors:
        print("⚠ No doctors available.")
    for doctor_id, name, specialization, days in doctors:
        print(f"{doctor_id}. {name} ({specialization}) - Available: {days}")

def book_appointment(cursor, conn, user_id):
    view_doctors(cursor)
    try:
        doctor_id = int(input("Enter doctor ID to book: "))
        cursor.execute("SELECT COUNT(*) FROM doctors WHERE doctor_id = :1", (doctor_id,))
        if cursor.fetchone()[0] == 0:
            print("❌ Invalid doctor ID.")
            return

        date_str = input("Enter appointment date (YYYY-MM-DD): ")
        appointment_date = datetime.strptime(date_str, "%Y-%m-%d").date()

        if appointment_date < date.today():
            print("❌ Appointment date cannot be in the past.")
            return

        cursor.execute(
            "INSERT INTO appointments (user_id, doctor_id, appointment_date) VALUES (:1, :2, :3)",
            (user_id, doctor_id, appointment_date)
        )
        conn.commit()
        print("✅ Appointment booked successfully.")

    except ValueError:
        print("❌ Invalid date format. Please use YYYY-MM-DD.")

# ---------- Main Program ----------

def main():
    conn = connect_to_db()
    cursor = conn.cursor()
    ensure_sample_doctors(cursor, conn)

    while True:
        print("\n=== Hospital Booking System ===")
        print("1. Register")
        print("2. Login")
        print("3. Exit")
        choice = input("Enter choice: ")

        if choice == "1":
            register_user(cursor, conn)
        elif choice == "2":
            user_id = login_user(cursor)
            if user_id:
                print("✅ Login successful!")
                while True:
                    print("\n1. View Doctors")
                    print("2. Book Appointment")
                    print("3. Logout")
                    sub_choice = input("Enter choice: ")

                    if sub_choice == "1":
                        view_doctors(cursor)
                    elif sub_choice == "2":
                        book_appointment(cursor, conn, user_id)
                    elif sub_choice == "3":
                        break
                    else:
                        print("❌ Invalid choice.")
            else:
                print("❌ Invalid credentials.")
        elif choice == "3":
            print("👋 Exiting program.")
            break
        else:
            print("❌ Invalid choice.")

    conn.close()

if __name__ == "__main__":
    main()
