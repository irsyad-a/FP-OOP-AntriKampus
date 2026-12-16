import unittest
from concurrent.futures import ThreadPoolExecutor

from tests.server_case import ServerCase


class ConcurrencyTest(ServerCase):
    def test_parallel_tickets_are_unique(self):
        with ThreadPoolExecutor(max_workers=10) as pool:
            responses = list(pool.map(
                lambda i: self.send(cmd="TAKE_TICKET", name=f"Mahasiswa {i}"), range(30)))
        self.assertEqual(len({r["ticket_number"] for r in responses}), 30)

    def test_only_one_call_next_succeeds(self):
        for i in range(10):
            self.send(cmd="TAKE_TICKET", name=f"Mahasiswa {i}")
        with ThreadPoolExecutor(max_workers=10) as pool:
            responses = list(pool.map(
                lambda _: self.send(cmd="CALL_NEXT", staff_pin="uji-pin"), range(10)))
        self.assertEqual(sum(r["ok"] for r in responses), 1)


if __name__ == "__main__":
    unittest.main()
