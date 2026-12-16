"""Menyalakan server AntriKampus."""
import logging
import os
import sys

from data.sqlite_repository import SQLiteQueueRepository
from logic.queue_manager import QueueManager
from network.server import QueueServer


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    pin = os.environ.get("ANTRIKAMPUS_STAFF_PIN")
    if not pin:
        sys.exit("Atur environment variable ANTRIKAMPUS_STAFF_PIN terlebih dahulu.")
    manager = QueueManager(SQLiteQueueRepository("antrikampus.db"))
    server = QueueServer(manager, pin)
    try:
        server.start_server()
    except KeyboardInterrupt:
        server.stop_server()
        logging.info("Server dihentikan")


if __name__ == "__main__":
    main()
