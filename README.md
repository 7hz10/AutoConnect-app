# AutoConnect

AutoConnect is a web-based customer and car dealership service platform built for the Middle East College Diploma Project. Customers register, add their vehicles, view services and offers, and book, reschedule or cancel service appointments. Staff view all bookings, update the service status, set the next recommended service date, and view an activity log and a customer service log.

Built with Python Flask, HTML, CSS and an SQLite database.

## Run the project

1. Install Python 3.
2. Open a terminal in the project folder.
3. Install the requirements:

   ```
   python -m pip install -r requirements.txt
   ```

4. Start the website:

   ```
   python app.py
   ```

5. Open http://127.0.0.1:5000 in a browser.

The database file `autoconnect.db` is included with sample services, offers and a staff account only. If it is missing, it is created automatically when the app starts. Times in the logs are saved in Oman time (UTC+4).

## Staff account (for testing)

- Email: `staff@autoconnect.test`
- Password: `AutoConnect123`

Change this password before using the system anywhere other than a local test.

## Folder structure

- `app.py`: the Flask application (routes, login and database code)
- `schema.sql`: the database tables
- `autoconnect.db`: the starting database (sample data and the test staff account only)
- `templates/`: the HTML pages
- `static/style.css`: the styling
- `requirements.txt`: the Python packages needed
