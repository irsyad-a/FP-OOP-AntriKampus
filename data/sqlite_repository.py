"""Implementasi QueueRepository memakai SQLite."""
import sqlite3
from contextlib import contextmanager

from data.repository import QueueRepository
from model.ticket import Ticket

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_number TEXT NOT NULL UNIQUE,
    customer_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('WAITING', 'SERVING', 'DONE')),
    created_at TEXT NOT NULL,
    called_at TEXT,
    completed_at TEXT
)
"""
FIFO = "ORDER BY created_at, id"


class SQLiteQueueRepository(QueueRepository):
    def __init__(self, db_path):
        self.db_path = db_path
        self.initialize()

    @contextmanager
    def _connect(self):
        # Satu koneksi per operasi agar aman dipakai banyak thread
        conn = sqlite3.connect(self.db_path, timeout=5)
        conn.row_factory = sqlite3.Row
        try:
            with conn:  # commit jika sukses, rollback jika error
                yield conn
        finally:
            conn.close()

    def initialize(self):
        with self._connect() as conn:
            conn.execute(SCHEMA)

    def _select(self, clause, params=()):
        with self._connect() as conn:
            rows = conn.execute(f"SELECT * FROM tickets {clause}", params).fetchall()
        return [Ticket(**dict(row)) for row in rows]

    def save_ticket(self, ticket):
        with self._connect() as conn:
            # Nomor dibuat dari id, jadi isi nomor sementara dulu.
            # Keduanya berada dalam satu transaksi.
            cursor = conn.execute(
                "INSERT INTO tickets (ticket_number, customer_name, status, created_at) "
                "VALUES ('PENDING', ?, ?, ?)",
                (ticket.customer_name, ticket.status, ticket.created_at))
            number = f"Q{cursor.lastrowid:04d}"
            conn.execute("UPDATE tickets SET ticket_number = ? WHERE id = ?",
                         (number, cursor.lastrowid))
        ticket.id = cursor.lastrowid
        ticket.ticket_number = number
        return ticket

    def find_ticket(self, ticket_number):
        found = self._select("WHERE ticket_number = ?", (ticket_number,))
        return found[0] if found else None

    def get_all_tickets(self):
        return self._select(FIFO)

    def get_next_waiting(self):
        found = self._select(f"WHERE status = 'WAITING' {FIFO} LIMIT 1")
        return found[0] if found else None

    def get_serving(self):
        found = self._select("WHERE status = 'SERVING'")
        return found[0] if found else None

    def update_status(self, ticket_number, status, timestamp):
        column = {"SERVING": "called_at", "DONE": "completed_at"}[status]
        with self._connect() as conn:
            conn.execute(
                f"UPDATE tickets SET status = ?, {column} = ? WHERE ticket_number = ?",
                (status, timestamp, ticket_number))
        return self.find_ticket(ticket_number)
