import streamlit as st
import requests
import time
from collections import defaultdict, namedtuple

# Constants
API_URL = 'https://api.github.com'
HEADER = {'Accept': 'application/vnd.github.v3+json'}
Repository = namedtuple('Repository', ['name', 'is_fork'])

def is_public_email(email):
    """
    Returns True only if the email is a real personal/external email.
    Explicitly excludes all GitHub system and noreply addresses.
    """
    if not email:
        return False
    email = email.lower()
    # Exclude addresses containing 'noreply' or ending with '@github.com'
    if 'noreply' in email or email.endswith('@github.com'):
        return False
    return True

def get_repos(username, token=None):
    headers = HEADER.copy()
    if token:
        headers['Authorization'] = f'token {token}'
    
    repos = []
    page = 1
    while True:
        url = f"{API_URL}/users/{username}/repos?per_page=100&page={page}"
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            return repos, response.json().get('message', 'Error')
        
        data = response.json()
        if not data: break
        
        for repo in data:
            repos.append(Repository(name=repo['name'], is_fork=repo['fork']))
        
        if len(data) < 100: break
        page += 1
    return repos, None
 
def scan_repository(username, repo_name, token=None):
    headers = HEADER.copy()
    if token: 
        headers['Authorization'] = f'token {token}'
    
    emails_found = defaultdict(set)
    page = 1
    while True:
        url = f"{API_URL}/repos/{username}/{repo_name}/commits?per_page=100&page={page}"
        response = requests.get(url, headers=headers)
        
        # Handle Rate Limiting gracefully
        if response.status_code == 403:
            st.warning("Rate limit reached. Please provide a token or wait 60 minutes.")
            break
        if response.status_code != 200:
            break
            
        commits = response.json()
        if not commits or not isinstance(commits, list): break
        
        for c_wrapper in commits:
            author_data = c_wrapper.get('author')
            if author_data and author_data.get('login', '').lower() == username.lower():
                commit = c_wrapper.get('commit', {})
                
                for role in ['author', 'committer']:
                    user_info = commit.get(role, {})
                    email = user_info.get('email')
                    if email:
                        emails_found[email].add(user_info.get('name', ''))
                        # STOP SEARCH ONLY IF: It's a real personal email (not GitHub)
                        if is_public_email(email):
                            return emails_found, True
        
        if len(commits) < 100: break
        page += 1
    return emails_found, False

# --- Streamlit UI ---
st.set_page_config(page_title="GitHub Email Finder", page_icon="🔍")
st.title("🔍 GitHub Exposed Email Finder")
st.markdown("Scanning for **true personal emails**. GitHub system/noreply addresses will be ignored.")

col1, col2 = st.columns([3, 2])
with col1:
    username = st.text_input("GitHub Username", placeholder="e.g. octocat")
with col2:
    token = st.text_input("Personal Access Token (Optional)", type="password", help="Significantly increases search limits.")

if st.button("Start Search", type="primary"):
    if not username:
        st.error("Please enter a username.")
    else:
        with st.status(f"Searching for real email for {username}...", expanded=True) as status:
            status.write("Checking repositories...")
            repos, err = get_repos(username, token)
            
            if err:
                st.error(f"GitHub API Error: {err}")
                status.update(label="Search Failed", state="error")
            elif not repos:
                st.warning("No public repositories found.")
                status.update(label="Scan Complete", state="complete")
            else:
                final_emails = defaultdict(set)
                found_true_personal = False
                
                # Sort repos so newest/original repos are checked first
                for repo in repos:
                    status.write(f"Scanning `{repo.name}`...")
                    repo_emails, is_personal = scan_repository(username, repo.name, token)
                    
                    for email, names in repo_emails.items():
                        final_emails[email].update(names)
                    
                    if is_personal:
                        found_true_personal = True
                        status.write("✅ **Real personal email identified! Stopping.**")
                        break
                
                status.update(label="Scan Finished" if found_true_personal else "Scan Complete (No personal email found)", 
                             state="complete")

                st.divider()
                if final_emails:
                    st.subheader("Results")
                    for email, names in final_emails.items():
                        name_list = "; ".join(filter(None, names))
                        if is_public_email(email):
                            st.success(f"**{email}** (Personal Email) — {name_list}")
                        else:
                            # Still show them, but label as system emails
                            st.info(f"{email} (GitHub System/No-Reply) — {name_list}")
                else:
                    st.info("No emails found.")