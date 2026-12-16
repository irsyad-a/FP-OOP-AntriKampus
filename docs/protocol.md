# AntriKampus --- Communication Protocol

| Informasi | Keterangan |
| --- | --- |
| Nama produk | AntriKampus |
| Nama dokumen | Communication Protocol |
| Versi | 1.0 |
| Status | Draft --- kontrak komunikasi implementasi |
| Tanggal | 15 Desember 2026 |
| Transport | TCP Socket |
| Format pesan | JSON |
| Encoding | UTF-8 |
| Acuan | `PRD.md` versi 1.0 |

> **Tujuan dokumen:** Menetapkan aturan komunikasi antara Student Client atau Staff Client dengan Queue Server. Nama command, nama field, tipe data, aturan validasi, dan format response dalam dokumen ini harus digunakan secara konsisten pada implementasi client dan server.

---

## 1. Tujuan dan Ruang Lingkup

AntriKampus menggunakan komunikasi TCP Socket dengan JSON untuk mengirim permintaan dari client ke server dan mengembalikan hasil pemrosesan kepada client.

Dokumen ini mengatur:

1. Konfigurasi dan alur komunikasi TCP.
2. Format umum request dan response.
3. Daftar command yang didukung.
4. Field wajib dan tipe data.
5. Aturan validasi dan otorisasi petugas.
6. Kode kesalahan.
7. Penanganan koneksi dan permintaan bersamaan.
8. Ketentuan keamanan dan privasi.

Dokumen ini **tidak** mengatur tampilan GUI secara rinci atau struktur tabel SQLite secara lengkap. Hal tersebut dijelaskan pada `design.md`.

---

## 2. Prinsip Komunikasi

Prinsip yang harus diikuti:

- Server merupakan satu-satunya pusat pengelolaan antrean.
- Client tidak mengakses database SQLite secara langsung.
- Nomor antrean dibuat oleh server.
- Client mengirim perintah melalui request JSON.
- Server memvalidasi request sebelum menjalankan operasi.
- Server mengirim satu response untuk setiap request yang berhasil diterima dan diproses.
- Operasi yang mengubah data harus menjaga konsistensi antrean.
- Informasi nama mahasiswa hanya diberikan kepada client petugas setelah PIN tervalidasi.

---

## 3. Spesifikasi Koneksi

### 3.1 Konfigurasi Jaringan

| Parameter | Nilai / Ketentuan |
| --- | --- |
| Transport | TCP Socket |
| Encoding | UTF-8 |
| Format data | JSON |
| Message delimiter | Newline (`\n`) |
| Default port | `5050` |
| Bind address server | `0.0.0.0` agar dapat menerima koneksi melalui interface jaringan |
| Host client untuk pengujian satu komputer | `127.0.0.1` |
| Host client untuk pengujian LAN | Alamat IP komputer yang menjalankan server |
| Batas ukuran request | 4096 byte sebelum newline |
| Pola koneksi MVP | Satu koneksi untuk satu request dan satu response |

Port dan host sebaiknya disimpan sebagai konfigurasi agar dapat diubah tanpa mengedit logika antrean.

### 3.2 Message Framing

TCP merupakan aliran byte (*byte stream*), bukan protokol yang otomatis memisahkan pesan. Karena itu, AntriKampus menggunakan **newline-delimited JSON**.

Setiap request harus:

1. Berupa satu objek JSON.
2. Di-encode menggunakan UTF-8.
3. Diakhiri satu karakter newline (`\n`).

Response server mengikuti aturan yang sama.

Contoh data yang dikirim melalui socket:

```text
{"cmd":"PING"}\n
```

Karakter `\n` di atas merupakan delimiter pesan, bukan bagian dari objek JSON.

**Ketentuan implementasi:**

- Server membaca data sampai menemukan newline.
- Server tidak boleh menganggap satu pemanggilan `recv()` pasti menerima satu pesan JSON utuh.
- Jika data datang dalam beberapa bagian, server harus menggabungkannya sampai delimiter ditemukan.
- Jika ukuran request sebelum newline melebihi 4096 byte, server menolak request dengan `REQUEST_TOO_LARGE` jika koneksi masih memungkinkan untuk mengirim response.
- Setelah satu request diproses dan satu response dikirim, koneksi ditutup.

### 3.3 Siklus Satu Request

Alur komunikasi untuk setiap operasi:

```text
CLIENT                              SERVER
  |                                   |
  | -------- TCP connect ------------>|
  |                                   |
  | -------- JSON request ----------->|
  |                                   | membaca sampai newline
  |                                   | parse dan validasi JSON
  |                                   | jalankan command
  |                                   | akses QueueManager/Database
  |<------- JSON response ------------|
  |                                   |
  | -------- TCP close -------------->|
  |                                   |
```

Satu koneksi hanya digunakan untuk satu pasangan request-response. Client membuat koneksi baru untuk operasi berikutnya.

### 3.4 Timeout

Client harus menggunakan timeout koneksi dan pembacaan agar aplikasi tidak menunggu tanpa batas ketika server tidak merespons.

Nilai awal yang disarankan untuk pengujian lokal adalah **5 detik**. Nilai ini merupakan konfigurasi implementasi dan dapat disesuaikan berdasarkan hasil pengujian.

Jika koneksi gagal atau timeout:

- Client menampilkan pesan bahwa server tidak dapat dihubungi atau response tidak diterima.
- Client tidak boleh menganggap operasi berhasil tanpa response berhasil.
- Untuk operasi yang mengubah data, hasil dapat menjadi **tidak diketahui** apabila koneksi terputus setelah request terkirim. Client tidak boleh melakukan pengiriman ulang otomatis. Periksa kondisi antrean melalui Refresh atau dashboard petugas sebelum mengulangi operasi.

---

## 4. Format Umum Pesan

### 4.1 Request

Setiap request wajib memiliki field `cmd`.

```json
{
  "cmd": "COMMAND_NAME"
}
```

Ketentuan:

- `cmd` harus berupa string.
- Nama command menggunakan huruf kapital dan underscore.
- Field lain mengikuti kebutuhan masing-masing command.
- Field wajib yang hilang atau memiliki tipe data salah harus ditolak oleh server.

### 4.2 Response Berhasil

Setiap response berhasil wajib memiliki field `ok` dengan nilai boolean `true`.

```json
{
  "ok": true,
  "message": "Request processed successfully"
}
```

Field `message` bersifat opsional. Response command dapat memiliki field tambahan sesuai hasil operasinya.

### 4.3 Response Gagal

Setiap response gagal wajib memiliki:

- `ok`: boolean `false`.
- `error`: kode kesalahan.
- `message`: penjelasan singkat yang aman ditampilkan kepada pengguna.

```json
{
  "ok": false,
  "error": "NOT_FOUND",
  "message": "Ticket number was not found"
}
```

Server tidak boleh mengirim traceback, detail query SQL, PIN, atau informasi internal sensitif pada response kepada client.

### 4.4 Tipe Data

| Tipe | Contoh | Keterangan |
| --- | --- | --- |
| String | `"Q0001"` | Teks diapit tanda kutip ganda. |
| Integer | `2` | Bilangan bulat. |
| Boolean | `true`, `false` | Nilai benar atau salah. |
| Object | `{ "status": "WAITING" }` | Kumpulan pasangan key-value. |
| Array | `[{}, {}]` | Daftar objek atau nilai. |
| Null | `null` | Tidak ada nilai. |

Nama field dan tipe datanya harus sama pada client dan server.

---

## 5. Daftar Command

AntriKampus versi pertama mendukung enam command berikut.

| No. | Command | Pengguna | Memerlukan PIN | Fungsi |
| --- | --- | --- | --- | --- |
| 1 | `PING` | Semua client | Tidak | Memeriksa koneksi server. |
| 2 | `TAKE_TICKET` | Mahasiswa | Tidak | Membuat nomor antrean baru. |
| 3 | `GET_QUEUE` | Mahasiswa / Petugas | Khusus Petugas | Mengambil informasi antrean. |
| 4 | `GET_TICKET` | Mahasiswa | Tidak | Memeriksa status dan posisi tiket. |
| 5 | `CALL_NEXT` | Petugas | Ya | Memanggil antrean `WAITING` paling awal. |
| 6 | `COMPLETE_TICKET` | Petugas | Ya | Menyelesaikan tiket yang sedang dilayani. |

---

## 6. Spesifikasi Setiap Command

### 6.1 `PING`

**Tujuan:** Memeriksa apakah server dapat menerima koneksi dan memproses request.

**Request:**

```json
{
  "cmd": "PING"
}
```

**Response berhasil:**

```json
{
  "ok": true,
  "reply": "PONG"
}
```

**Aturan:**

- Tidak memerlukan PIN.
- Tidak mengubah data antrean.
- Digunakan untuk memeriksa koneksi server.

### 6.2 `TAKE_TICKET`

**Tujuan:** Membuat nomor antrean baru untuk mahasiswa.

**Request:**

```json
{
  "cmd": "TAKE_TICKET",
  "name": "Andi"
}
```

**Field request:**

| Field | Tipe | Wajib | Ketentuan |
| --- | --- | --- | --- |
| `cmd` | String | Ya | Harus bernilai `TAKE_TICKET`. |
| `name` | String | Ya | Setelah spasi awal/akhir dihapus, tidak boleh kosong dan maksimal 50 karakter. |

**Response berhasil:**

```json
{
  "ok": true,
  "ticket_number": "Q0001",
  "status": "WAITING",
  "created_at": "2026-12-15T09:00:00+07:00"
}
```

**Aturan pemrosesan:**

1. Server memvalidasi field `name`.
2. Server menghapus spasi di awal dan akhir nama.
3. Server membuat nomor antrean.
4. Server menyimpan tiket ke SQLite.
5. Server mengirim response berhasil setelah penyimpanan berhasil.

**Aturan nomor antrean:**

- Format: huruf `Q` diikuti nomor urut minimal empat digit.
- Contoh: `Q0001`, `Q0002`, `Q9999`, `Q10000`.
- Nomor dibuat oleh server berdasarkan identitas data yang disimpan.
- Nomor harus unik dan tidak boleh kembali ke awal setelah server dimulai ulang.
- Versi pertama tidak melakukan reset nomor otomatis setiap hari.

**Kemungkinan error:**

- `VALIDATION_ERROR`: nama kosong atau lebih dari 50 karakter.
- `SERVER_ERROR`: kegagalan internal saat membuat atau menyimpan tiket.

### 6.3 `GET_QUEUE`

**Tujuan:** Mengambil informasi antrean terbaru.

Command ini memiliki dua mode berdasarkan field `role`.

#### A. Request Mahasiswa

```json
{
  "cmd": "GET_QUEUE",
  "role": "STUDENT"
}
```

**Field request:**

| Field | Tipe | Wajib | Ketentuan |
| --- | --- | --- | --- |
| `cmd` | String | Ya | Harus bernilai `GET_QUEUE`. |
| `role` | String | Ya | Harus bernilai `STUDENT` atau `STAFF`. |

**Contoh response mahasiswa:**

```json
{
  "ok": true,
  "current_ticket": {
    "ticket_number": "Q0001",
    "status": "SERVING"
  },
  "waiting_count": 2,
  "waiting_tickets": [
    {
      "ticket_number": "Q0002",
      "status": "WAITING"
    },
    {
      "ticket_number": "Q0003",
      "status": "WAITING"
    }
  ]
}
```

Informasi publik tidak boleh memuat `customer_name`.

#### B. Request Petugas

```json
{
  "cmd": "GET_QUEUE",
  "role": "STAFF",
  "staff_pin": "1234"
}
```

**Field tambahan:**

| Field | Tipe | Wajib | Ketentuan |
| --- | --- | --- | --- |
| `staff_pin` | String | Jika `role` adalah `STAFF` | Harus cocok dengan PIN yang dikonfigurasi di server. |

**Contoh response petugas:**

```json
{
  "ok": true,
  "current_ticket": {
    "ticket_number": "Q0001",
    "customer_name": "Andi",
    "status": "SERVING"
  },
  "waiting_count": 2,
  "waiting_tickets": [
    {
      "ticket_number": "Q0002",
      "customer_name": "Budi",
      "status": "WAITING"
    },
    {
      "ticket_number": "Q0003",
      "customer_name": "Citra",
      "status": "WAITING"
    }
  ]
}
```

**Aturan pemrosesan:**

- `role` harus bernilai `STUDENT` atau `STAFF`.
- Jika `role` adalah `STUDENT`, server hanya mengirim informasi publik.
- Jika `role` adalah `STAFF`, server wajib memvalidasi `staff_pin`.
- Jika PIN salah atau tidak tersedia, server mengirim `NOT_AUTHORIZED`.
- Daftar tiket `WAITING` diurutkan berdasarkan FIFO.
- `waiting_count` adalah jumlah tiket yang berstatus `WAITING`.
- Jika tidak ada tiket yang sedang dilayani, `current_ticket` bernilai `null`.
- Jika tidak ada tiket yang menunggu, `waiting_tickets` berupa array kosong (`[]`).

### 6.4 `GET_TICKET`

**Tujuan:** Memeriksa status, posisi, dan perkiraan waktu tunggu satu nomor antrean.

**Request:**

```json
{
  "cmd": "GET_TICKET",
  "ticket_number": "Q0003"
}
```

**Field request:**

| Field | Tipe | Wajib | Ketentuan |
| --- | --- | --- | --- |
| `cmd` | String | Ya | Harus bernilai `GET_TICKET`. |
| `ticket_number` | String | Ya | Nomor tiket yang ingin diperiksa. |

**Contoh response jika tiket masih menunggu:**

```json
{
  "ok": true,
  "ticket_number": "Q0003",
  "status": "WAITING",
  "position": 2,
  "estimated_wait_minutes": 10
}
```

**Contoh response jika tiket sedang dilayani:**

```json
{
  "ok": true,
  "ticket_number": "Q0003",
  "status": "SERVING",
  "position": 0,
  "estimated_wait_minutes": 0
}
```

**Contoh response jika pelayanan selesai:**

```json
{
  "ok": true,
  "ticket_number": "Q0003",
  "status": "DONE",
  "position": null,
  "estimated_wait_minutes": null
}
```

**Aturan posisi dan estimasi:**

- `position` dihitung di antara tiket berstatus `WAITING`, dimulai dari 1.
- Tiket `WAITING` paling awal memiliki posisi 1.
- Jika tiket berstatus `SERVING`, posisi dan estimasi bernilai 0.
- Jika tiket berstatus `DONE`, posisi dan estimasi bernilai `null`.
- Estimasi waktu menggunakan rata-rata 5 menit per tiket.
- Untuk tiket `WAITING`, jumlah tiket di depan adalah jumlah tiket `WAITING` yang lebih dahulu terdaftar ditambah 1 jika ada tiket `SERVING`.

Rumus untuk tiket yang masih menunggu:

$$
\text{Estimasi} = (\text{Position} - 1 + \text{Serving Count}) \times 5
$$

`Serving Count` bernilai 1 jika ada tiket yang sedang dilayani, dan 0 jika tidak ada.

**Contoh:**

Jika `Q0003` memiliki posisi 2 dan ada satu tiket `SERVING`, maka:

$$
(2 - 1 + 1) \times 5 = 10 \text{ menit}
$$

**Kemungkinan error:**

- `INVALID_REQUEST`: field `ticket_number` tidak tersedia atau bukan string.
- `NOT_FOUND`: nomor tiket tidak ditemukan.

Response tidak boleh menyertakan nama mahasiswa.

### 6.5 `CALL_NEXT`

**Tujuan:** Memanggil tiket `WAITING` paling awal.

**Request:**

```json
{
  "cmd": "CALL_NEXT",
  "staff_pin": "1234"
}
```

**Field request:**

| Field | Tipe | Wajib | Ketentuan |
| --- | --- | --- | --- |
| `cmd` | String | Ya | Harus bernilai `CALL_NEXT`. |
| `staff_pin` | String | Ya | PIN petugas yang akan diverifikasi server. |

**Response berhasil:**

```json
{
  "ok": true,
  "ticket_number": "Q0002",
  "customer_name": "Budi",
  "status": "SERVING",
  "called_at": "2026-12-15T09:05:00+07:00"
}
```

**Aturan pemrosesan:**

1. Server memvalidasi PIN petugas.
2. Server memeriksa apakah sudah ada tiket `SERVING`.
3. Jika masih ada tiket `SERVING`, server menolak operasi.
4. Jika tidak ada tiket `SERVING`, server mencari tiket `WAITING` paling awal.
5. Jika tiket tersedia, server mengubah statusnya menjadi `SERVING`.
6. Server mencatat `called_at`.
7. Server menyimpan perubahan dan mengirim response berhasil.

**Kemungkinan error:**

- `NOT_AUTHORIZED`: PIN salah atau tidak tersedia.
- `ALREADY_SERVING`: masih ada tiket yang sedang dilayani.
- `QUEUE_EMPTY`: tidak ada tiket berstatus `WAITING`.
- `SERVER_ERROR`: kegagalan internal saat memproses operasi.

Pemilihan tiket dan perubahan status harus dilakukan sebagai satu operasi yang terlindungi dari akses bersamaan.

### 6.6 `COMPLETE_TICKET`

**Tujuan:** Menyelesaikan tiket yang sedang dilayani.

**Request:**

```json
{
  "cmd": "COMPLETE_TICKET",
  "staff_pin": "1234",
  "ticket_number": "Q0002"
}
```

**Field request:**

| Field | Tipe | Wajib | Ketentuan |
| --- | --- | --- | --- |
| `cmd` | String | Ya | Harus bernilai `COMPLETE_TICKET`. |
| `staff_pin` | String | Ya | PIN petugas yang akan diverifikasi server. |
| `ticket_number` | String | Ya | Nomor tiket yang akan diselesaikan. |

**Response berhasil:**

```json
{
  "ok": true,
  "ticket_number": "Q0002",
  "status": "DONE",
  "completed_at": "2026-12-15T09:10:00+07:00"
}
```

**Aturan pemrosesan:**

1. Server memvalidasi PIN petugas.
2. Server memeriksa apakah nomor tiket ditemukan.
3. Server memastikan tiket tersebut merupakan tiket yang sedang berstatus `SERVING`.
4. Server mengubah status menjadi `DONE`.
5. Server mencatat `completed_at`.
6. Server menyimpan perubahan.
7. Server mengirim response berhasil.

**Kemungkinan error:**

- `NOT_AUTHORIZED`: PIN salah atau tidak tersedia.
- `NOT_FOUND`: nomor tiket tidak ditemukan.
- `NO_ACTIVE_TICKET`: tidak ada tiket yang sedang berstatus `SERVING`.
- `INVALID_STATUS`: tiket ditemukan tetapi tidak berstatus `SERVING`.
- `SERVER_ERROR`: kegagalan internal saat memperbarui data.

Jika terjadi error, status tiket tidak boleh berubah.

---

## 7. Format Kode Error

Server menggunakan kode error berikut agar client dapat menangani kesalahan secara konsisten.

| Error Code | Kondisi | Tindakan Client yang Disarankan |
| --- | --- | --- |
| `INVALID_JSON` | Pesan bukan JSON yang valid. | Tampilkan pesan request tidak valid. |
| `INVALID_REQUEST` | Field wajib tidak ada atau tipe data salah. | Periksa format request. |
| `UNKNOWN_COMMAND` | Command tidak dikenal. | Periksa nama command pada client. |
| `VALIDATION_ERROR` | Data input tidak memenuhi aturan. | Minta pengguna memperbaiki input. |
| `NOT_FOUND` | Nomor tiket tidak ditemukan. | Periksa kembali nomor tiket. |
| `NOT_AUTHORIZED` | PIN petugas salah atau tidak tersedia. | Minta petugas memasukkan PIN kembali. |
| `QUEUE_EMPTY` | Tidak ada tiket `WAITING`. | Tampilkan informasi antrean kosong. |
| `ALREADY_SERVING` | Masih ada tiket `SERVING`. | Selesaikan tiket aktif terlebih dahulu. |
| `NO_ACTIVE_TICKET` | Tidak ada tiket yang sedang dilayani. | Perbarui informasi antrean. |
| `INVALID_STATUS` | Operasi tidak sesuai status tiket. | Perbarui data dan periksa status tiket. |
| `REQUEST_TOO_LARGE` | Ukuran request melewati batas. | Periksa ukuran dan struktur request. |
| `SERVER_ERROR` | Terjadi kesalahan internal. | Tampilkan pesan umum dan catat detail pada log server. |

### 7.1 Bentuk Response Error

Semua error aplikasi menggunakan format berikut:

```json
{
  "ok": false,
  "error": "NOT_AUTHORIZED",
  "message": "Staff PIN is invalid"
}
```

Pesan pada field `message` boleh disesuaikan untuk bahasa antarmuka, tetapi nilai `error` harus tetap mengikuti daftar kode di atas.

### 7.2 Error Koneksi

Tidak semua kegagalan dapat dikirim sebagai JSON. Jika server tidak aktif, koneksi terputus sebelum response dikirim, atau terjadi timeout, client mungkin tidak menerima response apa pun.

Dalam kondisi tersebut:

- Client menangani exception socket.
- Client menampilkan pesan koneksi gagal atau response tidak diterima.
- Client tidak menganggap request berhasil.
- Detail teknis dicatat pada log untuk membantu debugging.

---

## 8. Aturan Validasi Data

Server wajib melakukan validasi. Validasi pada GUI client hanya untuk membantu pengguna dan tidak menggantikan validasi server.

| Data | Aturan |
| --- | --- |
| `cmd` | Wajib string dan harus termasuk command yang didukung. |
| `name` | Wajib string, di-trim, tidak kosong, maksimal 50 karakter. |
| `role` | Hanya `STUDENT` atau `STAFF`. |
| `staff_pin` | Wajib untuk operasi petugas dan harus cocok dengan konfigurasi server. |
| `ticket_number` | String dengan format huruf `Q` diikuti minimal empat digit. |
| `position` | Integer positif untuk status `WAITING`; 0 untuk `SERVING`; `null` untuk `DONE`. |
| `estimated_wait_minutes` | Integer non-negatif atau `null` sesuai status tiket. |
| `waiting_tickets` | Array; dapat berupa array kosong jika tidak ada antrean menunggu. |
| `current_ticket` | Object atau `null`. |

Server boleh mengabaikan field tambahan yang tidak digunakan oleh command, tetapi field wajib dan tipe datanya harus tetap divalidasi.

---

## 9. Aturan Status dan Konsistensi Antrean

### 9.1 Transisi Status

Transisi status yang diperbolehkan:

```text
WAITING  -->  SERVING  -->  DONE
```

Server menolak perubahan status yang tidak sesuai dengan alur tersebut.

### 9.2 Aturan FIFO

- Tiket `WAITING` dipilih berdasarkan waktu pendaftaran paling awal.
- Jika waktu pendaftaran sama, gunakan ID database sebagai pemecah urutan.
- Client tidak boleh menentukan sendiri tiket mana yang dipanggil.
- Server menjadi sumber kebenaran untuk urutan antrean.

### 9.3 Satu Tiket Aktif

Dalam satu loket, maksimal hanya ada satu tiket berstatus `SERVING`.

Sebelum `CALL_NEXT` dijalankan, server harus memastikan tidak ada tiket `SERVING` lain.

### 9.4 Concurrency

Karena server dapat menangani beberapa client menggunakan thread, operasi yang mengubah data harus dilindungi dari konflik.

Ketentuan implementasi:

1. Gunakan mekanisme sinkronisasi, misalnya `threading.Lock`, pada operasi kritis di QueueManager.
2. Gunakan transaksi database untuk operasi yang mengubah data.
3. Pemilihan tiket `WAITING` dan perubahan menjadi `SERVING` harus diperlakukan sebagai satu operasi atomik.
4. Constraint database harus menjamin keunikan nomor tiket.
5. Satu thread yang menangani client terputus tidak boleh menghentikan thread client lain.
6. Koneksi database harus dikelola dengan aman untuk penggunaan beberapa thread.

---

## 10. Keamanan dan Privasi

### 10.1 PIN Petugas

- PIN diverifikasi di server.
- PIN tidak boleh ditanam langsung pada source code client.
- Untuk prototipe, PIN dapat dibaca server dari environment variable `ANTRIKAMPUS_STAFF_PIN`.
- Nilai PIN tidak boleh ditampilkan pada log atau response.
- PIN tidak boleh dimasukkan ke repository publik.

### 10.2 Data Mahasiswa

- Response untuk role `STUDENT` tidak boleh menyertakan nama mahasiswa.
- Response `GET_TICKET` tidak boleh menyertakan nama mahasiswa.
- Nama mahasiswa hanya boleh dikirim pada response untuk role `STAFF` setelah PIN valid.

### 10.3 Batas Keamanan Prototipe

Prototipe menggunakan TCP tanpa TLS. Artinya, isi komunikasi, termasuk PIN petugas, tidak dienkripsi selama transmisi.

Karena itu:

- Gunakan hanya pada jaringan lokal tepercaya untuk demonstrasi akademik.
- Jangan mengekspos server ke jaringan publik.
- Jangan menganggap mekanisme PIN ini cukup untuk sistem produksi.
- TLS dan mekanisme autentikasi yang lebih kuat berada di luar ruang lingkup MVP.

---

## 11. Contoh Pertukaran Pesan Lengkap

Bagian ini memperlihatkan urutan request-response untuk skenario sederhana.

### Langkah 1 --- Memeriksa Koneksi

Request:

```json
{
  "cmd": "PING"
}
```

Response:

```json
{
  "ok": true,
  "reply": "PONG"
}
```

### Langkah 2 --- Mahasiswa Mengambil Antrean

Request:

```json
{
  "cmd": "TAKE_TICKET",
  "name": "Andi"
}
```

Response:

```json
{
  "ok": true,
  "ticket_number": "Q0001",
  "status": "WAITING",
  "created_at": "2026-12-15T09:00:00+07:00"
}
```

### Langkah 3 --- Mahasiswa Memeriksa Antrean

Request:

```json
{
  "cmd": "GET_QUEUE",
  "role": "STUDENT"
}
```

Response:

```json
{
  "ok": true,
  "current_ticket": null,
  "waiting_count": 1,
  "waiting_tickets": [
    {
      "ticket_number": "Q0001",
      "status": "WAITING"
    }
  ]
}
```

### Langkah 4 --- Petugas Memanggil Antrean

Request:

```json
{
  "cmd": "CALL_NEXT",
  "staff_pin": "1234"
}
```

Response:

```json
{
  "ok": true,
  "ticket_number": "Q0001",
  "customer_name": "Andi",
  "status": "SERVING",
  "called_at": "2026-12-15T09:05:00+07:00"
}
```

### Langkah 5 --- Mahasiswa Memeriksa Status

Request:

```json
{
  "cmd": "GET_TICKET",
  "ticket_number": "Q0001"
}
```

Response:

```json
{
  "ok": true,
  "ticket_number": "Q0001",
  "status": "SERVING",
  "position": 0,
  "estimated_wait_minutes": 0
}
```

### Langkah 6 --- Petugas Menyelesaikan Pelayanan

Request:

```json
{
  "cmd": "COMPLETE_TICKET",
  "staff_pin": "1234",
  "ticket_number": "Q0001"
}
```

Response:

```json
{
  "ok": true,
  "ticket_number": "Q0001",
  "status": "DONE",
  "completed_at": "2026-12-15T09:10:00+07:00"
}
```

---

## 12. Pemetaan Command ke Kebutuhan PRD

| Command | Kebutuhan PRD | Hasil yang Diharapkan |
| --- | --- | --- |
| `PING` | FR-07 | Client dapat memeriksa koneksi server. |
| `TAKE_TICKET` | FR-01, FR-06 | Tiket dibuat server dan tersimpan di SQLite. |
| `GET_QUEUE` | FR-02, FR-08 | Informasi antrean terbaru ditampilkan sesuai hak akses. |
| `GET_TICKET` | FR-03, FR-05 | Status, posisi, dan estimasi waktu tunggu dapat diperiksa. |
| `CALL_NEXT` | FR-04 | Tiket `WAITING` paling awal berubah menjadi `SERVING`. |
| `COMPLETE_TICKET` | FR-05 | Tiket aktif berubah menjadi `DONE`. |

`Multi-client Support` dan `Concurrency` berlaku pada seluruh command yang relevan, terutama command yang mengubah data.

---

## 13. Checklist Implementasi Protokol

Gunakan checklist ini saat mengembangkan client dan server.

### Server

- [ ] Server membuka TCP socket pada host dan port konfigurasi.
- [ ] Server menerima koneksi dari beberapa client.
- [ ] Server membaca request sampai newline ditemukan.
- [ ] Server membatasi ukuran request maksimal 4096 byte sebelum newline.
- [ ] Server mem-parse JSON dan memvalidasi struktur request.
- [ ] Server mengenali keenam command.
- [ ] Server mengirim response JSON dengan delimiter newline.
- [ ] Server menutup koneksi setelah satu response.
- [ ] Server memvalidasi PIN untuk command petugas.
- [ ] Server tidak mengirim nama mahasiswa pada response publik.
- [ ] Server menangani error tanpa menghentikan seluruh proses.
- [ ] Operasi yang mengubah antrean terlindungi dari konflik thread.

### Client

- [ ] Client menggunakan host dan port dari konfigurasi.
- [ ] Client mengirim JSON dengan encoding UTF-8.
- [ ] Client menambahkan newline pada akhir request.
- [ ] Client membaca response sampai newline ditemukan.
- [ ] Client menggunakan timeout.
- [ ] Client memeriksa nilai `ok` sebelum menampilkan hasil berhasil.
- [ ] Client menangani response error.
- [ ] Client menangani kegagalan koneksi dan timeout.
- [ ] Client menutup socket setelah request-response selesai.
- [ ] Client tidak mengakses SQLite secara langsung.
- [ ] Client tidak menyimpan PIN di source code.

### Konsistensi

- [ ] Nama command di client sama dengan dokumen ini.
- [ ] Nama field request sama dengan dokumen ini.
- [ ] Nama field response sama dengan dokumen ini.
- [ ] Tipe data sesuai dengan spesifikasi.
- [ ] Kode error sama dengan daftar yang ditetapkan.
- [ ] Contoh request-response dapat diuji melalui client sederhana.

---

## 14. Aturan Perubahan Protokol

Protokol merupakan kontrak antara client dan server. Perubahan pada nama command, nama field, tipe data, atau struktur response dapat menyebabkan ketidakcocokan implementasi.

Jika perubahan diperlukan:

1. Catat alasan perubahan.
2. Perbarui dokumen `protocol.md`.
3. Perbarui handler server.
4. Perbarui pemanggilan pada client.
5. Perbarui test plan dan test cases terkait.
6. Jalankan kembali pengujian komunikasi dan integrasi.

Jangan mengubah format request atau response hanya pada salah satu sisi.

---

## 15. Dokumen Terkait

| Dokumen | Hubungan dengan Protokol |
| --- | --- |
| `PRD.md` | Menentukan kebutuhan produk dan perilaku yang harus didukung. |
| `design.md` | Menjelaskan arsitektur, kelas, dan alur sistem yang menggunakan protokol ini. |
| `test_plan.md` | Menguji request, response, error, koneksi, dan concurrency. |
| `user_guide.md` | Menjelaskan penggunaan fungsi aplikasi dari sisi pengguna. |
| `troubleshooting.md` | Menjelaskan penanganan masalah komunikasi dan koneksi. |

---

**Akhir Dokumen --- AntriKampus Communication Protocol v1.0**
