CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer');
CREATE TABLE IF NOT EXISTS vehicles (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, make TEXT NOT NULL, model TEXT NOT NULL, year TEXT NOT NULL, registration TEXT NOT NULL, FOREIGN KEY(user_id) REFERENCES users(id));
CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, description TEXT NOT NULL, duration TEXT NOT NULL, price TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS offers (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT NOT NULL, badge TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS appointments (id INTEGER PRIMARY KEY AUTOINCREMENT, vehicle_id INTEGER NOT NULL, service_id INTEGER NOT NULL, appointment_date TEXT NOT NULL, appointment_time TEXT NOT NULL, notes TEXT, status TEXT NOT NULL, FOREIGN KEY(vehicle_id) REFERENCES vehicles(id), FOREIGN KEY(service_id) REFERENCES services(id));
CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at TEXT NOT NULL DEFAULT (datetime('now', '+4 hours')),
    user_id INTEGER,
    actor_name TEXT NOT NULL,
    action TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS activity_log_time ON activity_log(id DESC);
CREATE TABLE IF NOT EXISTS customer_service_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at TEXT NOT NULL DEFAULT (datetime('now', '+4 hours')),
    customer_id INTEGER NOT NULL,
    customer_name TEXT NOT NULL,
    appointment_id INTEGER NOT NULL,
    service_name TEXT NOT NULL,
    vehicle TEXT NOT NULL,
    appointment_date TEXT NOT NULL,
    appointment_time TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    next_service_date TEXT
);
