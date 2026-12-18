import socket
import unittest

from threading import Thread
from unittest.mock import Mock, patch

from network.client import (
    QueueClient,
    ClientConnectionError,
    ClientProtocolError
)

from tests.stub_server import StubServer

class TestQueueClientIntegration(unittest.TestCase):

    def setUp(self):

        self.server = StubServer(("127.0.0.1", 0))

        self.addCleanup(self.server.server_close)

        self.server_thread = Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.01},
            daemon=True
        )

        self.server_thread.start()

        self.addCleanup(self.server_thread.join, 3)
        self.addCleanup(self.server.shutdown)

        host, port = self.server.server_address

        self.client = QueueClient(
            host=host,
            port=port,
            timeout=2.0
        )

        self.staff_pin = "1234"


    def take_ticket(self, name):

        return self.client.send_request({
            "cmd": "TAKE_TICKET",
            "name": name
        })


    def get_queue(self):

        return self.client.send_request({
            "cmd": "GET_QUEUE",
            "role": "STUDENT"
        })


    def get_ticket(self, number):

        return self.client.send_request({
            "cmd": "GET_TICKET",
            "ticket_number": number
        })


    def test_ping(self):

        response = self.client.send_request({
            "cmd": "PING"
        })

        self.assertTrue(response["ok"])

        self.assertEqual(
            response["reply"],
            "PONG"
        )


    def test_empty_queue(self):

        response = self.get_queue()

        self.assertTrue(response["ok"])

        self.assertIsNone(
            response["current_ticket"]
        )

        self.assertEqual(
            response["waiting_count"],
            0
        )

        self.assertEqual(
            response["waiting_tickets"],
            []
        )


    def test_take_ticket(self):

        first = self.take_ticket("Andi")
        second = self.take_ticket("Budi")

        self.assertTrue(first["ok"])
        self.assertTrue(second["ok"])

        self.assertEqual(
            first["ticket_number"],
            "Q0001"
        )

        self.assertEqual(
            second["ticket_number"],
            "Q0002"
        )

        self.assertEqual(
            first["status"],
            "WAITING"
        )

        self.assertEqual(
            second["status"],
            "WAITING"
        )

        queue = self.get_queue()

        self.assertEqual(
            queue["waiting_count"],
            2
        )


    def test_invalid_name(self):

        invalid_names = [
            "",
            "   ",
            "A" * 51
        ]

        for name in invalid_names:

            with self.subTest(name=name):

                response = self.take_ticket(name)

                self.assertFalse(response["ok"])

                self.assertEqual(
                    response["error"],
                    "VALIDATION_ERROR"
                )

        queue = self.get_queue()

        self.assertEqual(
            queue["waiting_count"],
            0
        )


    def test_student_privacy(self):

        self.take_ticket("Andi")

        student_response = self.get_queue()

        student_ticket = (
            student_response["waiting_tickets"][0]
        )

        self.assertNotIn(
            "customer_name",
            student_ticket
        )

        staff_response = self.client.send_request({
            "cmd": "GET_QUEUE",
            "role": "STAFF",
            "staff_pin": self.staff_pin
        })

        self.assertTrue(staff_response["ok"])

        staff_ticket = (
            staff_response["waiting_tickets"][0]
        )

        self.assertEqual(
            staff_ticket["customer_name"],
            "Andi"
        )


    def test_invalid_staff_pin(self):

        self.take_ticket("Andi")

        response = self.client.send_request({
            "cmd": "GET_QUEUE",
            "role": "STAFF",
            "staff_pin": "0000"
        })

        self.assertFalse(response["ok"])

        self.assertEqual(
            response["error"],
            "NOT_AUTHORIZED"
        )

        response = self.client.send_request({
            "cmd": "CALL_NEXT",
            "staff_pin": "0000"
        })

        self.assertFalse(response["ok"])

        self.assertEqual(
            response["error"],
            "NOT_AUTHORIZED"
        )

        queue = self.get_queue()

        self.assertIsNone(queue["current_ticket"])

        self.assertEqual(
            queue["waiting_count"],
            1
        )


    def test_fifo_lifecycle(self):

        first = self.take_ticket("Andi")
        second = self.take_ticket("Budi")

        first_number = first["ticket_number"]
        second_number = second["ticket_number"]

        called = self.client.send_request({
            "cmd": "CALL_NEXT",
            "staff_pin": self.staff_pin
        })

        self.assertTrue(called["ok"])

        self.assertEqual(
            called["ticket_number"],
            first_number
        )

        self.assertEqual(
            called["status"],
            "SERVING"
        )

        second_status = self.get_ticket(
            second_number
        )

        self.assertEqual(
            second_status["position"],
            1
        )

        self.assertEqual(
            second_status["estimated_wait_minutes"],
            5
        )

        blocked = self.client.send_request({
            "cmd": "CALL_NEXT",
            "staff_pin": self.staff_pin
        })

        self.assertFalse(blocked["ok"])

        self.assertEqual(
            blocked["error"],
            "ALREADY_SERVING"
        )

        completed = self.client.send_request({
            "cmd": "COMPLETE_TICKET",
            "staff_pin": self.staff_pin,
            "ticket_number": first_number
        })

        self.assertTrue(completed["ok"])

        self.assertEqual(
            completed["status"],
            "DONE"
        )

        ticket = self.get_ticket(first_number)

        self.assertEqual(
            ticket["status"],
            "DONE"
        )

        self.assertIsNone(ticket["position"])

        self.assertIsNone(
            ticket["estimated_wait_minutes"]
        )

        next_ticket = self.client.send_request({
            "cmd": "CALL_NEXT",
            "staff_pin": self.staff_pin
        })

        self.assertTrue(next_ticket["ok"])

        self.assertEqual(
            next_ticket["ticket_number"],
            second_number
        )


    def test_ticket_not_found(self):

        response = self.get_ticket("Q9999")

        self.assertFalse(response["ok"])

        self.assertEqual(
            response["error"],
            "NOT_FOUND"
        )


    def test_unknown_command(self):

        response = self.client.send_request({
            "cmd": "INVALID_COMMAND"
        })

        self.assertFalse(response["ok"])

        self.assertEqual(
            response["error"],
            "UNKNOWN_COMMAND"
        )


class TestQueueClientProtocol(unittest.TestCase):

    def setUp(self):

        self.client = QueueClient()


    def test_fragmented_response(self):

        connection = Mock()

        connection.recv.side_effect = [
            b'{"ok": ',
            b'true, "reply": ',
            b'"PONG"}',
            b'\n'
        ]

        response = self.client.receive_response(
            connection
        )

        self.assertTrue(response["ok"])

        self.assertEqual(
            response["reply"],
            "PONG"
        )


    def test_invalid_json_response(self):

        connection = Mock()

        connection.recv.return_value = (
            b'INVALID JSON\n'
        )

        with self.assertRaises(ClientProtocolError):

            self.client.receive_response(connection)


    def test_missing_newline(self):

        connection = Mock()

        connection.recv.side_effect = [
            b'{"ok": true}',
            b''
        ]

        with self.assertRaises(ClientProtocolError):

            self.client.receive_response(connection)


    def test_invalid_ok_field(self):

        connection = Mock()

        connection.recv.return_value = (
            b'{"ok": "true"}\n'
        )

        with self.assertRaises(ClientProtocolError):

            self.client.receive_response(connection)


    def test_oversized_request(self):

        request = {
            "cmd": "TAKE_TICKET",
            "name": "A" * 5000
        }

        with self.assertRaises(ClientProtocolError):

            self.client.encode_request(request)


    def test_connection_timeout(self):

        with patch(
            "network.client.socket.create_connection",
            side_effect=socket.timeout("Timeout")
        ):

            with self.assertRaises(
                ClientConnectionError
            ):

                self.client.send_request({
                    "cmd": "PING"
                })


    def test_connection_refused(self):

        with patch(
            "network.client.socket.create_connection",
            side_effect=ConnectionRefusedError()
        ):

            with self.assertRaises(
                ClientConnectionError
            ):

                self.client.send_request({
                    "cmd": "PING"
                })


if __name__ == "__main__":
    unittest.main(verbosity=2)