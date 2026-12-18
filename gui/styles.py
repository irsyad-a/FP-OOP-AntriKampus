from tkinter import ttk


class Theme:

    # Warna utama
    PRIMARY = "#14213D"
    SECONDARY = "#3B82F6"
    BACKGROUND = "#F8FAFC"
    SURFACE = "#FFFFFF"

    # Warna teks
    TEXT = "#1E293B"
    MUTED = "#64748B"
    LIGHT_TEXT = "#CBD5E1"

    # Warna status
    SUCCESS = "#16A34A"
    WARNING = "#F59E0B"
    DANGER = "#DC2626"

    # Warna pendukung
    BORDER = "#E2E8F0"
    BUTTON = "#1D4ED8"
    BUTTON_HOVER = "#1E40AF"

    # Tipografi
    FONT_TITLE = ("Segoe UI", 22, "bold")
    FONT_HEADING = ("Segoe UI", 16, "bold")
    FONT_BODY = ("Segoe UI", 11)
    FONT_SMALL = ("Segoe UI", 10)
    FONT_BUTTON = ("Segoe UI", 10, "bold")
    FONT_TICKET = ("Segoe UI", 40, "bold")

        # Font tambahan
    FONT_MENU = ("Segoe UI", 12, "bold")

    # Warna teks status
    STATUS_SUCCESS = "#166534"
    STATUS_WARNING = "#92400E"
    STATUS_DANGER = "#B91C1C"

    SUCCESS_BUTTON = "#166534"
    SUCCESS_HOVER = "#14532D"

def setup_styles(root):
    """Daftarkan seluruh style ttk kustom agar tampilan konsisten antar halaman."""

    style = ttk.Style(root)

    style.theme_use("clam")

    # Frame
    style.configure(
        "TFrame",
        background=Theme.BACKGROUND
    )

    style.configure(
        "Card.TFrame",
        background=Theme.SURFACE
    )

    # Label
    style.configure(
        "TLabel",
        background=Theme.BACKGROUND,
        foreground=Theme.TEXT,
        font=Theme.FONT_BODY
    )

    style.configure(
        "Title.TLabel",
        font=Theme.FONT_TITLE
    )

    style.configure(
        "Heading.TLabel",
        font=Theme.FONT_HEADING
    )

    style.configure(
        "Muted.TLabel",
        foreground=Theme.MUTED,
        font=Theme.FONT_SMALL
    )

    style.configure(
        "Card.TLabel",
        background=Theme.SURFACE
    )

    # Konfigurasi tombol

        # Tombol default
    style.configure(
        "TButton",
        padding=(14, 10),
        font=Theme.FONT_BUTTON
    )

    # Tombol utama
    style.configure(
        "Primary.TButton",
        background=Theme.BUTTON,
        foreground=Theme.SURFACE
    )

    style.map(
        "Primary.TButton",
        background=[
            ("disabled", "#94A3B8"),
            ("active", Theme.BUTTON_HOVER)
        ],
        foreground=[
            ("disabled", Theme.SURFACE)
        ]
    )

    # Tombol navigasi
    style.configure(
        "Nav.TButton",
        padding=12,
        anchor="w",
        background=Theme.SURFACE,
        foreground=Theme.TEXT,
        font=Theme.FONT_SMALL
    )

    style.map(
        "Nav.TButton",
        background=[
            ("active", Theme.BORDER)
        ]
    )

    # Tombol navigasi aktif
    style.configure(
        "Active.Nav.TButton",
        background=Theme.BUTTON,
        foreground=Theme.SURFACE,
        padding=12,
        anchor="w",
        font=Theme.FONT_BUTTON
    )

    style.map(
        "Active.Nav.TButton",
        background=[
            ("active", Theme.BUTTON_HOVER)
        ]
    )

    # Konfigurasi input dan tabel

        # Input
    style.configure(
        "TEntry",
        padding=8,
        font=Theme.FONT_BODY
    )

    # Tabel antrean
    style.configure(
        "Treeview",
        background=Theme.SURFACE,
        fieldbackground=Theme.SURFACE,
        foreground=Theme.TEXT,
        rowheight=32,
        font=Theme.FONT_BODY
    )

    style.configure(
        "Treeview.Heading",
        background=Theme.PRIMARY,
        foreground=Theme.SURFACE,
        font=Theme.FONT_BUTTON,
        padding=8
    )

    style.map(
        "Treeview",
        background=[
            ("selected", Theme.BUTTON)
        ],
        foreground=[
            ("selected", Theme.SURFACE)
        ]
    )

    #Untuk button status

    style.configure(
        "Success.TButton",
        background=Theme.SUCCESS_BUTTON,
        foreground=Theme.SURFACE
    )

    style.map(
        "Success.TButton",
        background=[
            ("disabled", "#94A3B8"),
            ("active", Theme.SUCCESS_HOVER)
        ],
        foreground=[
            ("disabled", Theme.SURFACE)
        ]
    )

    return style