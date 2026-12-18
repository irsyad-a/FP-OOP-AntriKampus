import json
import socketserver

from datetime import datetime



class StubQueue:

    STAFF_PIN = "1234"
    SERVICE_MINUTES = 5

    def __init__(self):

        self.tickets = []
        self.next_number = 1


    def error(self, code, message):

        return {
            "ok": False,
            "error": code,
            "message": message
        }


    def now(self):

        return datetime.now().astimezone().isoformat(
            timespec="seconds"
        )


    def get_waiting(self):

        return [
            ticket
            for ticket in self.tickets
            if ticket["status"] == "WAITING"
        ]


    def get_serving(self):

        return next(
            (
                ticket
                for ticket in self.tickets
                if ticket["status"] == "SERVING"
            ),
            None
        )


    def find_ticket(self, number):

        return next(
            (
                ticket
                for ticket in self.tickets
                if ticket["ticket_number"] == number
            ),
            None
        )


    def ticket_summary(self, ticket, role):

        result = {
            "ticket_number": ticket["ticket_number"],
            "status": ticket["status"]
        }

        if role == "STAFF":

            result["customer_name"] = (
                ticket["customer_name"]
            )

        return result


    def take_ticket(self, request):

        name = request.get("name")

        if not isinstance(name, str):

            return self.error(
                "INVALID_REQUEST",
                "Nama harus berupa string."
            )

        name = name.strip()

        if not name or len(name) > 50:

            return self.error(
                "VALIDATION_ERROR",
                "Nama wajib diisi dan maksimal 50 karakter."
            )

        ticket = {
            "ticket_number": f"Q{self.next_number:04d}",
            "customer_name": name,
            "status": "WAITING",
            "created_at": self.now(),
            "called_at": None,
            "completed_at": None
        }

        self.next_number += 1

        self.tickets.append(ticket)

        return {
            "ok": True,
            "ticket_number": ticket["ticket_number"],
            "status": ticket["status"],
            "created_at": ticket["created_at"]
        }


    def get_queue(self, request):

        role = request.get("role")

        if role not in ("STUDENT", "STAFF"):

            return self.error(
                "INVALID_REQUEST",
                "Role tidak valid."
            )

        current = self.get_serving()
        waiting = self.get_waiting()

        return {
            "ok": True,

            "current_ticket": (
                self.ticket_summary(current, role)
                if current
                else None
            ),

            "waiting_count": len(waiting),

            "waiting_tickets": [
                self.ticket_summary(ticket, role)
                for ticket in waiting
            ]
        }


    def get_ticket(self, request):

        number = request.get("ticket_number")

        if not isinstance(number, str):

            return self.error(
                "INVALID_REQUEST",
                "Nomor tiket harus berupa string."
            )

        ticket = self.find_ticket(number)

        if ticket is None:

            return self.error(
                "NOT_FOUND",
                "Tiket tidak ditemukan."
            )

        status = ticket["status"]

        if status == "WAITING":

            position = (
                self.get_waiting().index(ticket) + 1
            )

            serving_count = int(
                self.get_serving() is not None
            )

            estimate = (
                position - 1 + serving_count
            ) * self.SERVICE_MINUTES

        elif status == "SERVING":

            position = 0
            estimate = 0

        else:

            position = None
            estimate = None

        return {
            "ok": True,
            "ticket_number": number,
            "status": status,
            "position": position,
            "estimated_wait_minutes": estimate
        }


    def call_next(self):

        if self.get_serving() is not None:

            return self.error(
                "ALREADY_SERVING",
                "Selesaikan tiket aktif terlebih dahulu."
            )

        waiting = self.get_waiting()

        if not waiting:

            return self.error(
                "QUEUE_EMPTY",
                "Tidak ada antrean menunggu."
            )

        ticket = waiting[0]

        ticket["status"] = "SERVING"

        ticket["called_at"] = self.now()

        return {
            "ok": True,
            "ticket_number": ticket["ticket_number"],
            "customer_name": ticket["customer_name"],
            "status": ticket["status"],
            "called_at": ticket["called_at"]
        }


    def complete_ticket(self, request):

        number = request.get("ticket_number")

        if not isinstance(number, str):

            return self.error(
                "INVALID_REQUEST",
                "Nomor tiket harus berupa string."
            )

        ticket = self.find_ticket(number)

        if ticket is None:

            return self.error(
                "NOT_FOUND",
                "Tiket tidak ditemukan."
            )

        if self.get_serving() is None:

            return self.error(
                "NO_ACTIVE_TICKET",
                "Tidak ada tiket aktif."
            )

        if ticket["status"] != "SERVING":

            return self.error(
                "INVALID_STATUS",
                "Tiket belum atau tidak sedang dilayani."
            )

        ticket["status"] = "DONE"

        ticket["completed_at"] = self.now()

        return {
            "ok": True,
            "ticket_number": number,
            "status": ticket["status"],
            "completed_at": ticket["completed_at"]
        }


    def process_request(self, request):

        if (
            not isinstance(request, dict)
            or not isinstance(request.get("cmd"), str)
        ):

            return self.error(
                "INVALID_REQUEST",
                "Field cmd harus berupa string."
            )

        cmd = request["cmd"]

        staff_operation = (
            cmd in ("CALL_NEXT", "COMPLETE_TICKET")
            or (
                cmd == "GET_QUEUE"
                and request.get("role") == "STAFF"
            )
        )

        if (
            staff_operation
            and request.get("staff_pin") != self.STAFF_PIN
        ):

            return self.error(
                "NOT_AUTHORIZED",
                "PIN petugas tidak valid."
            )

        if cmd == "PING":

            return {
                "ok": True,
                "reply": "PONG"
            }

        if cmd == "TAKE_TICKET":

            return self.take_ticket(request)

        if cmd == "GET_QUEUE":

            return self.get_queue(request)

        if cmd == "GET_TICKET":

            return self.get_ticket(request)

        if cmd == "CALL_NEXT":

            return self.call_next()

        if cmd == "COMPLETE_TICKET":

            return self.complete_ticket(request)

        return self.error(
            "UNKNOWN_COMMAND",
            "Command tidak dikenal."
        )


class StubRequestHandler(
    socketserver.StreamRequestHandler
):

    def handle(self):

        try:

            self.request.settimeout(5.0)

            line = self.rfile.readline(4098)

            if not line:
                return

            queue = self.server.queue

            if (
                len(line) - int(line.endswith(b"\n"))
                > 4096
            ):

                response = queue.error(
                    "REQUEST_TOO_LARGE",
                    "Request terlalu besar."
                )

            elif not line.endswith(b"\n"):

                response = queue.error(
                    "INVALID_REQUEST",
                    "Delimiter newline tidak ditemukan."
                )

            else:

                try:

                    request = json.loads(
                        line.decode("utf-8")
                    )

                except (
                    UnicodeDecodeError,
                    json.JSONDecodeError
                ):

                    response = queue.error(
                        "INVALID_JSON",
                        "JSON tidak valid."
                    )

                else:

                    response = queue.process_request(
                        request
                    )

            data = json.dumps(
                response,
                ensure_ascii=False
            ).encode("utf-8")

            self.wfile.write(data + b"\n")

        except OSError:

            return


class StubServer(socketserver.TCPServer):

    allow_reuse_address = True

    def __init__(
        self,
        address=("127.0.0.1", 5051)
    ):

        self.queue = StubQueue()

        super().__init__(
            address,
            StubRequestHandler
        )


def main():

    host = "127.0.0.1"
    port = 5051

    with StubServer((host, port)) as server:

        print("AntriKampus Stub Server")
        print(f"Server berjalan di {host}:{port}")
        print("PIN pengujian: 1234")
        print("Tekan Ctrl+C untuk menghentikan server.")

        try:

            server.serve_forever()

        except KeyboardInterrupt:

            print("\nStub server dihentikan.")


if __name__ == "__main__":

    main()