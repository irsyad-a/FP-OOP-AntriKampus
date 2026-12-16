import os
import tempfile

from data.sqlite_repository import SQLiteQueueRepository
from logic.queue_manager import QueueManager


def temp_manager(test_case):
    """Manager dengan database sementara yang dihapus setelah tes."""
    folder = tempfile.TemporaryDirectory()
    test_case.addCleanup(folder.cleanup)
    path = os.path.join(folder.name, "test.db")
    return QueueManager(SQLiteQueueRepository(path)), path
