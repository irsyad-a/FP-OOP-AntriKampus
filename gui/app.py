import tkinter as tk
from tkinter import ttk

from .styles import Theme, setup_styles
from .student_view import StudentView
from .staff_view import StaffView
from .display_view import DisplayView

class QueueGUI(tk.Tk):


    def __init__(self, client=None):
        """Inisialisasi jendela utama: atur ukuran, susun layout, dan daftarkan tiap halaman."""
        super().__init__()
        

        self.client = client
        self.mode = "student"
        self.current_page = None

        self.views = {}
        self.nav_buttons = {}

        self.title("AntriKampus")
        self.geometry("1000x650")
        self.minsize(820, 520)
        self.configure(bg=Theme.BACKGROUND)

        self.connection_text = tk.StringVar(
            value="Belum terhubung"
        )

        self.last_ticket_number = ""
        self.create_layout()

        self.register_view("student", StudentView)
        self.register_view("staff", StaffView)
        self.register_view("display", DisplayView)
        
        self.show_student_dashboard()

    def create_layout(self):
        """Susun kerangka tampilan: header, sidebar, area konten, dan footer."""

        setup_styles(self)

        self.create_header()
        self.create_footer()

        body = tk.Frame(
            self,
            bg=Theme.BACKGROUND
        )

        body.pack(
            fill="both",
            expand=True
        )

        self.create_sidebar(body)

        self.content = tk.Frame(
            body,
            bg=Theme.BACKGROUND,
            padx=28,
            pady=26
        )

        self.content.pack(
            side="left",
            fill="both",
            expand=True
        )

    def create_header(self):
        """Bangun header berisi judul dan deskripsi singkat aplikasi."""

        header = tk.Frame(
            self,
            bg=Theme.PRIMARY,
            padx=24,
            pady=17
        )
        header.pack(fill="x")

        tk.Label(
            header,
            text="AntriKampus",
            bg=Theme.PRIMARY,
            fg=Theme.SURFACE,
            font=Theme.FONT_TITLE
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Sistem antrean layanan administrasi kampus",
            bg=Theme.PRIMARY,
            fg=Theme.LIGHT_TEXT,
            font=Theme.FONT_SMALL
        ).pack(anchor="w")

    def create_sidebar(self, parent):
        """Bangun menu navigasi dan simpan tiap tombol agar bisa ditandai aktif."""

        sidebar = tk.Frame(
            parent,
            bg=Theme.SURFACE,
            width=220
        )

        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="Menu",
            bg=Theme.SURFACE,
            fg=Theme.TEXT,
            font=Theme.FONT_MENU
        ).pack(
            anchor="w",
            padx=16,
            pady=(24, 13)
        )

        menus = [
            ("student", "Mahasiswa", self.show_student_dashboard),
            ("staff", "Petugas", self.show_staff_dashboard),
            ("display", "Display Antrean", self.show_display)
        ]

        for name, title, action in menus:

            button = ttk.Button(
                sidebar,
                text=title,
                style="Nav.TButton",
                command=action
            )

            button.pack(
                fill="x",
                padx=12,
                pady=4
            )

            self.nav_buttons[name] = button

    def register_view(self, page, view_class):
        """Petakan nama halaman ke kelas view yang akan dipakai."""

        if page not in self.nav_buttons:
            raise ValueError("Halaman tidak dikenal")

        self.views[page] = view_class

    def show_page(self, page):
        """Ganti halaman aktif: hapus konten lama, muat view baru, dan tandai menu aktif."""

        if page not in self.nav_buttons:
            raise ValueError("Halaman tidak dikenal")

        # Menghapus konten halaman sebelumnya
        for widget in self.content.winfo_children():
            widget.destroy()

        # Menentukan halaman yang aktif
        self.current_page = page

        # Menentukan mode pengguna
        self.mode = (
            "staff" if page == "staff" else "student"
        )

        # Memperbarui warna tombol navigasi
        for name, button in self.nav_buttons.items():

            if name == page:
                button.configure(
                    style="Active.Nav.TButton"
                )
            else:
                button.configure(
                    style="Nav.TButton"
                )

        # Menampilkan halaman
        if page in self.views:
            view = self.views[page](
                self.content,
                self
            )
            view.pack(fill="both", expand=True)

        else:
            self.show_placeholder(page)


    def show_placeholder(self, page):
        """Tampilkan isi cadangan untuk halaman yang view-nya belum tersedia."""

        pages = {
            "student": (
                "Dashboard Mahasiswa",
                "Ambil nomor antrean dan periksa status tiket."
            ),
            "staff": (
                "Dashboard Petugas",
                "Kelola antrean dan selesaikan pelayanan."
            ),
            "display": (
                "Display Antrean",
                "Lihat informasi antrean publik."
            )
        }

        title, description = pages[page]

        ttk.Label(
            self.content,
            text=title,
            style="Title.TLabel"
        ).pack(anchor="w")

        card = ttk.Frame(
            self.content,
            style="Card.TFrame",
            padding=22
        )

        card.pack(fill="x", pady=20)

        ttk.Label(
            card,
            text=description,
            style="Card.TLabel",
            wraplength=470,
            justify="left"
        ).pack(anchor="w")


    def show_student_dashboard(self):
        """Buka halaman dashboard mahasiswa."""
        self.show_page("student")


    def show_staff_dashboard(self):
        """Buka halaman dashboard petugas."""
        self.show_page("staff")


    def show_display(self):
        """Buka halaman display antrean."""
        self.show_page("display")

    def show_placeholder(self, page):
        """Tampilkan isi cadangan untuk halaman yang view-nya belum tersedia."""

        pages = {
            "student": (
                "Dashboard Mahasiswa",
                "Ambil nomor antrean dan periksa status tiket."
            ),
            "staff": (
                "Dashboard Petugas",
                "Kelola antrean dan selesaikan pelayanan."
            ),
            "display": (
                "Display Antrean",
                "Lihat informasi antrean publik."
            )
        }

        title, description = pages[page]

        tk.Label(
            self.content,
            text=title,
            bg=Theme.BACKGROUND,
            fg=Theme.TEXT,
            font=("Segoe UI", 22, "bold")
        ).pack(anchor="w")

        card = tk.Frame(
            self.content,
            bg="white",
            padx=22,
            pady=22
        )
        card.pack(fill="x", pady=20)

        tk.Label(
            card,
            text=description,
            bg="white",
            fg=Theme.TEXT,
            font=("Segoe UI", 11),
            wraplength=470,
            justify="left"
        ).pack(anchor="w")

    def create_footer(self):
        """Bangun footer yang menampilkan status koneksi ke server."""

        footer = tk.Frame(
            self,
            bg=Theme.SURFACE,
            padx=18,
            pady=9
        )

        footer.pack(side="bottom", fill="x")

        self.connection_label = tk.Label(
            footer,
            textvariable=self.connection_text,
            bg=Theme.SURFACE,
            fg=Theme.STATUS_WARNING,
            font=Theme.FONT_SMALL
        )

        self.connection_label.pack(side="left")


    def set_connection_status(self, connected):
        """Perbarui teks dan warna indikator koneksi di footer."""

        if connected is True:
            self.connection_text.set("Server terhubung")
            color = Theme.STATUS_SUCCESS

        elif connected is False:
            self.connection_text.set("Server tidak dapat dihubungi")
            color = Theme.STATUS_DANGER

        else:
            self.connection_text.set("Belum terhubung")
            color = Theme.STATUS_WARNING

        self.connection_label.configure(fg=color)

# Jika kamu masih menggunakan DemoClient di dalam blok tersebut, pertahankan sementara untuk keperluan pengujian.
if __name__ == "__main__":

    app = QueueGUI()
    app.mainloop()