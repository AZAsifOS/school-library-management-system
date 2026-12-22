# School Library Desk
A clean, responsive school library management web app built with Python, Flask and SQLite.

## Highlights
- Librarian demo login
- Overview dashboard with collection, student, issue and overdue metrics
- Book catalogue: add, search, stock count and safe deletion
- Student directory: register and search students
- Circulation: issue books, set due dates and record returns
- Automatic availability calculation and overdue highlighting
- Reports: overdue list, popular titles and circulation totals
- Responsive layout with a calm editorial design and seeded demo records

## Run locally
1. Install Python 3.10+
2. Open a terminal in this folder
3. Create and activate a virtual environment:
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Run: `python app.py`
6. Open `http://127.0.0.1:5000`

## Demo login
- Username: `librarian`
- Password: `library123`

## Notes before public deployment
This is a portfolio/demo application. Before deploying publicly, replace the demo authentication with secure hashed user accounts, set a strong secret key using environment variables, enable HTTPS, add CSRF protection and database backup/restore controls, and review privacy requirements before storing real student data.
