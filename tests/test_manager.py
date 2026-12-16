import unittest

from network.protocol import QueueError
from tests.helpers import temp_manager


class ManagerTest(unittest.TestCase):
    def setUp(self):
        self.manager, _ = temp_manager(self)

    def assertCode(self, code, function, *args):
        with self.assertRaises(QueueError) as caught:
            function(*args)
        self.assertEqual(caught.exception.code, code)

    def test_name_rules(self):
        self.assertCode("VALIDATION_ERROR", self.manager.create_ticket, "   ")
        self.assertCode("VALIDATION_ERROR", self.manager.create_ticket, "a" * 51)
        self.assertEqual(self.manager.create_ticket(" Andi ").customer_name, "Andi")

    def test_fifo_and_single_serving(self):
        for name in ("Andi", "Budi"):
            self.manager.create_ticket(name)
        self.assertEqual(self.manager.call_next().ticket_number, "Q0001")
        self.assertCode("ALREADY_SERVING", self.manager.call_next)
        self.assertCode("INVALID_STATUS", self.manager.complete_ticket, "Q0002")
        self.manager.complete_ticket("Q0001")
        self.assertCode("NO_ACTIVE_TICKET", self.manager.complete_ticket, "Q0001")
        self.assertEqual(self.manager.call_next().ticket_number, "Q0002")

    def test_position_and_estimate(self):
        for name in ("Andi", "Budi", "Citra"):
            self.manager.create_ticket(name)
        self.assertEqual(self.manager.get_position("Q0003")[1:], (3, 10))
        self.manager.call_next()
        self.assertEqual(self.manager.get_position("Q0003")[1:], (2, 10))
        self.assertEqual(self.manager.get_position("Q0001")[1:], (0, 0))

    def test_empty_and_missing(self):
        self.assertCode("QUEUE_EMPTY", self.manager.call_next)
        self.assertCode("NOT_FOUND", self.manager.get_ticket, "Q9999")


if __name__ == "__main__":
    unittest.main()
