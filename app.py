import streamlit as st
import requests
import sqlite3
import csv
import io
import os
from collections import defaultdict, namedtuple

# Constants
API_URL = 'https://api.github.com'
HEADER = {'Accept': 'application/vnd.github.v3+json'}
Repository = namedtuple('Repository', ['name', 'is_fork'])

# Separate Archive Files
DB_SCANNED = 'scanned_users.db'
DB_DETECTED = 'detected_emails.db'

def init_db():
    """Initialize separate database files for usernames and detected details."""
    conn1 = sqlite3.connect(DB_SCANNED)
    conn1.execute("CREATE TABLE IF NOT EXISTS scanned (username TEXT UNIQUE)")
    conn1.close()

    conn2 = sqlite3.connect(DB_DETECTED)
    cursor2 = conn2.cursor()
    cursor2.execute("""
        CREATE TABLE IF NOT EXISTS detected_emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            personal_email TEXT UNIQUE,
            github_name TEXT,
            github_profile_url TEXT
        )
    """)
    conn2.commit()
    conn2.close()

def save_username_to_archive(username):
    """Save every scanned username to the archive file."""
    conn = sqlite3.connect(DB_SCANNED)
    try:
        conn.execute("INSERT OR IGNORE INTO scanned (username) VALUES (?)", (username.strip().lower(),))
        conn.commit()
    finally:
        conn.close()

def save_detected_to_archive(email, username, name):
    """Save detailed findings (excluding username) to the detected emails file."""
    profile_url = f"https://github.com/{username}"
    conn = sqlite3.connect(DB_DETECTED)
    try:
        conn.execute("""
            INSERT OR IGNORE INTO detected_emails (
                personal_email, github_name, github_profile_url
            ) VALUES (?, ?, ?)
        """, (email, name, profile_url))
        conn.commit()
    finally:
        conn.close()

def is_username_scanned(username):
    """Check if the username has ever been scanned."""
    conn = sqlite3.connect(DB_SCANNED)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM scanned WHERE username = ?", (username.strip().lower(),))
    res = cursor.fetchone()
    conn.close()
    return res is not None

def fetch_scanned_users():
    """Retrieve all usernames from the archive file."""
    conn = sqlite3.connect(DB_SCANNED)
    rows = conn.execute("SELECT username FROM scanned ORDER BY username ASC").fetchall()
    conn.close()
    return [r[0] for r in rows]

def fetch_detected_users():
    """Retrieve found user details (Email, Name, Profile URL)."""
    conn = sqlite3.connect(DB_DETECTED)
    rows = conn.execute("SELECT personal_email, github_name, github_profile_url FROM detected_emails ORDER BY id DESC").fetchall()
    conn.close()
    return rows

def generate_scanned_csv():
    """Convert archived usernames to CSV format."""
    users = fetch_scanned_users()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Archived Usernames"])
    for user in users:
        writer.writerow([user])
    return output.getvalue()

def generate_detected_csv():
    """Convert found user details to CSV format."""
    rows = fetch_detected_users()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Email", "Name", "Profile URL"])
    for r in rows:
        writer.writerow([r[0], r[1], r[2]])
    return output.getvalue()

def reset_detected_db():
    """Clear all records from the detected emails archive."""
    conn = sqlite3.connect(DB_DETECTED)
    try:
        conn.execute("DELETE FROM detected_emails")
        conn.execute("DELETE FROM sqlite_sequence WHERE name='detected_emails'")
        conn.commit()
    finally:
        conn.close()

def is_public_email(email):
    if not email: return False
    email = email.lower()
    return not ('noreply' in email or email.endswith('@github.com'))

def get_repos(username, token=None):
    headers = HEADER.copy()
    if token: headers['Authorization'] = f'token {token}'
    repos = []
    page = 1
    while True:
        url = f"{API_URL}/users/{username}/repos?per_page=100&page={page}"
        response = requests.get(url, headers=headers)
        if response.status_code != 200: return repos, response.json().get('message', 'Error')
        data = response.json()
        if not data: break
        for repo in data:
            repos.append(Repository(name=repo['name'], is_fork=repo['fork']))
        if len(data) < 100: break
        page += 1
    return repos, None

def scan_repository(username, repo_name, token=None):
    headers = HEADER.copy()
    if token: headers['Authorization'] = f'token {token}'
    url = f"{API_URL}/repos/{username}/{repo_name}/commits?per_page=100"
    response = requests.get(url, headers=headers)
    if response.status_code != 200: return None, None, False
    commits = response.json()
    if not commits or not isinstance(commits, list): return None, None, False
    for c_wrapper in commits:
        author_data = c_wrapper.get('author')
        if author_data and author_data.get('login', '').lower() == username.lower():
            commit = c_wrapper.get('commit', {})
            user_info = commit.get('author', {})
            email, name = user_info.get('email'), user_info.get('name', username)
            if email and is_public_email(email): return email, name, True
    return None, None, False

# --- UI ---
st.set_page_config(page_title="GitHub Archive Manager", layout="wide")
init_db()

st.title("📂 GitHub Archive Management")

# --- Stats Section ---
found_data = fetch_detected_users()
archived_usernames = fetch_scanned_users()

c1, c2 = st.columns(2)
c1.metric("Users with Found Emails", len(found_data))
c2.metric("Total Archived Usernames", len(archived_usernames))

# --- Preview Section ---
tab1, tab2 = st.tabs(["✨ Found Users (Emails)", "🗄️ Archived Usernames"])

with tab1:
    if found_data:
        col_dl, col_rs = st.columns([1, 4])
        with col_dl:
            st.download_button(
                label="📥 Download",
                data=generate_detected_csv(),
                file_name="found_github_emails.csv",
                mime="text/csv"
            )
        with col_rs:
            if st.button("🗑️ Clear Archive", type="secondary"):
                reset_detected_db()
                st.success("Archive cleared successfully!")
                st.rerun()
        table_found = [{"#": i, "Email": r[0], "Name": r[1], "Profile URL": r[2]} for i, r in enumerate(found_data, 1)]
        st.table(table_found)
    else:
        st.info("No emails found yet.")

with tab2:
    if archived_usernames:
        st.download_button(
            label="📥 Download List",
            data=generate_scanned_csv(),
            file_name="searched_users.csv",
            mime="text/csv"
        )
        table_archived = [{"#": i, "Username": name} for i, name in enumerate(archived_usernames, 1)]
        st.table(table_archived)
    else:
        st.info("Archive is empty.")

st.divider()

# --- Search Section ---
st.subheader("🔍 Search & Archive")
col_u, col_t = st.columns([3, 2])
username_input = col_u.text_input("Enter GitHub Username", key="single_user")
token = col_t.text_input("Token (Optional)", type="password", key="search_token")

# --- Bulk Upload Section ---
st.subheader("📁 Bulk Upload (.txt)")
uploaded_file = st.file_uploader("Upload a TXT file with usernames (separated by spaces or lines)", type="txt")

if st.button("Process & Archive", type="primary"):
    usernames_to_process = []
    
    # Collect from manual input
    if username_input:
        usernames_to_process.append(username_input.strip())
        
    # Collect from file upload
    if uploaded_file:
        file_contents = uploaded_file.read().decode("utf-8")
        # Split by whitespace (covers spaces, tabs, and newlines)
        file_usernames = file_contents.split()
        usernames_to_process.extend([u.strip() for u in file_usernames if u.strip()])

    if not usernames_to_process:
        st.error("Please enter a username or upload a file.")
    else:
        with st.status("Processing Usernames...") as status:
            for uname in usernames_to_process:
                if is_username_scanned(uname):
                    status.write(f"⏭️ `{uname}` is already in the archive. Skipping...")
                    continue
                
                status.write(f"🔍 Scanning `{uname}`...")
                # Always archive the username first
                save_username_to_archive(uname)
                
                repos, err = get_repos(uname, token)
                if err:
                    status.write(f"❌ Error for `{uname}`: {err}")
                else:
                    found_email, found_name = None, None
                    for repo in repos:
                        status.write(f"  Checking `{uname}/{repo.name}`...")
                        email, name, success = scan_repository(uname, repo.name, token)
                        if success:
                            found_email, found_name = email, name
                            save_detected_to_archive(email, uname, name)
                            break
                    
                    if found_email:
                        status.write(f"✅ Found: {found_name} ({found_email})")
                    else:
                        status.write(f"⚠️ No personal email discovered for `{uname}`.")
            
            st.success("Batch processing complete!")