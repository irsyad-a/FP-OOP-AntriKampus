import tkinter as tk

from tkinter import ttk, messagebox
from threading import Thread
from queue import Queue, Empty

from .styles import Theme


class StaffView(ttk.Frame):

    def __init__(self, parent, app):
        """Siapkan state view petugas, bangun widget, dan pantau perubahan PIN."""
        super().__init__(parent)

        self.app = app
        self.action_buttons = []
        self.busy = False

        self.active_ticket = None

        self.pin_var = tk.StringVar()

        self.current_var = tk.StringVar(
            value="Belum ada data antrean"
        )

        self.count_var = tk.StringVar(
            value="Jumlah menunggu: -"
        )

        self.create_widgets()

        self.pin_trace = self.pin_var.trace_add(
            "write",
            self.clear_queue
        )


    def create_widgets(self):
        """Bangun judul dan seluruh bagian card petugas."""

        ttk.Label(
            self,
            text="Dashboard Petugas",
            style="Title.TLabel"
        ).pack(anchor="w", pady=(0, 16))

        self.create_pin_section()
        self.create_current_ticket()
        self.create_queue_table()


    def create_pin_section(self):
        """Bagian input PIN petugas dan tombol refresh antrean."""

        card = ttk.Frame(
            self,
            style="Card.TFrame",
            padding=14
        )

        card.pack(fill="x", pady=(0, 12))

        ttk.Label(
            card,
            text="PIN Petugas",
            style="Card.TLabel",
            font=Theme.FONT_BUTTON
        ).pack(side="left", padx=(0, 12))

        self.pin_entry = ttk.Entry(
            card,
            textvariable=self.pin_var,
            show="*",
            width=18
        )

        self.pin_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        refresh_button = ttk.Button(
            card,
            text="Refresh",
            style="Primary.TButton",
            command=self.refresh_queue
        )

        refresh_button.pack(
            side="right",
            padx=(12, 0)
        )

        self.action_buttons.append(refresh_button)


    def create_current_ticket(self):
        """Bagian tiket yang sedang dilayani beserta tombol aksinya."""

        card = ttk.Frame(
            self,
            style="Card.TFrame",
            padding=14
        )

        card.pack(fill="x", pady=(0, 12))

        ttk.Label(
            card,
            text="Sedang Dilayani",
            style="Card.TLabel",
            font=Theme.FONT_HEADING
        ).pack(anchor="w")

        ttk.Label(
            card,
            textvariable=self.current_var,
            style="Card.TLabel",
            font=Theme.FONT_TITLE,
            foreground=Theme.STATUS_SUCCESS
        ).pack(
            anchor="w",
            pady=8
        )

        actions = ttk.Frame(
            card,
            style="Card.TFrame"
        )

        actions.pack(fill="x")

        call_button = ttk.Button(
            actions,
            text="Panggil Berikutnya",
            style="Primary.TButton",
            command=self.call_next
        )

        call_button.pack(
            side="left",
            padx=(0, 8)
        )

        complete_button = ttk.Button(
            actions,
            text="Selesaikan",
            style="Success.TButton",
            command=self.complete_ticket
        )

        complete_button.pack(side="left")

        self.action_buttons.extend([
            call_button,
            complete_button
        ])


    def create_queue_table(self):
        """Tabel antrean menunggu dengan kolom nomor, nama, dan status."""

        card = ttk.Frame(
            self,
            style="Card.TFrame",
            padding=14
        )

        card.pack(fill="both", expand=True)

        ttk.Label(
            card,
            text="Daftar Antrean Menunggu",
            style="Card.TLabel",
            font=Theme.FONT_HEADING
        ).pack(anchor="w", pady=(0, 8))

        table_frame = ttk.Frame(
            card,
        style="Card.TFrame"
)

        table_frame.pack(fill="both", expand=True)

   

        scrollbar = ttk.Scrollbar(table_frame)

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.queue_table = ttk.Treeview(
            table_frame,
            columns=("number", "name", "status"),
            show="headings",
            height=4,
            yscrollcommand=scrollbar.set
        )

        self.queue_table.heading(
            "number",
            text="Nomor Antrean"
        )

        self.queue_table.heading(
            "name",
            text="Nama Mahasiswa"
        )

        self.queue_table.heading(
            "status",
            text="Status"
        )

        self.queue_table.column(
            "number",
            width=120,
            anchor="center"
        )

        self.queue_table.column(
            "name",
            width=200,
            anchor="w"
        )

        self.queue_table.column(
            "status",
            width=100,
            anchor="center"
        )

        self.queue_table.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.configure(
            command=self.queue_table.yview
        )

        ttk.Label(
            card,
            textvariable=self.count_var,
            style="Card.TLabel"
        ).pack(anchor="w", pady=(8, 0))


    def get_pin(self):
        """Ambil PIN petugas; None bila kosong agar pemanggil berhenti."""

        pin = self.pin_var.get()

        if not pin.strip():

            messagebox.showwarning(
                "Validasi",
                "Masukkan PIN petugas terlebih dahulu."
            )

            return None

        return pin


    def refresh_queue(self):
        """Minta data antrean dengan menyertakan PIN petugas."""

        pin = self.get_pin()

        if pin is None:
            return

        request = {
            "cmd": "GET_QUEUE",
            "role": "STAFF",
            "staff_pin": pin
        }

        self.send_request(
            request,
            self.show_queue
        )


    def show_queue(self, response):
        """Perbarui tiket aktif, isi tabel antrean, dan jumlah menunggu."""

        current = response["current_ticket"]
        waiting = response["waiting_tickets"]
        count = response["waiting_count"]

        rows = [
            (
                ticket["ticket_number"],
                ticket["customer_name"],
                ticket["status"]
            )
            for ticket in waiting
        ]

        if current is not None:

            self.active_ticket = current["ticket_number"]

            self.current_var.set(
                f"{current['ticket_number']} - "
                f"{current['customer_name']}"
            )

        else:

            self.active_ticket = None

            self.current_var.set(
                "Tidak ada tiket aktif"
            )

        for item in self.queue_table.get_children():
            self.queue_table.delete(item)

        for row in rows:

            self.queue_table.insert(
                "",
                tk.END,
                values=row
            )

        self.count_var.set(
            f"Jumlah menunggu: {count}"
        )


    def call_next(self):
        """Minta server memanggil tiket berikutnya dalam antrean."""

        pin = self.get_pin()

        if pin is None:
            return

        request = {
            "cmd": "CALL_NEXT",
            "staff_pin": pin
        }

        self.send_request(
            request,
            self.show_called_ticket
        )


    def show_called_ticket(self, response):
        """Konfirmasi tiket terpanggil lalu muat ulang antrean."""

        number = response["ticket_number"]

        self.clear_queue()

        messagebox.showinfo(
            "Berhasil",
            f"Tiket {number} berhasil dipanggil."
        )

        self.refresh_queue()


    def complete_ticket(self):
        """Selesaikan tiket aktif setelah petugas mengonfirmasi."""

        pin = self.get_pin()

        if pin is None:
            return

        if self.active_ticket is None:

            messagebox.showwarning(
                "Informasi",
                "Tidak ada tiket aktif. Perbarui antrean terlebih dahulu."
            )

            return

        confirmed = messagebox.askyesno(
            "Konfirmasi",
            f"Selesaikan tiket {self.active_ticket}?"
        )

        if not confirmed:
            return

        request = {
            "cmd": "COMPLETE_TICKET",
            "staff_pin": pin,
            "ticket_number": self.active_ticket
        }

        self.send_request(
            request,
            self.show_completed_ticket
        )


    def show_completed_ticket(self, response):
        """Konfirmasi penyelesaian tiket lalu muat ulang antrean."""

        number = response["ticket_number"]

        self.clear_queue()

        messagebox.showinfo(
            "Berhasil",
            f"Pelayanan tiket {number} selesai."
        )

        self.refresh_queue()


    def clear_queue(self, *args):
        """Kosongkan tampilan antrean; juga dipanggil saat PIN berubah."""

        self.active_ticket = None

        self.current_var.set(
            "Belum ada data antrean"
        )

        self.count_var.set(
            "Jumlah menunggu: -"
        )

        for item in self.queue_table.get_children():
            self.queue_table.delete(item)


    def destroy(self):
        """Lepas jejak listener PIN sebelum widget dihancurkan."""

        self.pin_var.trace_remove(
            "write",
            self.pin_trace
        )

        super().destroy()


    def set_busy(self, busy):
        """Kunci atau buka tombol dan input PIN selama request berjalan."""

        self.busy = busy

        state = "disabled" if busy else "normal"

        for button in self.action_buttons:
            button.configure(state=state)

        for button in self.app.nav_buttons.values():
            button.configure(state=state)

        self.pin_entry.configure(state=state)


    def send_request(self, request, on_success):
        """Kirim request di thread terpisah agar UI tidak beku, lalu kirim hasilnya ke UI thread."""

        if self.busy:
            return

        if self.app.client is None:

            messagebox.showinfo(
                "Informasi",
                "Socket client belum dikonfigurasi."
            )

            return

        client = self.app.client
        results = Queue()

        self.set_busy(True)

        def worker():
            """Menjalankan request socket di luar thread UI."""

            try:
                response = client.send_request(request)
                results.put((True, response))

            except Exception:
                results.put((False, None))

        def check_result():
            """Poll hasil worker di thread UI, cek protokol, lalu panggil on_success."""

            try:
                success, response = results.get_nowait()

            except Empty:
                self.after(50, check_result)
                return

            self.set_busy(False)

            if not success:

                self.clear_queue()

                if not getattr(client, "is_demo", False):
                    self.app.set_connection_status(False)

                message = "Response server tidak diterima."

                if request["cmd"] in (
                    "CALL_NEXT",
                    "COMPLETE_TICKET"
                ):
                    message += (
                        "\nHasil operasi belum diketahui. "
                        "Tekan Refresh sebelum mengulang."
                    )

                messagebox.showerror(
                    "Koneksi gagal",
                    message
                )

                return

            if (
                not isinstance(response, dict)
                or type(response.get("ok")) is not bool
            ):

                self.clear_queue()

                messagebox.showerror(
                    "Protocol Error",
                    "Response tidak valid. Perbarui antrean "
                    "sebelum mengulang operasi."
                )

                return

            if not getattr(client, "is_demo", False):
                self.app.set_connection_status(True)

            if response["ok"] is False:

                self.clear_queue()

                messagebox.showwarning(
                    response.get("error", "Request gagal"),
                    response.get("message", "Terjadi kesalahan.")
                )

                return

            try:
                on_success(response)

            except (KeyError, TypeError, ValueError):

                self.clear_queue()

                messagebox.showerror(
                    "Protocol Error",
                    "Response tidak sesuai protokol. "
                    "Perbarui antrean sebelum mengulang operasi."
                )

        Thread(
            target=worker,
            daemon=True
        ).start()

        self.after(50, check_result)