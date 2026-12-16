import json
import socket
import threading
import unittest

from network.server import QueueServer
from tests.helpers import temp_manager


class ServerCase(unittest.TestCase):
    """Menyalakan server nyata pada port acak untuk setiap tes."""

    def setUp(self):
        manager, _ = temp_manager(self)
        self.server = QueueServer(manager, "uji-pin", host="127.0.0.1", port=0)
        ready = threading.Event()
        thread = threading.Thread(target=self.server.start_server, args=(ready,))
        thread.start()
        self.assertTrue(ready.wait(2))
        self.addCleanup(thread.join)
        self.addCleanup(self.server.stop_server)

    def send_raw(self, data):
        with socket.create_connection(("127.0.0.1", self.server.port), timeout=5) as sock:
            sock.sendall(data)
            return json.loads(sock.makefile("rb").readline())

    def send(self, **request):
        return self.send_raw((json.dumps(request) + "\n").encode())
