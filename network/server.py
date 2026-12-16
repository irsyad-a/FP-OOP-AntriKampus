"""TCP server: satu koneksi untuk satu request dan satu response."""
import hmac
import logging
import socket
import threading

from network.protocol import (DEFAULT_PORT, MAX_REQUEST_BYTES, QueueError,
                              decode, encode, error_response)

log = logging.getLogger("antrikampus")


def require_text(request, field):
    value = request.get(field)
    if not isinstance(value, str):
        raise QueueError("INVALID_REQUEST", f"Field '{field}' must be a string")
    return value


def public_view(ticket):
    return {"ticket_number": ticket.ticket_number, "status": ticket.status}


def staff_view(ticket):
    return {**public_view(ticket), "customer_name": ticket.customer_name}


class QueueServer:
    def __init__(self, manager, staff_pin, host="0.0.0.0", port=DEFAULT_PORT,
                 client_timeout=5.0):
        if not staff_pin:
            raise ValueError("Staff PIN must not be empty")
        self.manager = manager
        self.staff_pin = staff_pin
        self.host = host
        self.port = port
        self.client_timeout = client_timeout
        self.running = False
        self._socket = None

    def start_server(self, ready=None):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind((self.host, self.port))
            sock.listen(50)
            sock.settimeout(0.5)  # agar loop bisa memeriksa self.running
            self._socket = sock
            self.port = sock.getsockname()[1]
            self.running = True
            log.info("Server listening on %s:%s", self.host, self.port)
            if ready:
                ready.set()
            while self.running:
                self.accept_connection()

    def accept_connection(self):
        try:
            conn, address = self._socket.accept()
        except socket.timeout:
            return
        threading.Thread(target=self.handle_client, args=(conn, address),
                         daemon=True).start()

    def stop_server(self):
        self.running = False

    def is_valid_staff_pin(self, pin):
        return isinstance(pin, str) and hmac.compare_digest(
            pin.encode("utf-8", "replace"), self.staff_pin.encode("utf-8"))

    def _read_line(self, conn):
        """Kumpulkan byte sampai newline. None jika client terputus."""
        buffer = b""
        while b"\n" not in buffer:
            if len(buffer) > MAX_REQUEST_BYTES:
                break
            chunk = conn.recv(1024)
            if not chunk:
                return None
            buffer += chunk
        line = buffer.split(b"\n", 1)[0]
        if len(line) > MAX_REQUEST_BYTES:
            raise QueueError("REQUEST_TOO_LARGE", "Request exceeds 4096 bytes")
        return line

    def handle_client(self, conn, address):
        with conn:
            try:
                conn.settimeout(self.client_timeout)
                try:
                    line = self._read_line(conn)
                    if line is None:
                        log.warning("Client %s disconnected before sending a request", address)
                        return
                    response = self.process(decode(line))
                except QueueError as error:
                    response = error_response(error.code, error.message)
                except OSError:
                    raise
                except Exception:
                    log.exception("Failed to process request from %s", address)
                    response = error_response("SERVER_ERROR", "Internal server error")
                conn.sendall(encode(response))
            except OSError as error:  # termasuk timeout dan koneksi putus
                log.warning("Connection to client %s lost: %s", address, error)

    def _check_pin(self, request):
        if not self.is_valid_staff_pin(request.get("staff_pin")):
            raise QueueError("NOT_AUTHORIZED", "Staff PIN is invalid")

    def process(self, request):
        """Jalankan satu command dan kembalikan response."""
        command = require_text(request, "cmd")

        if command == "PING":
            return {"ok": True, "reply": "PONG"}

        if command == "TAKE_TICKET":
            ticket = self.manager.create_ticket(require_text(request, "name"))
            return {"ok": True, **public_view(ticket), "created_at": ticket.created_at}

        if command == "GET_QUEUE":
            role = require_text(request, "role")
            if role not in ("STUDENT", "STAFF"):
                raise QueueError("VALIDATION_ERROR", "Role must be STUDENT or STAFF")
            view = public_view
            if role == "STAFF":
                self._check_pin(request)
                view = staff_view
            current, waiting = self.manager.get_queue()
            return {"ok": True,
                    "current_ticket": view(current) if current else None,
                    "waiting_count": len(waiting),
                    "waiting_tickets": [view(t) for t in waiting]}

        if command == "GET_TICKET":
            number = require_text(request, "ticket_number")
            ticket, position, estimate = self.manager.get_position(number)
            return {"ok": True, **public_view(ticket), "position": position,
                    "estimated_wait_minutes": estimate}

        if command == "CALL_NEXT":
            self._check_pin(request)
            ticket = self.manager.call_next()
            return {"ok": True, **staff_view(ticket), "called_at": ticket.called_at}

        if command == "COMPLETE_TICKET":
            self._check_pin(request)
            ticket = self.manager.complete_ticket(require_text(request, "ticket_number"))
            return {"ok": True, **public_view(ticket), "completed_at": ticket.completed_at}

        raise QueueError("UNKNOWN_COMMAND", "Unknown command")
