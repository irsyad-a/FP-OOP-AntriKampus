import re
import tkinter as tk

from tkinter import ttk, messagebox
from threading import Thread
from queue import Queue, Empty

from .styles import Theme


class StudentView(ttk.Frame):

    def __init__(self, parent, app):
        """Siapkan state view mahasiswa lalu bangun seluruh widget."""
        super().__init__(parent)

        self.app = app
        self.action_buttons = []

        self.name_var = tk.StringVar()
        self.ticket_var = tk.StringVar(
            value=self.app.last_ticket_number
        )

        self.new_ticket_var = tk.StringVar(
            value=self.app.last_ticket_number or "-"
        )

        self.status_var = tk.StringVar(
            value="Belum diperiksa"
        )

        self.queue_var = tk.StringVar(
            value="Tekan Refresh untuk melihat antrean."
        )

        self.create_widgets()


    def create_widgets(self):
        """Bangun tata letak grid utama dan isi tiap bagiannya."""

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(2, weight=3)

        ttk.Label(
            self,
            text="Dashboard Mahasiswa",
            style="Title.TLabel"
        ).grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(0, 16)
        )

        self.create_take_ticket()
        self.create_ticket_lookup()
        self.create_queue_info()


    def create_take_ticket(self):
        """Bagian input nama mahasiswa dan tombol ambil nomor antrean."""

        card = ttk.Frame(
            self,
            style="Card.TFrame",
            padding=14
        )

        card.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=(0, 6),
            pady=(0, 12)
        )

        ttk.Label(
            card,
            text="Ambil Nomor Antrean",
            style="Card.TLabel",
            font=Theme.FONT_HEADING
        ).pack(anchor="w")

        ttk.Label(
            card,
            text="Nama mahasiswa",
            style="Card.TLabel"
        ).pack(anchor="w", pady=(12, 4))

        ttk.Entry(
            card,
            textvariable=self.name_var
        ).pack(fill="x")

        button = ttk.Button(
            card,
            text="Ambil Nomor",
            style="Primary.TButton",
            command=self.take_ticket
        )

        button.pack(fill="x", pady=10)
        self.action_buttons.append(button)

        ttk.Label(
            card,
            text="Nomor antrean Anda",
            style="Card.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            card,
            textvariable=self.new_ticket_var,
            style="Card.TLabel",
            foreground=Theme.BUTTON,
            font=Theme.FONT_TITLE
        ).pack(anchor="w")


    def create_ticket_lookup(self):
        """Bagian pengecekan status tiket dari nomor yang dimasukkan."""

        card = ttk.Frame(
            self,
            style="Card.TFrame",
            padding=14
        )

        card.grid(
            row=1,
            column=1,
            sticky="nsew",
            padx=(6, 0),
            pady=(0, 12)
        )

        ttk.Label(
            card,
            text="Cek Status Tiket",
            style="Card.TLabel",
            font=Theme.FONT_HEADING
        ).pack(anchor="w")

        ttk.Label(
            card,
            text="Nomor tiket",
            style="Card.TLabel"
        ).pack(anchor="w", pady=(12, 4))

        ttk.Entry(
            card,
            textvariable=self.ticket_var
        ).pack(fill="x")

        button = ttk.Button(
            card,
            text="Cek Status",
            style="Primary.TButton",
            command=self.check_ticket
        )

        button.pack(fill="x", pady=10)
        self.action_buttons.append(button)

        ttk.Label(
            card,
            textvariable=self.status_var,
            style="Card.TLabel",
            justify="left",
            wraplength=230
        ).pack(anchor="w")


    def create_queue_info(self):
        """Bagian informasi antrean: ringkasan, tombol refresh, dan daftar nomor."""

        card = ttk.Frame(
            self,
            style="Card.TFrame",
            padding=14
        )

        card.grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="nsew"
        )

        toolbar = ttk.Frame(
            card,
            style="Card.TFrame"
        )
        toolbar.pack(fill="x")

        ttk.Label(
            toolbar,
            text="Informasi Antrean",
            style="Card.TLabel",
            font=Theme.FONT_HEADING
        ).pack(side="left")

        button = ttk.Button(
            toolbar,
            text="Refresh",
            command=self.refresh_queue
        )

        button.pack(side="right")
        self.action_buttons.append(button)

        ttk.Label(
            card,
            textvariable=self.queue_var,
            style="Card.TLabel",
            justify="left"
        ).pack(anchor="w", pady=8)

        ttk.Label(
            card,
            text="Antrean menunggu",
            style="Card.TLabel"
        ).pack(anchor="w")

        list_frame = ttk.Frame(
            card,
            style="Card.TFrame"
        )
        list_frame.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        self.queue_list = tk.Listbox(
            list_frame,
            height=3,
            font=Theme.FONT_BODY,
            bg=Theme.SURFACE,
            fg=Theme.TEXT,
            yscrollcommand=scrollbar.set
        )

        self.queue_list.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.configure(
            command=self.queue_list.yview
        )


    def take_ticket(self):
        """Validasi nama lalu kirim permintaan pengambilan nomor antrean."""

        name = self.name_var.get().strip()

        if not name or len(name) > 50:
            messagebox.showwarning(
                "Validasi",
                "Nama wajib diisi dan maksimal 50 karakter."
            )
            return

        request = {
            "cmd": "TAKE_TICKET",
            "name": name
        }

        self.send_request(
            request,
            self.show_new_ticket
        )


    def show_new_ticket(self, response):
        """Tampilkan nomor tiket baru dan simpan agar mudah dicek ulang."""

        number = response["ticket_number"]

        self.app.last_ticket_number = number
        self.new_ticket_var.set(number)
        self.ticket_var.set(number)

        self.status_var.set(
            f"Status: {response['status']}\n"
            "Tekan Cek Status untuk melihat posisi."
        )

        self.name_var.set("")


    def check_ticket(self):
        """Validasi format nomor tiket (mis. Q0001) lalu minta statusnya."""

        number = self.ticket_var.get().strip().upper()

        if not re.fullmatch(r"Q[0-9]{4,}", number):
            messagebox.showwarning(
                "Validasi",
                "Masukkan nomor tiket yang valid, misalnya Q0001."
            )
            return

        request = {
            "cmd": "GET_TICKET",
            "ticket_number": number
        }

        self.send_request(
            request,
            self.show_ticket_status
        )


    def show_ticket_status(self, response):
        """Tampilkan status, posisi antrean, dan estimasi waktu tunggu."""

        status = response["status"]
        position = response["position"]
        estimate = response["estimated_wait_minutes"]

        position_text = (
            "-" if position is None else str(position)
        )

        estimate_text = (
            "-" if estimate is None else f"{estimate} menit"
        )

        self.status_var.set(
            f"Status: {status}\n"
            f"Posisi: {position_text}\n"
            f"Estimasi: {estimate_text}"
        )


    def refresh_queue(self):
        """Minta data antrean terbaru dari server."""

        request = {
            "cmd": "GET_QUEUE",
            "role": "STUDENT"
        }

        self.send_request(
            request,
            self.show_queue
        )


    def show_queue(self, response):
        """Perbarui ringkasan antrean dan daftar nomor yang menunggu."""

        current = response["current_ticket"]
        waiting_count = response["waiting_count"]

        numbers = [
            ticket["ticket_number"]
            for ticket in response["waiting_tickets"]
        ]

        current_number = (
            current["ticket_number"]
            if current is not None
            else "Tidak ada"
        )

        self.queue_var.set(
            f"Sedang dilayani: {current_number}\n"
            f"Jumlah menunggu: {waiting_count}"
        )

        self.queue_list.delete(0, tk.END)

        for number in numbers:
            self.queue_list.insert(tk.END, number)


    def set_busy(self, busy):
        """Kunci atau buka tombol selama request masih berjalan."""

        state = "disabled" if busy else "normal"

        for button in self.action_buttons:
            button.configure(state=state)

        for button in self.app.nav_buttons.values():
            button.configure(state=state)


    def send_request(self, request, on_success):
        """Kirim request di thread terpisah agar UI tidak beku, lalu kirim hasilnya ke UI thread."""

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

                if not getattr(client, "is_demo", False):
                    self.app.set_connection_status(False)

                message = "Server tidak dapat dihubungi."

                if request["cmd"] == "TAKE_TICKET":
                    message += (
                        "\nHasil pengambilan tiket belum diketahui. "
                        "Periksa antrean sebelum mencoba kembali."
                    )

                messagebox.showerror("Koneksi gagal", message)
                return

            if not isinstance(response, dict):
                messagebox.showerror(
                    "Protocol Error",
                    "Format response tidak valid."
                )
                return

            if not getattr(client, "is_demo", False):
                self.app.set_connection_status(True)

            if response.get("ok") is False:
                messagebox.showwarning(
                    "Request gagal",
                    response.get("message", "Terjadi kesalahan.")
                )
                return

            if response.get("ok") is not True:
                messagebox.showerror(
                    "Protocol Error",
                    "Field ok tidak valid."
                )
                return

            try:
                on_success(response)

            except (KeyError, TypeError, ValueError):
                messagebox.showerror(
                    "Protocol Error",
                    "Data response tidak sesuai protokol."
                )

        Thread(
            target=worker,
            daemon=True
        ).start()

        self.after(50, check_result)