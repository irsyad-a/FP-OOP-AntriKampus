import tkinter as tk

from tkinter import ttk
from threading import Thread
from queue import Queue, Empty

from .styles import Theme


class DisplayView(ttk.Frame):

    def __init__(self, parent, app):
        """Siapkan state display lalu bangun seluruh widget."""
        super().__init__(parent)

        self.app = app
        self.busy = False

        self.current_var = tk.StringVar(value="-")
        self.count_var = tk.StringVar(value="-")

        self.info_var = tk.StringVar(
            value="Tekan Refresh untuk melihat antrean."
        )

        self.results = Queue()
        self.poll_job = None

        self.create_widgets()


    def create_widgets(self):
        """Bangun toolbar, ringkasan, daftar antrean, dan baris informasi."""

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        toolbar = ttk.Frame(self)

        toolbar.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 16)
        )

        ttk.Label(
            toolbar,
            text="Display Antrean",
            style="Title.TLabel"
        ).pack(side="left")

        self.refresh_button = ttk.Button(
            toolbar,
            text="Refresh",
            style="Primary.TButton",
            command=self.refresh_queue
        )

        self.refresh_button.pack(side="right")

        self.create_summary()
        self.create_waiting_list()

        ttk.Label(
            self,
            textvariable=self.info_var,
            style="Muted.TLabel",
            wraplength=490,
            justify="left"
        ).grid(
            row=3,
            column=0,
            sticky="w",
            pady=(10, 0)
        )


    def create_summary(self):
        """Dua ringkasan: nomor yang sedang dilayani dan jumlah yang menunggu."""

        summary = ttk.Frame(self)

        summary.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 12)
        )

        summary.columnconfigure(
            0, weight=1, uniform="summary"
        )

        summary.columnconfigure(
            1, weight=1, uniform="summary"
        )

        # Card nomor yang sedang dilayani
        current_card = tk.Frame(
            summary,
            bg=Theme.PRIMARY,
            padx=16,
            pady=18
        )

        current_card.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 6)
        )

        tk.Label(
            current_card,
            text="SEDANG DILAYANI",
            bg=Theme.PRIMARY,
            fg=Theme.LIGHT_TEXT,
            font=Theme.FONT_BUTTON
        ).pack()

        tk.Label(
            current_card,
            textvariable=self.current_var,
            bg=Theme.PRIMARY,
            fg=Theme.SURFACE,
            font=Theme.FONT_TICKET
        ).pack(pady=(5, 0))

        # Card jumlah antrean menunggu
        waiting_card = ttk.Frame(
            summary,
            style="Card.TFrame",
            padding=18
        )

        waiting_card.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(6, 0)
        )

        ttk.Label(
            waiting_card,
            text="JUMLAH MENUNGGU",
            style="Card.TLabel",
            font=Theme.FONT_BUTTON
        ).pack()

        ttk.Label(
            waiting_card,
            textvariable=self.count_var,
            style="Card.TLabel",
            font=Theme.FONT_TICKET,
            foreground=Theme.BUTTON
        ).pack(pady=(5, 0))


    def create_waiting_list(self):
        """Daftar nomor antrean yang menunggu beserta scrollbar."""

        card = ttk.Frame(
            self,
            style="Card.TFrame",
            padding=14
        )

        card.grid(
            row=2,
            column=0,
            sticky="nsew"
        )

        ttk.Label(
            card,
            text="Antrean Menunggu",
            style="Card.TLabel",
            font=Theme.FONT_HEADING
        ).pack(anchor="w", pady=(0, 8))

        list_frame = ttk.Frame(
            card,
            style="Card.TFrame"
        )

        list_frame.pack(
            fill="both",
            expand=True
        )

        scrollbar = ttk.Scrollbar(list_frame)

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.waiting_list = tk.Listbox(
            list_frame,
            height=4,
            font=Theme.FONT_HEADING,
            bg=Theme.SURFACE,
            fg=Theme.TEXT,
            selectbackground=Theme.BUTTON,
            selectforeground=Theme.SURFACE,
            yscrollcommand=scrollbar.set,
            relief="flat"
        )

        self.waiting_list.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.configure(
            command=self.waiting_list.yview
        )


    def refresh_queue(self):
        """Minta data antrean terbaru dari server."""

        request = {
            "cmd": "GET_QUEUE",
            "role": "STUDENT"
        }

        self.send_request(request)


    def show_queue(self, response):
        """Validasi data antrean lalu perbarui ringkasan dan daftarnya."""

        current = response["current_ticket"]
        waiting = response["waiting_tickets"]
        count = response["waiting_count"]

        if not isinstance(waiting, list):
            raise ValueError("Daftar antrean tidak valid")

        if type(count) is not int or count < 0:
            raise ValueError("Jumlah antrean tidak valid")

        if count != len(waiting):
            raise ValueError("Jumlah antrean tidak konsisten")

        # Mengambil nomor yang sedang dilayani
        if current is None:
            current_number = "-"
        else:
            current_number = current["ticket_number"]

        # Mengambil nomor antrean yang menunggu
        numbers = [
            ticket["ticket_number"]
            for ticket in waiting
        ]

        if not isinstance(current_number, str):
            raise ValueError("Nomor tiket tidak valid")

        if not all(
            isinstance(number, str)
            for number in numbers
        ):
            raise ValueError("Nomor antrean tidak valid")

        # Memperbarui ringkasan
        self.current_var.set(current_number)
        self.count_var.set(str(count))

        # Menghapus daftar sebelumnya
        self.waiting_list.delete(0, tk.END)

        # Memasukkan daftar terbaru
        if numbers:

            for number in numbers:
                self.waiting_list.insert(
                    tk.END,
                    number
                )

        else:

            self.waiting_list.insert(
                tk.END,
                "Tidak ada antrean menunggu"
            )

        self.info_var.set(
            "Informasi antrean berhasil diperbarui."
        )


    def set_busy(self, busy):
        """Kunci tombol refresh dan navigasi selama request berjalan."""

        self.busy = busy

        state = "disabled" if busy else "normal"

        self.refresh_button.configure(
            state=state
        )

        for button in self.app.nav_buttons.values():

            button.configure(
                state=state
            )


    def send_request(self, request):
        """Kirim request di thread terpisah agar UI tidak beku, lalu jadwalkan pengecekan hasilnya."""

        if self.busy:
            return

        if self.app.client is None:

            self.info_var.set(
                "Socket client belum dikonfigurasi."
            )

            return

        client = self.app.client

        self.set_busy(True)

        self.info_var.set(
            "Memperbarui informasi antrean..."
        )

        def worker():
            """Menjalankan request socket di luar thread UI."""

            try:

                response = client.send_request(
                    request
                )

                self.results.put(
                    (True, response)
                )

            except Exception:

                self.results.put(
                    (False, None)
                )

        Thread(
            target=worker,
            daemon=True
        ).start()

        self.poll_job = self.after(
            50,
            self.check_result
        )


    def check_result(self):
        """Poll hasil worker di thread UI, cek protokol, lalu tampilkan data."""

        self.poll_job = None

        try:

            success, response = (
                self.results.get_nowait()
            )

        except Empty:

            self.poll_job = self.after(
                50,
                self.check_result
            )

            return

        self.set_busy(False)

        if not success:

            if not getattr(
                self.app.client,
                "is_demo",
                False
            ):
                self.app.set_connection_status(False)

            self.clear_display(
                "Server tidak dapat dihubungi. "
                "Tekan Refresh untuk mencoba kembali."
            )

            return

        # Memeriksa format response
        if (
            not isinstance(response, dict)
            or type(response.get("ok")) is not bool
        ):

            self.clear_display(
                "Format response server tidak valid."
            )

            return

        if not getattr(
            self.app.client,
            "is_demo",
            False
        ):
            self.app.set_connection_status(True)

        # Memeriksa apakah server menolak request
        if response["ok"] is False:

            self.clear_display(
                response.get(
                    "message",
                    "Gagal mengambil informasi antrean."
                )
            )

            return

        # Menampilkan data
        try:

            self.show_queue(response)

        except (KeyError, TypeError, ValueError):

            self.clear_display(
                "Data antrean tidak sesuai protokol."
            )

    def clear_display(self, message):
        self.current_var.set("-")
        self.count_var.set("-")
        self.waiting_list.delete(0, tk.END)
        self.info_var.set(message)

    def destroy(self):
        """Batalkan job polling sebelum widget dihancurkan."""

        if self.poll_job is not None:

            self.after_cancel(
                self.poll_job
            )

            self.poll_job = None

        super().destroy()