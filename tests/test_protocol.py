import socket
import time
import unittest

from tests.server_case import ServerCase


class ProtocolTest(ServerCase):
    def test_ping(self):
        self.assertEqual(self.send(cmd="PING"), {"ok": True, "reply": "PONG"})

    def test_privacy_and_pin(self):
        self.send(cmd="TAKE_TICKET", name="Andi")
        public = self.send(cmd="GET_QUEUE", role="STUDENT")
        self.assertNotIn("customer_name", public["waiting_tickets"][0])
        wrong = self.send(cmd="GET_QUEUE", role="STAFF", staff_pin="salah")
        self.assertEqual(wrong["error"], "NOT_AUTHORIZED")
        staff = self.send(cmd="GET_QUEUE", role="STAFF", staff_pin="uji-pin")
        self.assertEqual(staff["waiting_tickets"][0]["customer_name"], "Andi")

    def test_full_flow(self):
        number = self.send(cmd="TAKE_TICKET", name="Andi")["ticket_number"]
        self.assertEqual(self.send(cmd="CALL_NEXT", staff_pin="uji-pin")["status"], "SERVING")
        done = self.send(cmd="COMPLETE_TICKET", staff_pin="uji-pin", ticket_number=number)
        self.assertEqual(done["status"], "DONE")
        self.assertIsNone(self.send(cmd="GET_TICKET", ticket_number=number)["position"])

    def test_bad_requests(self):
        self.assertEqual(self.send_raw(b"halo\n")["error"], "INVALID_JSON")
        self.assertEqual(self.send_raw(b"[1]\n")["error"], "INVALID_REQUEST")
        self.assertEqual(self.send(cmd="HAPUS")["error"], "UNKNOWN_COMMAND")
        self.assertEqual(self.send(cmd="TAKE_TICKET", name=5)["error"], "INVALID_REQUEST")
        self.assertEqual(self.send_raw(b"a" * 4097 + b"\n")["error"], "REQUEST_TOO_LARGE")

    def test_client_drop_does_not_stop_server(self):
        with self.assertLogs("antrikampus", "WARNING"):
            socket.create_connection(("127.0.0.1", self.server.port)).close()
            self.assertTrue(self.send(cmd="PING")["ok"])
            time.sleep(0.2)


if __name__ == "__main__":
    unittest.main()
