"""Aturan bisnis antrean."""
import re
import threading
from datetime import datetime

from model.ticket import Ticket
from network.protocol import QueueError

TICKET_PATTERN = re.compile(r"Q[0-9]{4,}")


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


class QueueManager:
    def __init__(self, repository, average_service_minutes=5):
        self.repository = repository
        self.average_service_minutes = average_service_minutes
        # Lock: hanya satu thread yang boleh mengakses antrean dalam satu waktu
        self.lock = threading.Lock()

    def create_ticket(self, name):
        name = name.strip()
        if not 1 <= len(name) <= 50:
            raise QueueError("VALIDATION_ERROR", "Name must be 1-50 characters")
        with self.lock:
            return self.repository.save_ticket(Ticket(name, now()))

    def get_queue(self):
        """Kembalikan (tiket yang dilayani atau None, daftar tiket menunggu)."""
        with self.lock:
            tickets = self.repository.get_all_tickets()
        current = next((t for t in tickets if t.status == "SERVING"), None)
        waiting = [t for t in tickets if t.status == "WAITING"]
        return current, waiting

    def get_ticket(self, ticket_number):
        if not TICKET_PATTERN.fullmatch(ticket_number):
            raise QueueError("VALIDATION_ERROR", "Invalid ticket number format")
        ticket = self.repository.find_ticket(ticket_number)
        if ticket is None:
            raise QueueError("NOT_FOUND", "Ticket number was not found")
        return ticket

    def get_position(self, ticket_number):
        """Kembalikan (tiket, posisi, estimasi menit)."""
        with self.lock:
            ticket = self.get_ticket(ticket_number)
            if ticket.status == "DONE":
                return ticket, None, None
            if ticket.status == "SERVING":
                return ticket, 0, 0
            waiting = [t.ticket_number for t in self.repository.get_all_tickets()
                       if t.status == "WAITING"]
            position = waiting.index(ticket_number) + 1
            serving = 1 if self.repository.get_serving() else 0
            estimate = (position - 1 + serving) * self.average_service_minutes
            return ticket, position, estimate

    def call_next(self):
        # Pemeriksaan dan perubahan berada dalam satu lock (atomik)
        with self.lock:
            if self.repository.get_serving():
                raise QueueError("ALREADY_SERVING", "Complete the active ticket first")
            ticket = self.repository.get_next_waiting()
            if ticket is None:
                raise QueueError("QUEUE_EMPTY", "No ticket is waiting")
            return self.repository.update_status(ticket.ticket_number, "SERVING", now())

    def complete_ticket(self, ticket_number):
        with self.lock:
            ticket = self.get_ticket(ticket_number)
            if ticket.status != "SERVING":
                if self.repository.get_serving() is None:
                    raise QueueError("NO_ACTIVE_TICKET", "No ticket is being served")
                raise QueueError("INVALID_STATUS", "Ticket is not being served")
            return self.repository.update_status(ticket_number, "DONE", now())
