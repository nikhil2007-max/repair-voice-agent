DROP TABLE IF EXISTS schedule, call_responses, waiting_list, visits, technicians, customers;

CREATE TABLE customers (
    id          text PRIMARY KEY,
    name        text NOT NULL,
    do_not_call boolean NOT NULL DEFAULT false
);
CREATE TABLE technicians (id text PRIMARY KEY, name text NOT NULL);
CREATE TABLE visits (
    id          text PRIMARY KEY,
    customer_id text NOT NULL REFERENCES customers,
    visit_date  date NOT NULL,
    slot        text NOT NULL
);
CREATE TABLE waiting_list (
    customer_id    text PRIMARY KEY REFERENCES customers,
    preferred_slot text,
    priority       int NOT NULL
);
CREATE TABLE call_responses (
    customer_id text NOT NULL REFERENCES customers,
    attempt     int  NOT NULL,
    response    text NOT NULL,
    PRIMARY KEY (customer_id, attempt)
);
CREATE TABLE schedule (
    technician_id text NOT NULL REFERENCES technicians,
    visit_date    date NOT NULL,
    slot          text NOT NULL,
    customer_id   text NOT NULL REFERENCES customers,
    status        text NOT NULL CHECK (status IN ('confirmed', 'hold', 'booked')),
    reason        text NOT NULL,
    -- the database itself rejects a double booking
    UNIQUE (technician_id, visit_date, slot),
    UNIQUE (customer_id, visit_date)
);
