import unittest

from data.sqlite_repository import SQLiteQueueRepository
from model.ticket import Ticket
from tests.helpers import temp_manager


class RepositoryTest(unittest.TestCase):
    def test_data_survives_restart(self):
        manager, path = temp_manager(self)
        manager.create_ticket("Andi")
        manager.call_next()
        reopened = SQLiteQueueRepository(path)
        self.assertEqual(reopened.find_ticket("Q0001").status, "SERVING")
        second = reopened.save_ticket(Ticket("Budi", "2026-12-16T09:00:00+07:00"))
        self.assertEqual(second.ticket_number, "Q0002")


if __name__ == "__main__":
    unittest.main()
