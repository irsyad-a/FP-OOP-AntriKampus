# AntriKampus --- System Design Document

| Informasi | Keterangan |
| --- | --- |
| Nama produk | AntriKampus |
| Nama dokumen | System Design Document |
| Versi | 1.0 |
| Status | Draft --- acuan desain implementasi |
| Tanggal | 15 Desember 2026 |
| Acuan utama | `PRD.md` v1.0 dan `protocol.md` v1.0 |
| Teknologi | Python 3, Tkinter, TCP Socket, JSON, Threading, SQLite |

> **Tujuan dokumen:** Menjelaskan rancangan teknis AntriKampus sebelum implementasi dimulai. Dokumen ini menjadi penghubung antara kebutuhan pada PRD dan aturan komunikasi pada `protocol.md` dengan komponen, kelas, struktur data, serta alur kerja aplikasi.

---

## 1. Pendahuluan

### 1.1 Latar Belakang

AntriKampus dirancang untuk membantu mahasiswa mengambil nomor antrean dan memeriksa status pelayanan, sekaligus membantu petugas mengelola antrean. Agar data antrean tetap konsisten, seluruh proses pengelolaan dilakukan oleh satu server yang menjadi pusat data dan aturan bisnis.

Aplikasi menggunakan pendekatan **client--server**. Mahasiswa dan petugas berinteraksi melalui antarmuka desktop. Client mengirimkan request dalam format JSON melalui TCP Socket. Server memvalidasi request, menjalankan aturan antrean, mengakses database SQLite, lalu mengirimkan response kembali kepada client.

### 1.2 Tujuan Desain

Desain ini bertujuan untuk:

1. Membagi aplikasi menjadi komponen dengan tanggung jawab yang jelas.
2. Menerapkan prinsip OOP dengan kelas yang mudah dipahami dan diuji.
3. Memisahkan antarmuka, komunikasi jaringan, aturan bisnis, dan penyimpanan data.
4. Menjaga konsistensi antara desain aplikasi dan `protocol.md`.
5. Membuat implementasi tetap sederhana dan realistis untuk dikerjakan oleh mahasiswa pemula.

### 1.3 Batasan Desain

Desain mengikuti ruang lingkup MVP pada `PRD.md`:

- Satu jenis layanan dan satu loket.
- Dua peran pengguna: Mahasiswa dan Petugas.
- Status tiket: `WAITING`, `SERVING`, dan `DONE`.
- Komunikasi TCP Socket menggunakan JSON.
- Satu koneksi untuk satu request dan satu response.
- Database SQLite berada di sisi server.
- Pembaruan informasi dilakukan melalui tombol Refresh.
- Belum ada login akun mahasiswa, notifikasi otomatis, atau integrasi sistem kampus.

Dokumen ini berfokus pada arsitektur dan desain komponen. **Struktur folder dan pembagian tugas anggota tidak ditetapkan di sini**, agar dapat disusun terpisah oleh tim.

---

## 2. Prinsip Perancangan Sistem

| Prinsip | Penerapan |
| --- | --- |
| Separation of Concerns | GUI, komunikasi, aturan bisnis, dan database dipisahkan. |
| Single Source of Truth | Server menjadi satu-satunya sumber data antrean. |
| Encapsulation | Data dan perilaku tiket dikelola melalui kelas `Ticket`. |
| Abstraction | `QueueManager` menggunakan abstraksi `QueueRepository`, bukan menjalankan SQL secara langsung. |
| Simplicity | Hanya menggunakan komponen yang dibutuhkan MVP. |
| Consistency | Client dan server mengikuti format pada `protocol.md`. |
| Data Integrity | Perubahan status dan pembuatan tiket harus menjaga konsistensi database. |

### 2.1 Alur Umum Sistem

```text
+-------------------+                 +-------------------+
|  Student Client   |                 |    Staff Client   |
|                   |                 |                   |
|    Tkinter GUI    |                 |    Tkinter GUI    |
+---------+---------+                 +---------+---------+
          |                                     |
          +----------------+--------------------+
                           |
                     QueueClient
                           |
                    TCP Socket + JSON
                           |
                  +--------v--------+
                  |   QueueServer   |
                  |                 |
                  | Request Handler |
                  | PIN Validation  |
                  +--------+--------+
                           |
                     QueueManager
                           |
                    QueueRepository
                           |
                SQLiteQueueRepository
                           |
                    +------v------+
                    |   SQLite    |
                    |   Database  |
                    +-------------+
```

**Penjelasan:**

1. `Student Client` digunakan mahasiswa untuk mengambil tiket dan memeriksa antrean.
2. `Staff Client` digunakan petugas untuk melihat antrean, memanggil tiket, dan menyelesaikan pelayanan.
3. `QueueClient` mengirim request JSON melalui TCP Socket dan menerima response dari server.
4. `QueueServer` menerima koneksi, membaca request, memvalidasi format pesan dan PIN petugas, kemudian meneruskan perintah.
5. `QueueManager` menjalankan aturan bisnis antrean.
6. `QueueRepository` menjadi abstraksi untuk operasi penyimpanan.
7. `SQLiteQueueRepository` menjalankan operasi database SQLite.

**Aturan penting:** GUI tidak boleh mengakses `QueueManager`, `QueueRepository`, atau file SQLite secara langsung. Semua permintaan dari GUI harus melewati `QueueClient` dan `QueueServer`.

---

## 3. Desain Arsitektur

### 3.1 Lapisan Aplikasi

AntriKampus dibagi menjadi empat lapisan utama.

#### A. Presentation Layer

**Komponen:** `QueueGUI`

Tanggung jawab:

- Menampilkan Student Dashboard atau Staff Dashboard.
- Mengambil input dari pengguna.
- Memanggil metode pada `QueueClient`.
- Menampilkan response dan pesan kesalahan.
- Memperbarui tampilan melalui tombol Refresh.

Lapisan ini tidak boleh berisi query SQL atau aturan pemilihan antrean.

#### B. Communication Layer

**Komponen:** `QueueClient` dan `QueueServer`

Tanggung jawab `QueueClient`:

- Membuat koneksi TCP.
- Mengubah request menjadi JSON.
- Mengirim request dengan delimiter newline.
- Membaca response sampai newline ditemukan.
- Menutup koneksi.
- Menangani timeout dan kesalahan socket.

Tanggung jawab `QueueServer`:

- Membuka server socket.
- Menerima koneksi client.
- Menangani setiap koneksi pada thread terpisah.
- Membaca dan memvalidasi request JSON.
- Memeriksa PIN untuk operasi petugas.
- Memanggil metode `QueueManager` yang sesuai.
- Mengirim response JSON.

#### C. Business Logic Layer

**Komponen:** `QueueManager` dan `Ticket`

Tanggung jawab `QueueManager`:

- Membuat tiket baru.
- Mengambil informasi antrean.
- Memeriksa status dan posisi tiket.
- Memilih tiket `WAITING` paling awal.
- Memastikan hanya ada satu tiket `SERVING`.
- Menyelesaikan tiket aktif.
- Menjaga agar operasi perubahan data tidak saling bertabrakan.

Tanggung jawab `Ticket`:

- Merepresentasikan satu data antrean.
- Menyimpan nomor tiket, nama mahasiswa, status, dan waktu terkait.
- Menyediakan representasi data yang dapat dikirim melalui response.

#### D. Data Access Layer

**Komponen:** `QueueRepository` dan `SQLiteQueueRepository`

Tanggung jawab `QueueRepository`:

- Mendefinisikan operasi penyimpanan yang dibutuhkan oleh `QueueManager`.

Tanggung jawab `SQLiteQueueRepository`:

- Membuat atau menginisialisasi tabel.
- Menyimpan tiket.
- Mencari tiket berdasarkan nomor.
- Mengambil tiket yang sedang dilayani.
- Mengambil daftar tiket yang menunggu.
- Memperbarui status tiket.

---

## 4. Desain Aktor dan Use Case

### 4.1 Aktor

| Aktor | Deskripsi | Hak Akses |
| --- | --- | --- |
| Mahasiswa | Pengguna yang membutuhkan layanan administrasi. | Mengambil nomor antrean, melihat informasi publik, dan memeriksa status tiket. |
| Petugas | Pengguna yang mengelola proses pelayanan. | Melihat informasi antrean lengkap, memanggil antrean, dan menyelesaikan pelayanan setelah PIN tervalidasi. |

### 4.2 Use Case Diagram

Diagram berikut menggambarkan hubungan aktor dengan fungsi utama sistem. Bentuk diagram menggunakan Mermaid flowchart dengan notasi use case agar dapat ditampilkan pada Markdown viewer yang mendukung Mermaid.

```mermaid
flowchart LR
    M[Mahasiswa]
    P[Petugas]

    subgraph AK["Sistem AntriKampus"]
        direction TB
        UC1((Mengambil Nomor Antrean))
        UC2((Melihat Antrean Publik))
        UC3((Memeriksa Status Tiket))
        UC4((Melihat Antrean Petugas))
        UC5((Memanggil Antrean Berikutnya))
        UC6((Menyelesaikan Pelayanan))
        UC7((Memvalidasi PIN Petugas))
    end

    M --- UC1
    M --- UC2
    M --- UC3

    P --- UC4
    P --- UC5
    P --- UC6

    UC4 -. include .-> UC7
    UC5 -. include .-> UC7
    UC6 -. include .-> UC7
```

### 4.3 Deskripsi Use Case

| ID | Use Case | Aktor | Prasyarat | Hasil |
| --- | --- | --- | --- | --- |
| UC-01 | Mengambil Nomor Antrean | Mahasiswa | Server dapat dihubungi dan nama telah diisi. | Tiket baru berstatus `WAITING` tersimpan di database. |
| UC-02 | Melihat Antrean Publik | Mahasiswa | Server dapat dihubungi. | Nomor yang dilayani dan daftar nomor menunggu ditampilkan tanpa nama mahasiswa. |
| UC-03 | Memeriksa Status Tiket | Mahasiswa | Mahasiswa memiliki nomor tiket. | Status, posisi, dan estimasi waktu tunggu ditampilkan. |
| UC-04 | Melihat Antrean Petugas | Petugas | PIN valid. | Daftar antrean lengkap beserta nama mahasiswa ditampilkan. |
| UC-05 | Memanggil Antrean Berikutnya | Petugas | PIN valid dan tidak ada tiket lain berstatus `SERVING`. | Tiket `WAITING` paling awal berubah menjadi `SERVING`. |
| UC-06 | Menyelesaikan Pelayanan | Petugas | PIN valid dan terdapat tiket berstatus `SERVING`. | Tiket aktif berubah menjadi `DONE`. |

### 4.4 Aturan Akses

- Mahasiswa tidak memerlukan akun atau PIN.
- Petugas harus memasukkan PIN untuk setiap command yang membutuhkan hak akses petugas.
- PIN divalidasi di server, bukan hanya di GUI.
- Nama mahasiswa tidak dikirim dalam response publik.
- Jika PIN tidak valid, server mengirim error `NOT_AUTHORIZED`.

---

## 5. Desain Class

### 5.1 Daftar Kelas

| Kelas | Tanggung Jawab Utama |
| --- | --- |
| `QueueGUI` | Menampilkan antarmuka dan meneruskan tindakan pengguna ke client. |
| `QueueClient` | Mengelola komunikasi TCP dan pertukaran JSON. |
| `QueueServer` | Menerima koneksi, memproses request, memvalidasi PIN, dan mengirim response. |
| `QueueManager` | Menjalankan aturan bisnis antrean. |
| `Ticket` | Merepresentasikan satu tiket antrean. |
| `QueueRepository` | Mendefinisikan abstraksi operasi database. |
| `SQLiteQueueRepository` | Mengimplementasikan operasi database menggunakan SQLite. |

### 5.2 Class Diagram

```mermaid
classDiagram
    class QueueGUI {
        -mode: UserRole
        -client: QueueClient
        +show_student_dashboard()
        +show_staff_dashboard()
        +refresh_queue()
        +display_ticket()
        +display_error()
    }

    class QueueClient {
        -host: str
        -port: int
        -timeout: float
        +send_request(request)
        +receive_response()
        +close_connection()
    }

    class QueueServer {
        -host: str
        -port: int
        -running: bool
        -staff_pin: str
        +start_server()
        +accept_connection()
        +handle_client()
        +is_valid_staff_pin(pin)
        +stop_server()
    }

    class QueueManager {
        -repository: QueueRepository
        -lock: Lock
        -average_service_minutes: int
        +create_ticket(name)
        +get_queue(role)
        +get_ticket(ticket_number)
        +get_position(ticket_number)
        +call_next()
        +complete_ticket(ticket_number)
    }

    class Ticket {
        -id: int
        -ticket_number: str
        -customer_name: str
        -status: str
        -created_at: datetime
        -called_at: datetime
        -completed_at: datetime
        +get_status()
        +to_dict()
    }

    class QueueRepository {
        <<interface>>
        +save_ticket(ticket)
        +find_ticket(ticket_number)
        +get_all_tickets()
        +get_next_waiting()
        +get_serving()
        +update_status(ticket_number, status)
    }

    class SQLiteQueueRepository {
        -db_path: str
        +initialize()
        +save_ticket(ticket)
        +find_ticket(ticket_number)
        +get_all_tickets()
        +get_next_waiting()
        +get_serving()
        +update_status(ticket_number, status)
    }

    QueueGUI --> QueueClient : uses
    QueueClient --> QueueServer : TCP / JSON
    QueueServer --> QueueManager : delegates
    QueueManager --> QueueRepository : uses
    QueueRepository <|.. SQLiteQueueRepository : implements
    QueueManager ..> Ticket : creates and updates
```

### 5.3 Penjelasan Kelas

#### A. `Ticket`

Kelas `Ticket` merepresentasikan satu antrean mahasiswa.

**Atribut:**

| Atribut | Tipe | Keterangan |
| --- | --- | --- |
| `id` | Integer | Primary key dari database. |
| `ticket_number` | String | Nomor antrean, misalnya `Q0001`. |
| `customer_name` | String | Nama mahasiswa. |
| `status` | String | `WAITING`, `SERVING`, atau `DONE`. |
| `created_at` | Datetime | Waktu tiket dibuat. |
| `called_at` | Datetime / None | Waktu tiket dipanggil. |
| `completed_at` | Datetime / None | Waktu pelayanan selesai. |

**Metode:**

- `get_status()` mengembalikan status tiket.
- `to_dict()` mengubah objek tiket menjadi dictionary agar mudah digunakan dalam proses response JSON.

Kelas ini tidak bertanggung jawab untuk membuat koneksi database atau mengirim data melalui socket.

#### B. `QueueRepository`

Kelas ini merupakan abstraksi penyimpanan data. Dalam Python, abstraksi dapat dibuat menggunakan `ABC` dan `@abstractmethod` dari modul `abc`.

Metode yang didefinisikan:

- `save_ticket(ticket)`
- `find_ticket(ticket_number)`
- `get_all_tickets()`
- `get_next_waiting()`
- `get_serving()`
- `update_status(ticket_number, status)`

`QueueRepository` tidak perlu mengetahui detail SQL atau lokasi file database.

#### C. `SQLiteQueueRepository`

Kelas ini mengimplementasikan `QueueRepository` menggunakan SQLite.

Tanggung jawabnya:

- Menginisialisasi tabel.
- Menjalankan query SQL.
- Mengubah hasil query menjadi objek atau dictionary yang dapat digunakan oleh `QueueManager`.
- Menyimpan perubahan status tiket.
- Mengelola transaksi database.

#### D. `QueueManager`

Kelas ini merupakan pusat aturan bisnis antrean.

| Metode | Fungsi |
| --- | --- |
| `create_ticket(name)` | Membuat dan menyimpan tiket baru. |
| `get_queue(role)` | Mengambil informasi antrean sesuai peran pengguna. |
| `get_ticket(ticket_number)` | Mengambil data satu tiket. |
| `get_position(ticket_number)` | Menghitung posisi tiket yang menunggu. |
| `call_next()` | Memanggil tiket `WAITING` paling awal jika tidak ada tiket aktif. |
| `complete_ticket(ticket_number)` | Mengubah tiket aktif menjadi `DONE`. |

`QueueManager` menggunakan `QueueRepository` untuk mengakses data. Dengan demikian, aturan antrean tidak bercampur dengan query SQL.

#### E. `QueueServer`

Kelas ini mengelola komunikasi dari sisi server.

Tanggung jawab:

- Membuka socket server.
- Menerima koneksi client.
- Menangani request pada thread terpisah.
- Membaca JSON dan memeriksa command.
- Memvalidasi PIN petugas untuk command yang membutuhkan otorisasi.
- Memanggil metode `QueueManager`.
- Mengubah hasil pemrosesan menjadi response JSON.
- Menangani kesalahan dan menutup koneksi.

#### F. `QueueClient`

Kelas ini digunakan GUI untuk berkomunikasi dengan server.

Tanggung jawab:

- Membuat koneksi ke host dan port server.
- Mengirim request JSON dengan newline.
- Membaca response sampai newline ditemukan.
- Mengembalikan response kepada GUI.
- Menangani timeout, koneksi gagal, dan kesalahan socket.
- Menutup koneksi setelah satu request-response.

GUI tidak perlu mengetahui detail `socket.sendall()` atau proses pembacaan byte.

#### G. `QueueGUI`

Kelas ini mengelola tampilan mahasiswa dan petugas.

Tanggung jawab:

- Menampilkan dashboard sesuai mode pengguna.
- Mengambil input nama, nomor tiket, dan PIN.
- Memanggil `QueueClient.send_request()`.
- Menampilkan nomor antrean, status, posisi, dan daftar antrean.
- Menampilkan pesan berhasil atau gagal.

GUI tidak boleh membuat nomor antrean atau mengubah status tiket secara langsung.

### 5.4 Relasi dan Alasan Pemisahan Kelas

1. `QueueGUI` menggunakan `QueueClient` agar tampilan tidak menangani jaringan secara langsung.
2. `QueueClient` berkomunikasi dengan `QueueServer` melalui TCP dan JSON.
3. `QueueServer` meneruskan operasi ke `QueueManager` agar pemrosesan bisnis tidak bercampur dengan socket.
4. `QueueManager` menggunakan `QueueRepository` agar tidak bergantung pada implementasi database tertentu.
5. `SQLiteQueueRepository` mengimplementasikan `QueueRepository` untuk menyimpan data di SQLite.
6. `QueueManager` membuat dan memperbarui objek `Ticket` sesuai aturan antrean.

---

## 6. Desain Data

### 6.1 Entitas Utama

Versi pertama hanya membutuhkan satu entitas utama, yaitu `Ticket`.

### 6.2 Struktur Tabel `tickets`

| Kolom | Tipe SQLite | Constraint | Keterangan |
| --- | --- | --- | --- |
| `id` | INTEGER | Primary Key, AUTOINCREMENT | ID internal tiket. |
| `ticket_number` | TEXT | NOT NULL, UNIQUE | Nomor antrean. |
| `customer_name` | TEXT | NOT NULL | Nama mahasiswa. |
| `status` | TEXT | NOT NULL | Status tiket. |
| `created_at` | TEXT | NOT NULL | Waktu pembuatan tiket dalam ISO 8601. |
| `called_at` | TEXT | NULL | Waktu tiket dipanggil. |
| `completed_at` | TEXT | NULL | Waktu tiket selesai. |

### 6.3 Contoh SQL Pembuatan Tabel

```sql
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_number TEXT NOT NULL UNIQUE,
    customer_name TEXT NOT NULL,
    status TEXT NOT NULL
        CHECK (status IN ('WAITING', 'SERVING', 'DONE')),
    created_at TEXT NOT NULL,
    called_at TEXT,
    completed_at TEXT
);
```

**Catatan:**

- `ticket_number` harus unik.
- `status` hanya boleh berisi tiga nilai yang disepakati.
- `called_at` dan `completed_at` boleh bernilai `NULL` sebelum waktunya tercatat.
- Data tiket tidak dihapus pada alur normal MVP.
- Nomor antrean harus tetap unik setelah server dimulai ulang.

### 6.4 Contoh Data

| id | ticket_number | customer_name | status | created_at |
| --- | --- | --- | --- | --- |
| 1 | Q0001 | Andi | DONE | 2026-12-15T09:00:00+07:00 |
| 2 | Q0002 | Budi | SERVING | 2026-12-15T09:02:00+07:00 |
| 3 | Q0003 | Citra | WAITING | 2026-12-15T09:04:00+07:00 |

Contoh tersebut hanya ilustrasi data, bukan hasil pengujian.

### 6.5 Aturan Waktu

- Waktu disimpan dalam format ISO 8601.
- Gunakan format yang konsisten untuk `created_at`, `called_at`, dan `completed_at`.
- Contoh: `2026-12-15T09:00:00+07:00`.
- Server menjadi pihak yang menentukan waktu, bukan client.

### 6.6 Pengelolaan Database pada Multi-thread

Karena server dapat menangani beberapa client secara bersamaan:

- Jangan menggunakan satu koneksi SQLite yang dibagikan sembarangan ke seluruh thread.
- Gunakan koneksi database yang dikelola dengan aman untuk setiap operasi atau thread.
- Tutup cursor dan koneksi setelah operasi selesai.
- Gunakan transaksi untuk operasi yang mengubah data.
- Gunakan `QueueManager` untuk mengoordinasikan operasi antrean yang kritis.

---

## 7. Desain Alur Aktivitas

### 7.1 Activity Diagram --- Mengambil Nomor Antrean

**Aktor:** Mahasiswa.

```mermaid
flowchart TD
    A([Mulai]) --> B[Mahasiswa memasukkan nama]
    B --> C[Menekan tombol Take Queue]
    C --> D{Nama valid?}

    D -- Tidak --> E[Tampilkan pesan validasi]
    E --> B

    D -- Ya --> F[QueueClient membuat request TAKE_TICKET]
    F --> G[QueueServer menerima dan memvalidasi request]
    G --> H{Request valid?}

    H -- Tidak --> I[Kirim response error]
    I --> J[Tampilkan pesan kesalahan]
    J --> Z([Selesai])

    H -- Ya --> K[QueueManager membuat tiket]
    K --> L[SQLiteQueueRepository menyimpan tiket]
    L --> M{Penyimpanan berhasil?}

    M -- Tidak --> N[Kirim response SERVER_ERROR]
    N --> J

    M -- Ya --> O[Server mengirim nomor dan status tiket]
    O --> P[GUI menampilkan nomor antrean]
    P --> Z
```

**Penjelasan:**

1. Mahasiswa mengisi nama melalui GUI.
2. GUI melakukan validasi awal agar input kosong tidak dikirim.
3. `QueueClient` mengirim `TAKE_TICKET`.
4. Server memvalidasi request kembali.
5. `QueueManager` membuat tiket dan meminta repository menyimpannya.
6. Jika penyimpanan berhasil, server mengirim nomor tiket dan status `WAITING`.
7. GUI menampilkan hasil kepada mahasiswa.

### 7.2 Activity Diagram --- Memanggil Antrean Berikutnya

**Aktor:** Petugas.

```mermaid
flowchart TD
    A([Mulai]) --> B[Petugas memasukkan PIN]
    B --> C[Menekan tombol Call Next]
    C --> D[Client mengirim request CALL_NEXT]
    D --> E[Server memvalidasi PIN]
    E --> F{PIN valid?}

    F -- Tidak --> G[Kirim NOT_AUTHORIZED]
    G --> H[Tampilkan pesan kesalahan]
    H --> Z([Selesai])

    F -- Ya --> I[QueueManager memeriksa tiket SERVING]
    I --> J{Ada tiket SERVING?}

    J -- Ya --> K[Kirim ALREADY_SERVING]
    K --> H

    J -- Tidak --> L[Ambil tiket WAITING paling awal]
    L --> M{Tiket tersedia?}

    M -- Tidak --> N[Kirim QUEUE_EMPTY]
    N --> H

    M -- Ya --> O[Ubah status menjadi SERVING dalam transaksi]
    O --> P[Catat called_at]
    P --> Q[Kirim response berhasil]
    Q --> R[Staff GUI memperbarui dashboard]
    R --> Z
```

**Penjelasan:**

- Validasi PIN dilakukan oleh server.
- `QueueManager` memeriksa apakah sudah ada tiket yang sedang dilayani.
- Jika belum ada, sistem memilih tiket `WAITING` paling awal.
- Perubahan status dan pencatatan waktu dilakukan sebagai satu operasi yang konsisten.
- Dashboard petugas diperbarui setelah response berhasil diterima.

### 7.3 Activity Diagram --- Menyelesaikan Pelayanan

**Aktor:** Petugas.

```mermaid
flowchart TD
    A([Mulai]) --> B[Petugas melihat tiket aktif]
    B --> C[Menekan tombol Complete]
    C --> D[Client mengirim COMPLETE_TICKET]
    D --> E[Server memvalidasi PIN]
    E --> F{PIN valid?}

    F -- Tidak --> G[Kirim NOT_AUTHORIZED]
    G --> H[Tampilkan pesan kesalahan]
    H --> Z([Selesai])

    F -- Ya --> I[Server memeriksa nomor tiket]
    I --> J{Tiket ditemukan dan berstatus SERVING?}

    J -- Tidak --> K[Kirim NOT_FOUND atau INVALID_STATUS]
    K --> H

    J -- Ya --> L[QueueManager mengubah status menjadi DONE]
    L --> M[Catat completed_at]
    M --> N[Simpan perubahan ke SQLite]
    N --> O[Kirim response berhasil]
    O --> P[Staff GUI memperbarui dashboard]
    P --> Z
```

**Penjelasan:**

- Petugas hanya dapat menyelesaikan tiket yang sedang berstatus `SERVING`.
- Server memvalidasi PIN dan kondisi tiket.
- Jika valid, status diubah menjadi `DONE` dan waktu selesai dicatat.
- Jika terjadi kesalahan, status tiket tidak boleh berubah.

---

## 8. Desain Siklus Status Tiket

### 8.1 State Diagram

```mermaid
stateDiagram-v2
    [*] --> WAITING : Tiket berhasil dibuat
    WAITING --> SERVING : Petugas memanggil tiket
    SERVING --> DONE : Petugas menyelesaikan pelayanan
    DONE --> [*]
```

### 8.2 Aturan Transisi

| Status Awal | Aksi | Status Akhir | Diizinkan |
| --- | --- | --- | --- |
| Belum ada | `TAKE_TICKET` berhasil | `WAITING` | Ya |
| `WAITING` | `CALL_NEXT` berhasil | `SERVING` | Ya |
| `SERVING` | `COMPLETE_TICKET` berhasil | `DONE` | Ya |
| `WAITING` | Langsung menjadi `DONE` | `DONE` | Tidak |
| `DONE` | Dipanggil kembali | `SERVING` | Tidak |
| `SERVING` | Dipanggil kembali | `SERVING` | Tidak |

Status tiket tidak boleh diubah langsung oleh GUI. Semua transisi harus melewati `QueueManager` di server.

---

## 9. Desain Perhitungan Posisi dan Estimasi Waktu

### 9.1 Posisi Antrean

Posisi dihitung hanya untuk tiket yang berstatus `WAITING`.

- Tiket `WAITING` paling awal memiliki posisi 1.
- Tiket `WAITING` berikutnya memiliki posisi 2, dan seterusnya.
- Tiket `SERVING` memiliki posisi 0.
- Tiket `DONE` memiliki posisi `null`.

### 9.2 Estimasi Waktu Tunggu

Nilai awal rata-rata waktu pelayanan adalah 5 menit per tiket.

$$
\text{Estimasi} = (\text{Position} - 1 + \text{Serving Count}) \times 5
$$

Keterangan:

- `Position` adalah posisi tiket di antara antrean `WAITING`.
- `Serving Count` bernilai 1 jika ada tiket `SERVING`, atau 0 jika tidak ada.

Contoh:

- Posisi tiket: 3.
- Ada satu tiket yang sedang dilayani.
- Estimasi: $((3 - 1 + 1) \times 5 = 15)$ menit.

Estimasi ini merupakan pendekatan sederhana. Sistem tidak menjamin bahwa pelayanan akan selesai tepat sesuai perkiraan.

---

## 10. Desain Antarmuka

### 10.1 Student Dashboard

Student Dashboard berfokus pada pengambilan nomor antrean dan pemantauan status.

**Komponen tampilan:**

| Komponen | Fungsi |
| --- | --- |
| Header | Menampilkan nama aplikasi dan status koneksi. |
| Input Nama | Mengambil nama mahasiswa. |
| Tombol Take Queue | Mengirim permintaan pembuatan tiket. |
| Ticket Result | Menampilkan nomor antrean yang diperoleh. |
| Input Nomor Tiket | Mengambil nomor untuk pemeriksaan status. |
| Tombol Check Ticket | Memeriksa status dan posisi tiket. |
| Current Ticket | Menampilkan nomor yang sedang dilayani. |
| Waiting List | Menampilkan daftar nomor yang menunggu. |
| Tombol Refresh | Meminta informasi antrean terbaru. |

**Sketsa sederhana:**

```text
+--------------------------------------------------+
|                  ANTRIKAMPUS                     |
|             Student Dashboard                   |
|                              Server: Connected  |
+--------------------------------------------------+
| AMBIL NOMOR ANTREAN                              |
| Nama: [________________________________]        |
|                              [ TAKE QUEUE ]      |
|                                                  |
| NOMOR ANTREAN ANDA                               |
|                    Q0003                         |
|                    WAITING                       |
+--------------------------------------------------+
| CEK STATUS ANTREAN                               |
| Nomor: [ Q0003______________________ ] [ CHECK ] |
| Status: WAITING                                  |
| Posisi: 2                                        |
| Estimasi: 10 menit                               |
+--------------------------------------------------+
| INFORMASI ANTREAN                                |
| Sedang dilayani: Q0001                           |
| Jumlah menunggu: 2                               |
| Menunggu: Q0002, Q0003                           |
|                              [ REFRESH ]         |
+--------------------------------------------------+
```

Sketsa hanya menunjukkan susunan informasi. Desain visual akhir dapat disesuaikan selama seluruh fungsi dan informasi tetap tersedia.

### 10.2 Staff Dashboard

Staff Dashboard berfokus pada pengelolaan antrean.

**Komponen tampilan:**

| Komponen | Fungsi |
| --- | --- |
| PIN Input | Mengambil PIN petugas. |
| Current Ticket | Menampilkan nomor dan nama yang sedang dilayani. |
| Waiting Queue Table | Menampilkan daftar tiket yang menunggu beserta nama mahasiswa. |
| Tombol Call Next | Memanggil tiket berikutnya. |
| Tombol Complete | Menyelesaikan tiket aktif. |
| Tombol Refresh | Memperbarui data antrean. |
| Connection Status | Menampilkan status koneksi server. |

**Sketsa sederhana:**

```text
+--------------------------------------------------+
|                  ANTRIKAMPUS                     |
|               Staff Dashboard                   |
|                              Server: Connected  |
+--------------------------------------------------+
| PIN PETUGAS: [____________]                      |
+--------------------------------------------------+
| SEDANG DILAYANI                                  |
| Nomor: Q0002                                     |
| Nama : Budi                                      |
|                                                  |
| [ CALL NEXT ]                 [ COMPLETE ]        |
+--------------------------------------------------+
| DAFTAR ANTREAN MENUNGGU                          |
|--------------------------------------------------|
| No.   Nomor       Nama Mahasiswa                 |
| 1     Q0003       Citra                          |
| 2     Q0004       Dedi                           |
| 3     Q0005       Eka                            |
|--------------------------------------------------|
| Jumlah menunggu: 3                               |
|                                      [ REFRESH ] |
+--------------------------------------------------+
```

### 10.3 Pedoman Visual

Gunakan pedoman warna dari PRD:

| Elemen | Warna |
| --- | --- |
| Primary | `#14213D` |
| Secondary | `#3B82F6` |
| Background | `#F8FAFC` |
| Success | `#16A34A` |
| Warning | `#F59E0B` |
| Text | `#1E293B` |

Prinsip UI:

- Nomor antrean harus terlihat jelas.
- Status selalu ditulis sebagai teks, tidak hanya dibedakan dengan warna.
- Tombol utama harus mudah ditemukan.
- Gunakan pesan konfirmasi atau hasil setelah operasi.
- Hindari elemen yang tidak diperlukan pada MVP.

---

## 11. Desain Penanganan Kesalahan

### 11.1 Kategori Kesalahan

| Kategori | Contoh | Penanganan |
| --- | --- | --- |
| Input | Nama kosong atau nomor tiket salah format. | Validasi sebelum request dan tampilkan pesan. |
| Network | Server tidak aktif atau timeout. | Tangani exception socket dan beri informasi koneksi. |
| Protocol | JSON tidak valid atau command tidak dikenal. | Server mengirim error protokol jika memungkinkan. |
| Authorization | PIN petugas salah. | Server mengirim `NOT_AUTHORIZED`. |
| Business Rule | Masih ada tiket `SERVING`. | Server mengirim `ALREADY_SERVING`. |
| Data | Nomor tiket tidak ditemukan. | Server mengirim `NOT_FOUND`. |
| Database | Query atau transaksi gagal. | Batalkan transaksi, catat detail di log server, dan kirim `SERVER_ERROR`. |

### 11.2 Prinsip Penanganan Kesalahan

1. Jangan menampilkan traceback kepada pengguna.
2. Catat detail teknis pada log server untuk debugging.
3. Jangan mengubah status tiket jika operasi gagal.
4. Tutup socket dan resource database setelah selesai digunakan.
5. Kegagalan satu client tidak boleh menghentikan server.
6. Client harus membedakan response error dari kegagalan koneksi.

---

## 12. Desain Concurrency

Server menggunakan `threading` agar dapat menangani lebih dari satu client.

### 12.1 Model Penanganan Client

```text
QueueServer
    |
    +-- Client A --> Thread A --> Handle Request A
    |
    +-- Client B --> Thread B --> Handle Request B
    |
    +-- Client C --> Thread C --> Handle Request C
```

### 12.2 Operasi yang Harus Dilindungi

Operasi berikut mengubah data dan harus disinkronkan:

- `create_ticket()`
- `call_next()`
- `complete_ticket()`

Gunakan `threading.Lock` pada bagian kritis di `QueueManager` dan transaksi database untuk menjaga konsistensi.

### 12.3 Contoh Risiko

Dua petugas atau dua request yang masuk hampir bersamaan dapat mencoba memanggil antrean berikutnya.

Tanpa sinkronisasi:

1. Request pertama memeriksa bahwa belum ada tiket `SERVING`.
2. Request kedua juga memeriksa kondisi yang sama.
3. Keduanya mengambil tiket `WAITING`.
4. Sistem berisiko memiliki lebih dari satu tiket `SERVING`.

Dengan sinkronisasi, proses pemeriksaan dan perubahan status dilakukan secara berurutan. Request kedua akan memeriksa kondisi setelah request pertama selesai.

---

## 13. Pemetaan Desain ke Protokol

| Command | Kelas yang Terlibat | Metode / Proses Utama |
| --- | --- | --- |
| `PING` | `QueueClient`, `QueueServer` | Pemeriksaan koneksi dan pengiriman `PONG`. |
| `TAKE_TICKET` | `QueueClient`, `QueueServer`, `QueueManager`, `Ticket`, `QueueRepository` | `create_ticket(name)`. |
| `GET_QUEUE` | `QueueClient`, `QueueServer`, `QueueManager`, `QueueRepository` | `get_queue(role)`. |
| `GET_TICKET` | `QueueClient`, `QueueServer`, `QueueManager`, `QueueRepository` | `get_ticket(ticket_number)` dan `get_position(ticket_number)`. |
| `CALL_NEXT` | `QueueClient`, `QueueServer`, `QueueManager`, `QueueRepository` | `call_next()`. |
| `COMPLETE_TICKET` | `QueueClient`, `QueueServer`, `QueueManager`, `QueueRepository` | `complete_ticket(ticket_number)`. |

Nama command, nama field, format response, dan kode error harus mengikuti `protocol.md`. Jika ada perubahan pada kontrak komunikasi, desain dan pengujian harus diperbarui.

---

## 14. Pemetaan Desain ke Kebutuhan PRD

| Kebutuhan PRD | Bagian Desain | Komponen Utama |
| --- | --- | --- |
| FR-01 --- Mengambil Nomor Antrean | Activity 7.1, Class Diagram | `QueueGUI`, `QueueClient`, `QueueServer`, `QueueManager`, `Ticket`, Repository |
| FR-02 --- Melihat Informasi Antrean | Use Case UC-02 dan UC-04, UI | `QueueGUI`, `QueueManager`, Repository |
| FR-03 --- Memeriksa Status dan Posisi | Use Case UC-03, Bagian 9 | `QueueGUI`, `QueueManager`, Repository |
| FR-04 --- Memanggil Antrean Berikutnya | Activity 7.2 | `QueueServer`, `QueueManager`, Repository |
| FR-05 --- Menyelesaikan Pelayanan | Activity 7.3 | `QueueServer`, `QueueManager`, Repository |
| FR-06 --- Penyimpanan Data | Bagian 6 | `SQLiteQueueRepository` |
| FR-07 --- Penanganan Koneksi dan Kesalahan | Bagian 11 | `QueueClient`, `QueueServer` |
| F11 --- Multi-client Support | Bagian 12 | `QueueServer`, `QueueManager` |

---

## 15. Keputusan Desain yang Tidak Boleh Diubah Sembarangan

Keputusan berikut menjadi acuan implementasi:

1. Server adalah satu-satunya pihak yang membuat nomor antrean dan mengubah status tiket.
2. Client tidak mengakses database secara langsung.
3. Komunikasi menggunakan TCP Socket dan JSON sesuai `protocol.md`.
4. Satu koneksi digunakan untuk satu request dan satu response.
5. Setiap pesan diakhiri newline.
6. Satu loket hanya memiliki satu tiket `SERVING`.
7. Urutan antrean mengikuti FIFO.
8. Status hanya dapat berubah `WAITING` → `SERVING` → `DONE`.
9. PIN petugas divalidasi di server.
10. Informasi publik tidak menampilkan nama mahasiswa.
11. Operasi yang mengubah data harus aman terhadap akses bersamaan.
12. Penyimpanan data menggunakan SQLite di sisi server.

Jika perubahan diperlukan, perubahan harus dibahas terlebih dahulu dan diterapkan konsisten pada PRD, `protocol.md`, source code, serta `test_plan.md`.

---

## 16. Kriteria Desain Siap Diimplementasikan

Desain dapat dianggap siap menjadi acuan implementasi jika:

- [ ] Seluruh aktor dan use case telah didefinisikan.
- [ ] Tanggung jawab setiap kelas telah dipahami.
- [ ] Relasi antarkelas telah disepakati.
- [ ] Struktur tabel `tickets` telah ditentukan.
- [ ] Alur mengambil tiket telah dijelaskan.
- [ ] Alur memanggil tiket telah dijelaskan.
- [ ] Alur menyelesaikan pelayanan telah dijelaskan.
- [ ] Aturan transisi status telah ditetapkan.
- [ ] Aturan akses mahasiswa dan petugas telah ditetapkan.
- [ ] Desain komunikasi sesuai `protocol.md`.
- [ ] Penanganan error dan concurrency telah dipertimbangkan.
- [ ] Tidak ada fitur di luar ruang lingkup MVP yang ditambahkan tanpa persetujuan.

---

## 17. Dokumen Terkait

| Dokumen | Fungsi |
| --- | --- |
| `PRD.md` | Menjelaskan masalah, tujuan, pengguna, ruang lingkup, dan kebutuhan produk. |
| `protocol.md` | Menetapkan kontrak komunikasi TCP dan JSON. |
| `test_plan.md` | Menetapkan skenario dan kriteria pengujian. |
| `user_guide.md` | Menjelaskan cara menggunakan aplikasi. |
| `troubleshooting.md` | Menjelaskan masalah umum dan langkah penyelesaiannya. |

---

**Akhir Dokumen --- AntriKampus System Design v1.0**
