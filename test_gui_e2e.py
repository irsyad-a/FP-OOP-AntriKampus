"""AntriKampus supplementary real-server and Tkinter smoke/regression tests.

Run from the project root: python test_gui_e2e.py
Results are written to gui_test_results.txt in the project root.
No third-party dependencies. Uses only fictional names, temporary databases,
loopback TCP on ephemeral ports, and automated dialog responses.
"""
import datetime
import importlib
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
# Also support the original source files that used unqualified imports.
for directory in (ROOT, *(ROOT / part for part in
                          ("data", "logic", "model", "network", "gui"))):
    if str(directory) not in sys.path:
        sys.path.append(str(directory))

from data.sqlite_repository import SQLiteQueueRepository
from logic.queue_manager import QueueManager
from network.client import QueueClient, ClientConnectionError
from network.server import QueueServer

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    from gui.app import QueueGUI
    TK_IMPORT_ERROR = None
except ModuleNotFoundError as error:
    if error.name not in ("tkinter", "_tkinter"):
        raise
    TK_IMPORT_ERROR = str(error)

PIN = "gui-test-only"
ALICE = "Test Student One"
BOB = "Test Student Two"
CAROL = "Test Student Three"


class RealServerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="antrikampus-e2e-")
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "test.db"
        self.start_server()

    def start_server(self):
        self.repo = SQLiteQueueRepository(str(self.db))
        self.server = QueueServer(QueueManager(self.repo), PIN,
                                  host="127.0.0.1", port=0)
        ready = threading.Event()
        self.thread = threading.Thread(target=self.server.start_server,
                                       args=(ready,), daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)
        self.assertTrue(ready.wait(3), "Real server did not become ready")
        self.client = QueueClient(host="127.0.0.1", port=self.server.port,
                                  timeout=2)

    def stop_server(self):
        self.server.stop_server()
        self.thread.join(3)
        self.assertFalse(self.thread.is_alive(), "Server thread did not stop")

    def request(self, **request):
        response = self.client.send_request(request)
        self.assertIs(response.get("ok"), True, response)
        return response

    def take(self, name):
        return self.request(cmd="TAKE_TICKET", name=name)["ticket_number"]

    def public_queue(self):
        return self.request(cmd="GET_QUEUE", role="STUDENT")

    def staff_queue(self):
        return self.request(cmd="GET_QUEUE", role="STAFF", staff_pin=PIN)

    def call(self):
        return self.request(cmd="CALL_NEXT", staff_pin=PIN)["ticket_number"]

    def complete(self, number):
        return self.request(cmd="COMPLETE_TICKET", staff_pin=PIN,
                            ticket_number=number)


class TestActualClientServer(RealServerTest):
    def test_real_client_lifecycle(self):
        """Actual QueueClient -> actual QueueServer -> temporary SQLite."""
        self.assertEqual(self.request(cmd="PING"), {"ok": True, "reply": "PONG"})
        first, second = self.take(ALICE), self.take(BOB)
        self.assertNotEqual(first, second)
        queue = self.public_queue()
        self.assertEqual([t["ticket_number"] for t in queue["waiting_tickets"]],
                         [first, second])
        self.assertEqual(queue["waiting_count"], 2)
        self.assertNotIn("customer_name", str(queue))
        self.assertEqual(self.staff_queue()["waiting_tickets"][0]["customer_name"],
                         ALICE)
        self.assertEqual(self.call(), first)
        self.assertEqual(self.request(cmd="GET_TICKET", ticket_number=first)["status"],
                         "SERVING")
        self.complete(first)
        self.assertEqual(self.request(cmd="GET_TICKET", ticket_number=first)["status"],
                         "DONE")
        self.assertIsNone(self.public_queue()["current_ticket"])
        self.assertEqual(self.repo.find_ticket(second).status, "WAITING")

    def test_real_client_server_down_and_recovery(self):
        """Stop real server; detect connection failure; reopen same test database."""
        number = self.take(ALICE)
        self.stop_server()
        with self.assertRaises(ClientConnectionError):
            self.client.send_request({"cmd": "PING"})
        self.start_server()  # new ephemeral endpoint, same temporary DB
        self.assertEqual(self.request(cmd="GET_TICKET", ticket_number=number)["status"],
                         "WAITING")

    def test_loopback_latency_diagnostic(self):
        """20 read requests over loopback; diagnostic only, NOT a LAN test."""
        first, second, third = self.take(ALICE), self.take(BOB), self.take(CAROL)
        self.call()
        times = []
        for _ in range(20):
            start = time.perf_counter()
            response = self.public_queue()
            times.append((time.perf_counter() - start) * 1000)
            self.assertEqual(response["current_ticket"]["ticket_number"], first)
            self.assertEqual([t["ticket_number"] for t in response["waiting_tickets"]],
                             [second, third])
        print(f"\nLOOPBACK GET_QUEUE: n={len(times)}, "
              f"min={min(times):.3f} ms, mean={sum(times)/len(times):.3f} ms, "
              f"max={max(times):.3f} ms, over_1000ms="
              f"{sum(t > 1000 for t in times)}", flush=True)
        self.assertLessEqual(max(times), 1000, "Loopback target exceeded")


@unittest.skipIf(TK_IMPORT_ERROR is not None, "Tkinter is unavailable")
class TestGUI(RealServerTest):
    def setUp(self):
        super().setUp()
        try:
            self.app = QueueGUI(client=self.client)
        except tk.TclError as error:
            if "display" in str(error).lower():
                self.skipTest(f"No graphical desktop: {error}")
            raise
        self.addCleanup(self.app.destroy)
        self.callback_errors = []
        self.app.report_callback_exception = self.capture_callback_error
        self.dialogs = []
        # Prevent modal windows from blocking the automated runner.
        for method in ("showinfo", "showwarning", "showerror", "askyesno"):
            def record(title, message, *args, _method=method, **kwargs):
                self.dialogs.append((_method, str(title), str(message)))
                return True if _method == "askyesno" else "ok"
            patcher = patch.object(messagebox, method, side_effect=record)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.app.update()

    def capture_callback_error(self, exc_type, value, tb):
        self.callback_errors.append("".join(traceback.format_exception(exc_type, value, tb)))

    def check_callbacks(self):
        self.assertFalse(self.callback_errors, "\n".join(self.callback_errors))

    def page(self, name):
        self.app.nav_buttons[name].invoke()
        self.app.update()
        self.check_callbacks()
        self.assertEqual(self.app.current_page, name)
        return self.app.content.winfo_children()[0]

    def wait_idle(self, timeout=6):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.app.update()
            self.check_callbacks()
            if all(not b.instate(["disabled"]) for b in self.app.nav_buttons.values()):
                return
            time.sleep(0.025)
        self.fail("GUI action/navigation controls did not return to idle")

    def descendants(self, widget):
        for child in widget.winfo_children():
            yield child
            yield from self.descendants(child)

    def click(self, view, label):
        buttons = [w for w in self.descendants(view)
                   if isinstance(w, ttk.Button) and str(w.cget("text")) == label]
        self.assertEqual(len(buttons), 1, f"Button not uniquely found: {label}")
        self.assertFalse(buttons[0].instate(["disabled"]), f"Disabled: {label}")
        buttons[0].invoke()
        self.wait_idle()

    def student_take(self, view, name):
        view.name_var.set(name)
        self.click(view, "Ambil Nomor")
        number = view.new_ticket_var.get()
        self.assertRegex(number, r"^Q[0-9]{4,}$")
        self.assertEqual(view.ticket_var.get(), number)
        self.assertIn("WAITING", view.status_var.get())
        self.assertEqual(self.repo.find_ticket(number).customer_name, name)
        self.assertEqual(self.repo.find_ticket(number).status, "WAITING")
        return number

    def lookup(self, view, number, status, position, estimate):
        view.ticket_var.set(number)
        self.click(view, "Cek Status")
        text = view.status_var.get()
        self.assertIn(f"Status: {status}", text)
        self.assertIn(f"Posisi: {position}", text)
        self.assertIn(f"Estimasi: {estimate}", text)

    def staff_refresh(self, pin=PIN):
        view = self.page("staff")
        view.pin_var.set(pin)
        self.click(view, "Refresh")
        return view

    def staff_rows(self, view):
        return [tuple(view.queue_table.item(item, "values"))
                for item in view.queue_table.get_children()]

    def test_G01_student_take_ticket(self):
        """G-01: create ticket using actual Student button and verify database."""
        view = self.page("student")
        number = self.student_take(view, ALICE)
        self.assertEqual(self.app.last_ticket_number, number)
        self.assertEqual(self.app.connection_text.get(), "Server terhubung")

    def test_G02_invalid_student_names(self):
        """G-02: blank and whitespace-only names never create records."""
        view = self.page("student")
        for name in ("", "   "):
            with self.subTest(name=repr(name)):
                self.dialogs.clear()
                view.name_var.set(name)
                self.click(view, "Ambil Nomor")
                self.assertTrue(any(d[0] == "showwarning" for d in self.dialogs))
                self.assertEqual(self.public_queue()["waiting_count"], 0)
                self.assertEqual(view.new_ticket_var.get(), "-")

    def test_G03_student_lookup_states(self):
        """G-03: WAITING position/estimate, SERVING 0/0 and DONE dash values."""
        first, second, third = self.take(ALICE), self.take(BOB), self.take(CAROL)
        self.call()
        view = self.page("student")
        self.lookup(view, third, "WAITING", "2", "10 menit")
        self.lookup(view, first, "SERVING", "0", "0 menit")
        self.complete(first)
        self.lookup(view, first, "DONE", "-", "-")
        self.assertEqual(self.repo.find_ticket(second).status, "WAITING")

    def test_G04_G12_staff_table_visible_and_rows(self):
        """G-04/G-12: real rows and actual mapped staff table geometry."""
        first, second = self.take(ALICE), self.take(BOB)
        view = self.staff_refresh()
        self.assertEqual(self.staff_rows(view),
                         [(first, ALICE, "WAITING"), (second, BOB, "WAITING")])
        self.assertEqual(view.count_var.get(), "Jumlah menunggu: 2")
        self.assertIsNone(view.active_ticket)
        self.app.update()
        self.assertTrue(view.queue_table.winfo_ismapped(),
                        "Staff waiting table has correct data but is not mapped "
                        "(check geometry management of its parent frame)")
        self.assertGreater(view.queue_table.winfo_height(), 1)

    def test_G05_G12_wrong_pin_and_privacy(self):
        """G-05/G-12: valid staff data cleared on PIN change; rejected requests."""
        first = self.take(ALICE)
        view = self.staff_refresh()
        self.assertEqual(self.staff_rows(view), [(first, ALICE, "WAITING")])
        view.pin_var.set("wrong-pin")
        self.assertEqual(self.staff_rows(view), [])
        self.dialogs.clear()
        self.click(view, "Refresh")
        self.assertTrue(any(d[0] == "showwarning" for d in self.dialogs))
        self.assertEqual(self.staff_rows(view), [])
        self.assertIsNone(view.active_ticket)
        self.dialogs.clear()
        self.click(view, "Panggil Berikutnya")
        self.assertTrue(any(d[0] == "showwarning" for d in self.dialogs))
        self.assertEqual(self.repo.find_ticket(first).status, "WAITING")

    def test_G06_G07_real_gui_lifecycle(self):
        """G-06/G-07: clicks in GUI drive FIFO, reject double-call, finish."""
        student = self.page("student")
        first = self.student_take(student, ALICE)
        second = self.student_take(student, BOB)
        staff = self.staff_refresh()
        self.click(staff, "Panggil Berikutnya")
        self.assertEqual(staff.active_ticket, first)
        self.assertEqual(self.repo.find_ticket(first).status, "SERVING")
        self.dialogs.clear()
        self.click(staff, "Panggil Berikutnya")
        self.assertTrue(any(d[0] == "showwarning" for d in self.dialogs))
        self.assertEqual(self.repo.find_ticket(second).status, "WAITING")
        student = self.page("student")
        self.click(student, "Refresh")
        self.assertIn(first, student.queue_var.get())
        self.lookup(student, first, "SERVING", "0", "0 menit")
        staff = self.staff_refresh()
        self.click(staff, "Selesaikan")  # dialog is answered Yes by the runner
        self.assertTrue(any(d[0] == "askyesno" for d in self.dialogs))
        self.assertIsNone(staff.active_ticket)
        self.assertEqual(self.repo.find_ticket(first).status, "DONE")
        self.assertEqual(self.repo.find_ticket(second).status, "WAITING")
        student = self.page("student")
        self.lookup(student, first, "DONE", "-", "-")
        staff = self.staff_refresh()
        self.click(staff, "Panggil Berikutnya")
        self.assertEqual(staff.active_ticket, second)

    def test_G09_G10_display_snapshot(self):
        """G-09/G-10: public display current/count/FIFO, idle and completed."""
        display = self.page("display")
        self.click(display, "Refresh")
        self.assertEqual(display.current_var.get(), "-")
        self.assertEqual(display.count_var.get(), "0")
        first, second, third = self.take(ALICE), self.take(BOB), self.take(CAROL)
        self.click(display, "Refresh")
        self.assertEqual(display.current_var.get(), "-")
        self.assertEqual(display.count_var.get(), "3")
        self.call()
        self.click(display, "Refresh")
        self.assertEqual(display.current_var.get(), first)
        self.assertEqual(display.count_var.get(), "2")
        self.assertEqual(display.waiting_list.get(0, tk.END), (second, third))
        self.assertNotIn(ALICE, str(display.waiting_list.get(0, tk.END)))
        self.assertNotIn(BOB, str(display.waiting_list.get(0, tk.END)))
        self.complete(first)
        self.call()
        self.complete(second)
        self.call()
        self.complete(third)
        self.click(display, "Refresh")
        self.assertEqual(display.current_var.get(), "-")
        self.assertEqual(display.count_var.get(), "0")
        self.assertNotIn(first, display.waiting_list.get(0, tk.END))
        self.assertNotIn(second, display.waiting_list.get(0, tk.END))
        self.assertNotIn(third, display.waiting_list.get(0, tk.END))

    def test_G11_display_server_down(self):
        """G-11: populated public display detects real server outage safely."""
        first = self.take(ALICE)
        self.call()
        display = self.page("display")
        self.click(display, "Refresh")
        self.assertEqual(display.current_var.get(), first)
        self.stop_server()
        self.click(display, "Refresh")
        self.assertEqual(self.app.connection_text.get(), "Server tidak dapat dihubungi")
        self.assertNotIn("berhasil", display.info_var.get().lower())
        self.assertNotEqual(display.current_var.get(), first,
                            "Previous serving ticket was not cleared after outage")
        self.start_server()  # new ephemeral endpoint, same temporary DB
        self.app.client = self.client
        self.click(display, "Refresh")
        self.assertEqual(display.current_var.get(), first)
        self.assertEqual(self.app.connection_text.get(), "Server terhubung")

    def test_G13_student_server_down(self):
        """G-13: student sees error feedback and can refresh after recovery."""
        first = self.take(ALICE)
        view = self.page("student")
        self.click(view, "Refresh")
        self.lookup(view, first, "WAITING", "1", "0 menit")
        self.stop_server()
        self.dialogs.clear()
        self.click(view, "Refresh")
        self.assertTrue(any(d[0] == "showerror" for d in self.dialogs))
        self.assertEqual(self.app.connection_text.get(), "Server tidak dapat dihubungi")
        print(f"\nG-13 after outage: queue={view.queue_var.get()!r}; "
              f"ticket={view.status_var.get()!r}", flush=True)
        self.start_server()
        self.app.client = self.client
        second = self.take(BOB)
        self.click(view, "Refresh")
        self.assertEqual(view.queue_list.get(0, tk.END), (first, second))
        self.assertEqual(self.app.connection_text.get(), "Server terhubung")

    def test_G14_navigation_and_session_memory(self):
        """G-14 subset: recreated pages retain student number, not staff PIN."""
        student = self.page("student")
        first = self.student_take(student, ALICE)
        self.staff_refresh()
        self.page("display")
        staff = self.page("staff")
        self.assertEqual(staff.pin_var.get(), "")
        student = self.page("student")
        self.assertEqual(student.ticket_var.get(), first)


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, value):
        for stream in self.streams:
            stream.write(value)
            stream.flush()
        return len(value)

    def flush(self):
        for stream in self.streams:
            stream.flush()


def git_details():
    try:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       text=True, stderr=subprocess.DEVNULL).strip()
        changes = subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT,
            text=True, stderr=subprocess.DEVNULL).strip()
        return head, changes or "(no tracked changes reported)"
    except (OSError, subprocess.CalledProcessError):
        return "(unavailable)", "(unknown)"


if __name__ == "__main__":
    # No external server or production DB is used, even if one is running.
    # The file includes test metadata, observed results and callback tracebacks.
    output = ROOT / "gui_test_results.txt"
    original_stdout, original_stderr = sys.stdout, sys.stderr
    head, changes = git_details()
    with output.open("w", encoding="utf-8") as log:
        sys.stdout = sys.stderr = Tee(original_stdout, log)
        try:
            print("AntriKampus supplementary smoke/regression test")
            print("Date:", datetime.datetime.now().astimezone().isoformat())
            print("OS:", platform.platform())
            print("Python:", platform.python_version())
            print("Git HEAD:", head)
            print("Tracked working-tree changes:", changes)
            print("Network: 127.0.0.1, ephemeral port; temporary SQLite")
            print("Dialogs: intercepted; confirmation automatically accepted.")
            print("Automated GUI checks are not a substitute for visual/usability or LAN tests.")
            suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
            result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
            print(f"SUMMARY: total={result.testsRun}, failures={len(result.failures)}, "
                  f"errors={len(result.errors)}, skipped={len(result.skipped)}, "
                  f"passed={result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped)}")
            status = 0 if result.wasSuccessful() else 1
        finally:
            sys.stdout, sys.stderr = original_stdout, original_stderr
    print("Results saved to:", output)
    sys.exit(status)
