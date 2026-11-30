-- PawsCare: vet clinic and pet adoption (SQLite). Pet parents, clinic staff, shelter admin.
PRAGMA foreign_keys = ON;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('owner','vet','reception','admin')),
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    color TEXT NOT NULL DEFAULT '#0482B4',
    home_kids INTEGER NOT NULL DEFAULT 0,
    home_dogs INTEGER NOT NULL DEFAULT 0,
    home_cats INTEGER NOT NULL DEFAULT 0,
    home_type TEXT NOT NULL DEFAULT 'house',
    yard INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    created TEXT NOT NULL DEFAULT ''
);

CREATE TABLE pets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    species TEXT NOT NULL CHECK (species IN ('dog','cat','rabbit','bird','other')),
    breed TEXT NOT NULL DEFAULT '',
    sex TEXT NOT NULL DEFAULT 'F',
    birth_date TEXT NOT NULL,
    color TEXT NOT NULL DEFAULT '',
    microchip TEXT NOT NULL DEFAULT '',
    neutered INTEGER NOT NULL DEFAULT 0,
    allergies TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    origin TEXT NOT NULL DEFAULT 'client' CHECK (origin IN ('client','shelter')),
    shelter_status TEXT NOT NULL DEFAULT '' CHECK (shelter_status IN ('','intake','available','pending','adopted','fostered','medical_hold')),
    size TEXT NOT NULL DEFAULT 'medium' CHECK (size IN ('small','medium','large')),
    deceased INTEGER NOT NULL DEFAULT 0,
    created TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_pets_owner ON pets(owner_id);

CREATE TABLE weights (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    on_date TEXT NOT NULL,
    kg REAL NOT NULL CHECK (kg > 0)
);

CREATE TABLE appointment_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    minutes INTEGER NOT NULL,
    color TEXT NOT NULL,
    price REAL NOT NULL DEFAULT 0
);

CREATE TABLE resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('vet','room')),
    user_id INTEGER REFERENCES users(id),
    color TEXT NOT NULL DEFAULT '#0482B4',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    type_id INTEGER NOT NULL REFERENCES appointment_types(id),
    resource_id INTEGER NOT NULL REFERENCES resources(id),
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'booked' CHECK (status IN ('booked','checked_in','in_progress','completed','cancelled','no_show')),
    reason TEXT NOT NULL DEFAULT '',
    late_cancel INTEGER NOT NULL DEFAULT 0,
    booked_by INTEGER REFERENCES users(id),
    created TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_appt_res ON appointments(resource_id, start_at);
CREATE INDEX idx_appt_pet ON appointments(pet_id, start_at);

CREATE TABLE visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id INTEGER REFERENCES appointments(id) ON DELETE SET NULL,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    vet_id INTEGER NOT NULL REFERENCES users(id),
    on_date TEXT NOT NULL,
    subjective TEXT NOT NULL DEFAULT '',
    objective TEXT NOT NULL DEFAULT '',
    assessment TEXT NOT NULL DEFAULT '',
    plan TEXT NOT NULL DEFAULT '',
    weight_kg REAL,
    temp_c REAL,
    heart_rate INTEGER,
    signed INTEGER NOT NULL DEFAULT 0,
    signed_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE diagnoses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER NOT NULL REFERENCES visits(id) ON DELETE CASCADE,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    chronic INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE vaccines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    species TEXT NOT NULL,
    core INTEGER NOT NULL DEFAULT 1,
    interval_days INTEGER NOT NULL,
    price REAL NOT NULL DEFAULT 0
);

CREATE TABLE vaccinations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    vaccine_id INTEGER NOT NULL REFERENCES vaccines(id),
    given_on TEXT NOT NULL,
    next_due TEXT NOT NULL,
    batch TEXT NOT NULL DEFAULT '',
    vet_id INTEGER REFERENCES users(id),
    CHECK (next_due >= given_on)
);

CREATE TABLE medications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    form TEXT NOT NULL DEFAULT 'tablet',
    species TEXT NOT NULL DEFAULT 'dog,cat',
    dose_mg_per_kg REAL NOT NULL,
    unit_mg REAL NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0,
    reorder_level INTEGER NOT NULL DEFAULT 10,
    price REAL NOT NULL DEFAULT 0,
    controlled INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE prescriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER REFERENCES visits(id) ON DELETE SET NULL,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    medication_id INTEGER NOT NULL REFERENCES medications(id),
    vet_id INTEGER NOT NULL REFERENCES users(id),
    dose_mg REAL NOT NULL,
    per_day INTEGER NOT NULL DEFAULT 1,
    days INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    refills_allowed INTEGER NOT NULL DEFAULT 0,
    refills_used INTEGER NOT NULL DEFAULT 0,
    issued_on TEXT NOT NULL,
    instructions TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE refill_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
    requested_by INTEGER NOT NULL REFERENCES users(id),
    requested_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','declined')),
    note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE inventory_moves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medication_id INTEGER NOT NULL REFERENCES medications(id),
    delta INTEGER NOT NULL,
    reason TEXT NOT NULL,
    at TEXT NOT NULL,
    user_id INTEGER REFERENCES users(id)
);

CREATE TABLE lab_tests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT '',
    low REAL NOT NULL,
    high REAL NOT NULL,
    price REAL NOT NULL DEFAULT 0
);

CREATE TABLE lab_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    visit_id INTEGER REFERENCES visits(id) ON DELETE SET NULL,
    test_id INTEGER NOT NULL REFERENCES lab_tests(id),
    ordered_by INTEGER NOT NULL REFERENCES users(id),
    ordered_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ordered' CHECK (status IN ('ordered','resulted')),
    value REAL,
    flag TEXT NOT NULL DEFAULT '',
    resulted_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT 'exam',
    price REAL NOT NULL
);

CREATE TABLE invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    pet_id INTEGER REFERENCES pets(id) ON DELETE SET NULL,
    kind TEXT NOT NULL DEFAULT 'clinic' CHECK (kind IN ('clinic','adoption','boarding')),
    issued_on TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','paid','void')),
    subtotal REAL NOT NULL DEFAULT 0,
    tax REAL NOT NULL DEFAULT 0,
    total REAL NOT NULL DEFAULT 0,
    paid_on TEXT NOT NULL DEFAULT '',
    method TEXT NOT NULL DEFAULT ''
);

CREATE TABLE invoice_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    qty REAL NOT NULL DEFAULT 1,
    unit_price REAL NOT NULL,
    amount REAL NOT NULL
);

CREATE TABLE kennels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    size TEXT NOT NULL CHECK (size IN ('small','medium','large')),
    species TEXT NOT NULL DEFAULT 'dog,cat',
    rate REAL NOT NULL
);

CREATE TABLE stays (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    kennel_id INTEGER NOT NULL REFERENCES kennels(id),
    check_in TEXT NOT NULL,
    check_out TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'booked' CHECK (status IN ('booked','in','out','cancelled')),
    notes TEXT NOT NULL DEFAULT '',
    invoice_id INTEGER REFERENCES invoices(id) ON DELETE SET NULL,
    CHECK (check_out > check_in)
);

CREATE TABLE listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL UNIQUE REFERENCES pets(id) ON DELETE CASCADE,
    headline TEXT NOT NULL DEFAULT '',
    story TEXT NOT NULL DEFAULT '',
    energy TEXT NOT NULL DEFAULT 'medium',
    good_kids INTEGER NOT NULL DEFAULT 1,
    good_dogs INTEGER NOT NULL DEFAULT 1,
    good_cats INTEGER NOT NULL DEFAULT 1,
    needs_yard INTEGER NOT NULL DEFAULT 0,
    fee REAL NOT NULL DEFAULT 0,
    intake_on TEXT NOT NULL,
    featured INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE favorites (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, pet_id)
);

CREATE TABLE applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    applicant_id INTEGER NOT NULL REFERENCES users(id),
    submitted_on TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'submitted' CHECK (stage IN ('submitted','screening','home_check','approved','on_hold','declined','withdrawn','completed')),
    why TEXT NOT NULL DEFAULT '',
    experience TEXT NOT NULL DEFAULT '',
    score INTEGER NOT NULL DEFAULT 0,
    warnings TEXT NOT NULL DEFAULT '',
    home_check_on TEXT NOT NULL DEFAULT '',
    home_check_ok INTEGER,
    decided_by INTEGER REFERENCES users(id),
    decision_note TEXT NOT NULL DEFAULT '',
    invoice_id INTEGER REFERENCES invoices(id) ON DELETE SET NULL
);

CREATE TABLE fosters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    foster_id INTEGER NOT NULL REFERENCES users(id),
    start_on TEXT NOT NULL,
    end_on TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','ended')),
    note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    sender_id INTEGER NOT NULL REFERENCES users(id),
    pet_id INTEGER REFERENCES pets(id) ON DELETE SET NULL,
    body TEXT NOT NULL,
    at TEXT NOT NULL,
    read INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL REFERENCES pets(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    due_on TEXT NOT NULL,
    text TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '',
    link TEXT NOT NULL DEFAULT '',
    created TEXT NOT NULL,
    read INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    actor_id INTEGER,
    action TEXT NOT NULL,
    subject TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT ''
);

CREATE TABLE settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
