"""Abstraksi penyimpanan: hanya daftar operasi, tanpa SQL."""
from abc import ABC, abstractmethod


class QueueRepository(ABC):
    @abstractmethod
    def save_ticket(self, ticket):
        """Simpan tiket baru, isi id dan ticket_number, lalu kembalikan."""

    @abstractmethod
    def find_ticket(self, ticket_number):
        """Kembalikan Ticket, atau None jika tidak ada."""

    @abstractmethod
    def get_all_tickets(self):
        """Semua tiket, urut FIFO."""

    @abstractmethod
    def get_next_waiting(self):
        """Tiket WAITING paling awal, atau None."""

    @abstractmethod
    def get_serving(self):
        """Tiket SERVING, atau None."""

    @abstractmethod
    def update_status(self, ticket_number, status, timestamp):
        """Ubah status, catat waktunya, lalu kembalikan tiket terbaru."""
