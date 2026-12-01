from getpass import getpass
import re
from datetime import datetime
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
import random
import time
import smtplib
from email.message import EmailMessage


mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="users"
)

print("Connected successfully!")

mycursor = mydb.cursor()

mycursor.execute("""
CREATE TABLE IF NOT EXISTS user_details (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(255)
)
""")

# EMAIL VALIDATION
def validate_email(email):
    pattern = r'^[\w.-]+@[\w.-]+\.\w+$'
    return re.match(pattern, email) is not None


# PHONE VALIDATION
def validate_phone(phone):
    return phone.isdigit() and len(phone) == 10

def validate_password(password):
    if len(password) < 8:
        print("Password must contain at least 8 characters.")
        return False

    if not re.search(r'[A-Z]', password):
        print("Include at least one uppercase letter.")
        return False

    if not re.search(r'[a-z]', password):
        print("Include at least one lowercase letter.")
        return False

    if not re.search(r'\d', password):
        print("Include at least one number.")
        return False

    if not re.search(r'[!@#$%^&*]', password):
        print("Include at least one special character.")
        return False

    return True

def signup():
    name = input("Enter your name: ")
    email = input("Enter your email: ")
    phone = input("Enter phone number: ").strip()
    dob = input("Enter date of birth (YYYY-MM-DD): ").strip()
    while True:
            password = getpass("Create password: ")
            if validate_password(password):
                break
            print("Please create a valid password again.")

    if not all([name, email, password, phone, dob]):
        print("All fields are required!")
        return

    if not validate_email(email):
        print("Invalid email address!")
        return

    if not validate_phone(phone):
        print("Enter a valid 10-digit phone number!")
        return

    try:
        datetime.strptime(dob, "%Y-%m-%d")
    except ValueError:
        print("Invalid date! Use YYYY-MM-DD.")
        return

    if not validate_password(password):
        return

    while True:
        confirm_password = getpass("Confirm password: ")

        if password == confirm_password:
            break

        print("Passwords do not match! Try again.")

    hashed_password = generate_password_hash(password)

    sql = """
    INSERT INTO user_details
    (name, email, phone, date_of_birth, password)
    VALUES (%s, %s, %s, %s, %s)
    """

    values = (
        name, email, phone, dob, hashed_password
    )

    try:
        mycursor.execute(sql, values)
        mydb.commit()
        print("\nRegistration successful!")

    except mysql.connector.IntegrityError:
        mydb.rollback()
        print("Username or email already exists!")

    except mysql.connector.Error as err:
        mydb.rollback()
        print("Database error:", err)


SENDER_EMAIL = "keerthanaachandru2005@gmail.com"
SENDER_PASSWORD = "vxoajmcuhatzmxuk"

def send_otp(receiver_email, otp):

    msg = EmailMessage()

    msg["Subject"] = "Password Reset OTP"
    msg["From"] = SENDER_EMAIL
    msg["To"] = receiver_email

    msg.set_content(
        f"""
        Hello,

        Your password reset OTP is: {otp}

        This OTP is valid for 2 minutes.

        If you did not request this, ignore this email.
        """
    )

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)

        return True

    except Exception as err:
        print("Unable to send email:", err)
        return False

def forgot_password():

    print("\nFORGOT PASSWORD")

    email = input("Enter your registered email: ").strip()

    # Check whether email exists
    sql = "SELECT id FROM user_details WHERE email = %s"

    try:
        mycursor.execute(sql, (email,))
        user = mycursor.fetchone()

        if not user:
            print("No account found with this email!")
            return

        # Generate 6-digit OTP
        otp = str(random.randint(100000, 999999))

        # Send OTP
        if not send_otp(email, otp):
            return

        print("\nOTP sent successfully to your email.")

        # OTP expiry time
        expiry_time = time.time() + 120

        for attempt in range(3):

            entered_otp = input("Enter the OTP: ").strip()

            if time.time() > expiry_time:
                print("OTP expired! Please request a new one.")
                return

            if entered_otp == otp:
                print("OTP verified successfully!")
                break

            print("Incorrect OTP!")

        else:
            print("Maximum OTP attempts reached.")
            return

        while True:

            new_password = getpass("Enter new password: ")

            if not validate_password(new_password):
                continue

            confirm_password = getpass("Confirm new password: ")

            if new_password != confirm_password:
                print("Passwords do not match!")
                continue

            break

        # Hash the new password
        hashed_password = generate_password_hash(new_password)

        # Update database
        update_sql = """
        UPDATE user_details
        SET password = %s
        WHERE email = %s
        """

        mycursor.execute(update_sql, (hashed_password, email))
        mydb.commit()

        print("\nPassword reset successful!")

    except mysql.connector.Error as err:
        mydb.rollback()
        print("Database error:", err)
def create_user():
    name = input("Enter name: ")
    email = input("Enter email: ")
    password = input("Enter password: ")

    sql = """
    INSERT INTO user_details (name, email, password)
    VALUES (%s, %s, %s)
    """

    values = (name, email, password)

    try:
        mycursor.execute(sql, values)
        mydb.commit()
        print("User added successfully!")

    except mysql.connector.Error as err:
        mydb.rollback()
        print("Error:", err)

def read_users():
    mycursor.execute(
        "SELECT id, name, email FROM user_details"
    )

    records = mycursor.fetchall()

    if records:
        for user in records:
            print(user)
    else:
        print("No users found!")

def update_user():
    user_id = input("Enter user ID to update: ")
    new_name = input("Enter new name: ")
    new_email = input("Enter new email: ")

    sql = """
    UPDATE user_details
    SET name = %s, email = %s
    WHERE id = %s
    """

    values = (new_name, new_email, user_id)

    try:
        mycursor.execute(sql, values)
        mydb.commit()

        if mycursor.rowcount > 0:
            print("User updated successfully!")
        else:
            print("User ID not found!")

    except mysql.connector.Error as err:
        mydb.rollback()
        print("Error:", err)

def delete_user():
    user_id = input("Enter user ID to delete: ")

    sql = "DELETE FROM user_details WHERE id = %s"

    mycursor.execute(sql, (user_id,))
    mydb.commit()

    if mycursor.rowcount > 0:
        print("User deleted successfully!")
    else:
        print("User ID not found!")

def signin():

    print("\n========== SIGNIN ==========")

    email = input("Enter your email: ").strip()
    password = getpass("Enter your password: ")

    sql = """
    SELECT name, email, password
    FROM user_details
    WHERE email = %s
    """

    try:
        mycursor.execute(sql, (email,))
        user = mycursor.fetchone()

        if user:

            stored_password = user[2]

            if check_password_hash(stored_password, password):
                print("\nLogin successful!")
                print("Welcome,", user[0])

            else:
                print("Incorrect password!")

        else:
            print("Email not registered!")

    except mysql.connector.Error as err:
        print("Database error:", err)

# def signup():
#     print("\nSIGNUP")

#     name = input("Enter your name: ")
#     email = input("Enter your email: ")
#     password = getpass("Create your password: ")

#     if not name.strip() or not email.strip() or not password:
#         print("All fields are required!")
#         return

#     sql = """
#     INSERT INTO user_details (name, email, password)
#     VALUES (%s, %s, %s)
#     """

#     values = (name, email, password)

#     try:
#         mycursor.execute(sql, values)
#         mydb.commit()

#         print("Signup successful!")

#     except mysql.connector.IntegrityError:
#         mydb.rollback()
#         print("Email already registered!")

#     except mysql.connector.Error as err:
#         mydb.rollback()
#         print("Database error:", err)

# def signin():
#     print("\nSIGNIN")

#     email = input("Enter your email: ")
#     password = getpass("Enter your password: ")

#     sql = """
#     SELECT * FROM user_details
#     WHERE email = %s AND password = %s
#     """

#     values = (email, password)

#     try:
#         mycursor.execute(sql, values)
#         user = mycursor.fetchone()

#         if user:
#             print("\nLogin successful!")
#             print("Welcome,", user[1])
#         else:
#             print("Invalid email or password!")

#     except mysql.connector.Error as err:
#         print("Database error:", err)

while True:
    print("\n\n\n\n\n1. Signin")
    print("2. Signup")
    print("3. View Users")
    print("4. Update User")
    print("5. Delete User")
    print("6. Forgot Password")
    print("7. Exit")

    choice = input("Enter your choice: ")

    ##if choice == "1":
        ##create_user()

    if choice == "1":
        signin()

    elif choice == "2":
        signup()

    elif choice == "3":
        read_users()

    elif choice == "4":
        update_user()

    elif choice == "5":
        delete_user()

    elif choice =="6":
        forgot_password()

    elif choice == "7":
        print("Exiting program...")
        break

    else:
        print("Invalid choice!")

mycursor.close()
mydb.close()