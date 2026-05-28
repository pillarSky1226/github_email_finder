# GitHub Email Finder

GitHub Email Finder is a Python-based tool that scans public GitHub repositories and commit history to discover publicly exposed email addresses associated with GitHub users.

The project includes:

* A modern Streamlit web interface
* A command-line scanner
* SQLite-based archive management
* CSV export functionality

---

## Features

* Scan GitHub users for exposed commit emails
* Automatically archive scanned usernames
* Store discovered email records separately
* Download results as CSV
* Ignore GitHub noreply emails
* Optional GitHub token support
* Scan all repositories or a specific repository
* Fork repository filtering
* Simple and lightweight setup

---

## Installation

Clone the repository:

```bash id="4op80t"
git clone https://github.com/loony1028/github_eamil_finder.git
cd github_eamil_finder
```

Install dependencies:

```bash id="spnpk3"
pip install -r requirements.txt
```

---

## Requirements

* Python 3.8+
* Internet connection
* Optional GitHub Personal Access Token

---

## Running the Web App

Start the Streamlit interface:

```bash id="j7pn13"
streamlit run app.py
```

The application will open in your browser.

---

## Running the CLI Scanner

Basic usage:

```bash id="r6l5ns"
python script.py -u github_username
```

Scan a specific repository:

```bash id="ofk0vk"
python script.py -u github_username -r repository_name
```

Use GitHub token:

```bash id="dgrr0p"
python script.py -u github_username -t YOUR_GITHUB_TOKEN
```

Ignore forked repositories:

```bash id="76ljdf"
python script.py -u github_username --no-forks
```

Enable verbose mode:

```bash id="bdq3xh"
python script.py -u github_username -v
```

---

## Database Files

The project automatically creates two SQLite database files:

| File                 | Purpose                  |
| -------------------- | ------------------------ |
| `scanned_users.db`   | Stores scanned usernames |
| `detected_emails.db` | Stores discovered emails |

---

## CSV Export

The Streamlit app allows exporting discovered email records as a CSV file.

---

## GitHub Token

Using a GitHub token is recommended to avoid API rate limits.

Generate one here:

[https://github.com/settings/tokens](https://github.com/settings/tokens)

No special permissions are required.

---

## Repository

GitHub Repository:
[https://github.com/loony1028/github_eamil_finder](https://github.com/loony1028/github_eamil_finder)

---

## Disclaimer

This tool only scans publicly available GitHub data.
Use responsibly and respect privacy and GitHub's Terms of Service.

---

## License

MIT License
