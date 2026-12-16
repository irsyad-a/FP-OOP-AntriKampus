# AntriKampus --- Product Requirements Document (PRD)

| Informasi | Keterangan |
| --- | --- |
| Nama produk | AntriKampus |
| Jenis dokumen | Product Requirements Document (PRD) |
| Versi | 1.0 |
| Status | Draft --- acuan awal implementasi |
| Tanggal | 15 Desember 2026 |
| Platform | Aplikasi desktop berbasis client--server |
| Bahasa pemrograman | Python 3 |

> **Tujuan dokumen:** PRD ini menjadi acuan kebutuhan produk dan batasan pengembangan AntriKampus. Implementasi harus mengikuti kebutuhan yang disepakati di sini. Perubahan fitur atau arsitektur perlu dicatat dan disetujui sebelum diterapkan.

---

## 1. Ringkasan Produk

AntriKampus adalah aplikasi antrean digital sederhana untuk membantu pengelolaan layanan administrasi kampus. Mahasiswa dapat mengambil nomor antrean dan memeriksa status antreannya melalui aplikasi client. Petugas dapat melihat daftar antrean, memanggil mahasiswa berikutnya, dan menyelesaikan pelayanan melalui aplikasi petugas.

Sistem menggunakan arsitektur **client--server**. Seluruh aturan antrean dan penyimpanan data dikelola oleh server. Client berkomunikasi dengan server menggunakan TCP Socket dengan pesan JSON. Data antrean disimpan dalam database SQLite.

### 1.1 Pernyataan Masalah

Pengelolaan antrean secara manual dapat menimbulkan beberapa kendala:

1. Mahasiswa perlu bertanya langsung kepada petugas untuk mengetahui kondisi antrean.
2. Mahasiswa tidak selalu mengetahui nomor yang sedang dilayani dan posisi antreannya.
3. Petugas perlu memberikan informasi antrean secara berulang.
4. Pencatatan manual berisiko menimbulkan nomor terlewat, urutan tidak konsisten, atau data sulit ditelusuri.
5. Informasi antrean dapat berbeda apabila pencatatan dilakukan pada beberapa tempat tanpa sumber data terpusat.

AntriKampus menawarkan pencatatan antrean terpusat agar mahasiswa dan petugas memperoleh informasi dari sumber data yang sama.

> **Catatan validasi masalah:** poin-poin di atas merupakan dasar atau hipotesis perancangan. Jika laporan akhir menyatakan masalah tersebut sebagai kondisi nyata di kampus, tim perlu mendukungnya dengan observasi atau wawancara singkat.

### 1.2 Solusi yang Ditawarkan

AntriKampus menyediakan satu server sebagai pusat pengelolaan antrean. Mahasiswa dan petugas menggunakan client masing-masing untuk mengirim permintaan dan menerima informasi antrean. Server memvalidasi setiap permintaan, menerapkan aturan antrean, lalu menyimpan perubahan ke SQLite.

---

## 2. Tujuan Produk

Tujuan pengembangan AntriKampus adalah:

1. Memungkinkan mahasiswa mengambil nomor antrean melalui aplikasi.
2. Menyediakan informasi nomor yang sedang dilayani dan antrean yang menunggu.
3. Memungkinkan mahasiswa memeriksa status dan posisi nomor antreannya.
4. Membantu petugas memanggil antrean berikutnya dan menyelesaikan pelayanan.
5. Menyimpan data antrean secara persisten agar tidak hilang ketika server dimulai ulang secara normal.
6. Menerapkan konsep Object-Oriented Programming (OOP), GUI, TCP Socket, JSON, database, dan multithreading dalam satu aplikasi yang dapat didemonstrasikan.

---

## 3. Target Pengguna

### 3.1 Mahasiswa

Mahasiswa adalah pengguna yang membutuhkan layanan administrasi kampus.

**Kebutuhan mahasiswa:**

- Mengambil nomor antrean dengan memasukkan nama.
- Melihat nomor antrean yang sedang dilayani.
- Melihat jumlah antrean yang menunggu.
- Memeriksa status nomor antreannya.
- Mengetahui posisi antrean dan perkiraan waktu tunggu.

### 3.2 Petugas

Petugas adalah pengguna yang mengelola urutan dan status pelayanan.

**Kebutuhan petugas:**

- Mengakses fungsi petugas menggunakan PIN.
- Melihat daftar antrean beserta nama mahasiswa.
- Melihat nomor yang sedang dilayani.
- Memanggil antrean berikutnya.
- Menyelesaikan pelayanan pada antrean aktif.

---

## 4. Ruang Lingkup Produk

### 4.1 Fitur yang Termasuk (In-Scope)

| ID | Fitur | Deskripsi |
| --- | --- | --- |
| F01 | Take Queue | Mahasiswa memasukkan nama dan mengambil nomor antrean. |
| F02 | Queue Dashboard | Menampilkan nomor yang sedang dilayani dan antrean yang menunggu. |
| F03 | Check Ticket | Mahasiswa memeriksa status nomor antreannya. |
| F04 | Queue Position | Menampilkan posisi antrean mahasiswa. |
| F05 | Estimated Waiting Time | Menampilkan estimasi waktu tunggu berdasarkan aturan sederhana. |
| F06 | Call Next | Petugas memanggil antrean WAITING paling awal. |
| F07 | Complete Ticket | Petugas menyelesaikan antrean yang sedang dilayani. |
| F08 | Refresh Queue | Client meminta informasi antrean terbaru dari server. |
| F09 | Data Persistence | Server menyimpan data antrean pada SQLite. |
| F10 | Connection Handling | Client menampilkan pesan yang sesuai ketika server tidak dapat dihubungi. |
| F11 | Multi-client Support | Server menangani koneksi dari lebih dari satu client. |

### 4.2 Fitur yang Tidak Termasuk (Out-of-Scope)

Fitur berikut tidak dikembangkan pada versi pertama:

- Registrasi dan login akun mahasiswa.
- Banyak jenis layanan atau banyak loket.
- Notifikasi melalui WhatsApp, SMS, atau email.
- Pembayaran layanan.
- Aplikasi Android atau iOS.
- Deployment cloud atau hosting publik.
- Integrasi sistem akademik kampus.
- Rekomendasi atau prediksi berbasis AI.
- Reset nomor antrean otomatis setiap hari.

Pembatasan tersebut dibuat agar versi awal tetap sederhana, dapat diselesaikan dalam waktu yang tersedia, dan seluruh fungsi inti dapat diuji.

---

## 5. Kebutuhan Fungsional

### FR-01 --- Mengambil Nomor Antrean

**Aktor:** Mahasiswa.

Sistem harus memungkinkan mahasiswa mengambil nomor antrean dengan memasukkan nama.

**Alur utama:**

1. Mahasiswa membuka Student Dashboard.
2. Mahasiswa memasukkan nama.
3. Mahasiswa memilih tombol **Take Queue**.
4. Client mengirim permintaan kepada server.
5. Server memvalidasi data nama.
6. Server membuat nomor antrean baru.
7. Server menyimpan data antrean ke SQLite.
8. Server mengirim nomor antrean dan status kepada client.
9. Client menampilkan nomor antrean yang berhasil dibuat.

**Kriteria penerimaan:**

- Nama wajib diisi dan tidak boleh hanya berisi spasi.
- Panjang nama maksimum 50 karakter.
- Nomor antrean dibuat oleh server, bukan oleh client.
- Nomor antrean harus unik.
- Nomor antrean baru memiliki status `WAITING`.
- Jika penyimpanan gagal, client menerima pesan kegagalan dan tidak menampilkan tiket seolah-olah berhasil dibuat.

### FR-02 --- Melihat Informasi Antrean

**Aktor:** Mahasiswa dan Petugas.

Sistem harus menampilkan informasi antrean terbaru yang diperoleh dari server.

Informasi untuk mahasiswa:

- Nomor yang sedang dilayani.
- Jumlah antrean yang menunggu.
- Daftar nomor antrean yang menunggu.
- Informasi publik tidak menampilkan nama mahasiswa.

Informasi untuk petugas:

- Nomor dan nama mahasiswa yang sedang dilayani.
- Daftar nomor dan nama mahasiswa yang menunggu.
- Jumlah antrean yang menunggu.

**Kriteria penerimaan:**

- Data berasal dari server.
- Daftar antrean mengikuti urutan FIFO.
- Informasi dapat diperbarui melalui tombol **Refresh**.
- Data lengkap untuk petugas hanya dapat diperoleh setelah PIN divalidasi server.

### FR-03 --- Memeriksa Status dan Posisi Antrean

**Aktor:** Mahasiswa.

Mahasiswa dapat memasukkan nomor antrean untuk mengetahui status dan posisinya.

Sistem menampilkan:

- Nomor antrean.
- Status antrean.
- Posisi antrean jika masih menunggu.
- Perkiraan waktu tunggu.

**Kriteria penerimaan:**

- Nomor antrean harus ditemukan di database.
- Nomor yang tidak ditemukan menghasilkan pesan yang jelas.
- Sistem tidak menampilkan nama mahasiswa pada hasil pemeriksaan publik.
- Posisi antrean dihitung berdasarkan urutan tiket berstatus `WAITING`.

### FR-04 --- Memanggil Antrean Berikutnya

**Aktor:** Petugas.

Petugas dapat memanggil antrean `WAITING` yang paling awal.

**Aturan proses:**

1. Server memvalidasi PIN petugas.
2. Server memeriksa apakah masih ada tiket berstatus `SERVING`.
3. Jika masih ada tiket `SERVING`, pemanggilan ditolak.
4. Jika tidak ada tiket `SERVING`, server memilih tiket `WAITING` paling awal.
5. Status tiket yang dipilih berubah menjadi `SERVING`.
6. Server mencatat waktu pemanggilan dan menyimpan perubahan.
7. Server mengirim hasil kepada client petugas.

**Kriteria penerimaan:**

- Hanya petugas dengan PIN valid yang dapat menjalankan fungsi ini.
- Hanya satu tiket yang boleh berstatus `SERVING` pada satu waktu.
- Jika tidak ada tiket `WAITING`, server mengirim pesan `QUEUE_EMPTY`.
- Pemilihan tiket dan perubahan status harus dilindungi dari konflik permintaan bersamaan.

### FR-05 --- Menyelesaikan Pelayanan

**Aktor:** Petugas.

Petugas dapat menyelesaikan tiket yang sedang dilayani.

**Aturan proses:**

1. Petugas memilih atau mengonfirmasi tiket aktif.
2. Client mengirim nomor tiket dan PIN kepada server.
3. Server memvalidasi PIN.
4. Server memastikan tiket ditemukan dan berstatus `SERVING`.
5. Server mengubah status menjadi `DONE`.
6. Server mencatat waktu selesai.
7. Server mengirim respons berhasil kepada client.

**Kriteria penerimaan:**

- Hanya tiket berstatus `SERVING` yang dapat diselesaikan.
- Tiket yang sudah `DONE` tidak dapat diselesaikan kembali.
- Jika tiket tidak valid, status data tidak berubah.
- Perubahan disimpan ke SQLite.

### FR-06 --- Penyimpanan Data

Sistem harus menyimpan data antrean pada SQLite di sisi server.

**Kriteria penerimaan:**

- Data antrean tetap tersedia setelah server dihentikan dan dijalankan kembali secara normal.
- Nomor antrean tidak dibuat ulang sehingga menyebabkan duplikasi.
- Perubahan status tersimpan secara konsisten.
- Client tidak mengakses database secara langsung.

### FR-07 --- Penanganan Koneksi dan Kesalahan

Sistem harus menangani kondisi berikut:

- Server tidak aktif.
- Koneksi terputus.
- Request JSON tidak valid.
- Command tidak dikenal.
- Data input tidak memenuhi validasi.
- PIN petugas tidak valid.
- Nomor antrean tidak ditemukan.
- Database mengalami kesalahan.

**Kriteria penerimaan:**

- Client menampilkan pesan yang dapat dipahami pengguna.
- Satu client yang terputus tidak menyebabkan server berhenti.
- Kesalahan satu request tidak menghentikan seluruh proses server.
- Socket dan thread client ditutup dengan aman.

---

## 6. Aturan Bisnis

### 6.1 Status Antrean

| Status | Arti |
| --- | --- |
| `WAITING` | Mahasiswa menunggu pelayanan. |
| `SERVING` | Mahasiswa sedang dilayani. |
| `DONE` | Pelayanan mahasiswa telah selesai. |

Transisi status yang diperbolehkan:

```text
WAITING  -->  SERVING  -->  DONE
```

Transisi lain tidak diperbolehkan pada versi pertama.

### 6.2 Aturan Penomoran

1. Nomor antrean dibuat oleh server.
2. Format nomor antrean adalah `Q` diikuti nomor urut minimal empat digit, misalnya `Q0001`.
3. Nomor antrean harus unik.
4. Nomor dibuat berdasarkan data yang berhasil disimpan.
5. Nomor tidak direset otomatis setiap hari pada versi pertama.

### 6.3 Aturan Urutan Antrean

- Sistem menggunakan prinsip **FIFO (First In, First Out)**.
- Tiket yang lebih dahulu terdaftar diproses lebih dahulu.
- Urutan ditentukan berdasarkan waktu pendaftaran dan ID database sebagai pemecah urutan jika waktu sama.
- Server menjadi satu-satunya pihak yang mengatur urutan antrean.

### 6.4 Aturan Loket

- Versi pertama hanya memiliki satu loket pelayanan.
- Maksimal satu tiket berstatus `SERVING`.
- Tiket berikutnya baru dapat dipanggil setelah tiket aktif diselesaikan.

### 6.5 Aturan Akses dan Privasi

- Mahasiswa tidak memerlukan akun untuk mengambil antrean.
- Petugas menggunakan PIN untuk fungsi yang membutuhkan hak akses petugas.
- PIN diverifikasi di server.
- Informasi publik tidak menampilkan nama mahasiswa.
- Nama mahasiswa hanya ditampilkan pada tampilan petugas yang telah terotorisasi.

### 6.6 Perkiraan Waktu Tunggu

Versi pertama menggunakan rata-rata waktu pelayanan awal sebesar **5 menit per tiket**.

Rumus:

$$
\text{Estimasi Waktu Tunggu} = \text{Jumlah Tiket di Depan} \times 5 \text{ menit}
$$

Jumlah tiket di depan memperhitungkan tiket yang sedang dilayani, jika ada, serta tiket `WAITING` yang lebih dahulu terdaftar.

Estimasi ini hanya perkiraan sederhana, bukan jaminan waktu pelayanan.

---

## 7. Kebutuhan Antarmuka Pengguna

### 7.1 Student Dashboard

Halaman mahasiswa setidaknya memiliki:

- Nama aplikasi.
- Input nama mahasiswa.
- Tombol **Take Queue**.
- Tampilan nomor antrean yang diperoleh.
- Input nomor antrean untuk pemeriksaan status.
- Informasi nomor yang sedang dilayani.
- Jumlah dan daftar nomor antrean yang menunggu.
- Informasi posisi dan estimasi waktu tunggu.
- Tombol **Refresh**.
- Indikator atau pesan status koneksi.

### 7.2 Staff Dashboard

Halaman petugas setidaknya memiliki:

- Input PIN petugas.
- Informasi nomor dan nama yang sedang dilayani.
- Tabel antrean yang menunggu.
- Jumlah antrean yang menunggu.
- Tombol **Call Next**.
- Tombol **Complete**.
- Tombol **Refresh**.
- Indikator koneksi server.
- Pesan hasil operasi dan kesalahan.

### 7.3 Pedoman Desain

Antarmuka menggunakan prinsip sederhana, konsisten, dan mudah dipahami.

Palet warna yang disarankan:

| Peran | Warna | Penggunaan |
| --- | --- | --- |
| Primary | `#14213D` | Identitas utama dan navigasi. |
| Secondary | `#3B82F6` | Tombol utama dan elemen interaktif. |
| Background | `#F8FAFC` | Latar halaman. |
| Success | `#16A34A` | Operasi berhasil atau status selesai. |
| Warning | `#F59E0B` | Status menunggu atau perhatian. |
| Text | `#1E293B` | Teks utama. |

Prinsip tampilan:

- Nomor antrean menjadi elemen yang mudah terlihat.
- Status menggunakan label teks dan warna yang konsisten.
- Tombol utama mudah ditemukan.
- Informasi tidak terlalu padat.
- Setiap tindakan pengguna memperoleh umpan balik.

---

## 8. Persyaratan Non-Fungsional

| ID | Aspek | Persyaratan / Target |
| --- | --- | --- |
| NFR-01 | Performance | Target respons normal maksimal 1 detik pada pengujian jaringan lokal. |
| NFR-02 | Concurrent Access | Server ditargetkan mampu menangani minimal 10 client pada skenario pengujian. |
| NFR-03 | Reliability | Terputusnya satu client tidak boleh menghentikan server atau client lain. |
| NFR-04 | Persistence | Data tetap tersedia setelah server dimulai ulang secara normal. |
| NFR-05 | Usability | Navigasi dan fungsi utama dapat dipahami tanpa instruksi yang panjang. |
| NFR-06 | Access Control | PIN petugas diverifikasi di server. |
| NFR-07 | Privacy | Informasi publik tidak menampilkan nama mahasiswa. |
| NFR-08 | Maintainability | GUI, komunikasi jaringan, aturan antrean, dan penyimpanan data dipisahkan ke komponen berbeda. |

> Target di atas merupakan kriteria yang harus diuji. Target tidak boleh ditulis sebagai hasil yang sudah tercapai sebelum pengujian dilakukan.

---

## 9. Gambaran Arsitektur Produk

AntriKampus menggunakan arsitektur client--server yang terdiri dari:

### 9.1 Client

Client bertanggung jawab untuk:

- Menampilkan antarmuka menggunakan Tkinter.
- Mengambil input pengguna.
- Mengirim request JSON ke server melalui TCP Socket.
- Menerima response dari server.
- Menampilkan hasil operasi atau pesan kesalahan.

### 9.2 Server

Server bertanggung jawab untuk:

- Menerima koneksi client.
- Membaca dan memvalidasi request.
- Memeriksa PIN petugas untuk operasi terotorisasi.
- Memanggil fungsi pengelola antrean.
- Mengelola beberapa koneksi menggunakan threading.
- Mengirim response JSON kepada client.

### 9.3 Database

Database SQLite berada di sisi server dan bertanggung jawab untuk:

- Menyimpan tiket antrean.
- Mengambil informasi tiket.
- Memperbarui status tiket.
- Menjaga keunikan nomor antrean.

**Prinsip penting:** client tidak boleh membaca atau mengubah file SQLite secara langsung. Seluruh akses data dilakukan melalui server.

---

## 10. Teknologi yang Digunakan

| Komponen | Teknologi | Kegunaan |
| --- | --- | --- |
| Bahasa pemrograman | Python 3 | Implementasi aplikasi. |
| GUI | Tkinter | Antarmuka desktop. |
| Networking | TCP Socket | Komunikasi client--server. |
| Data exchange | JSON | Format pertukaran pesan. |
| Concurrency | Threading | Menangani beberapa koneksi client. |
| Database | SQLite | Penyimpanan data antrean. |
| Testing | `unittest` | Pengujian otomatis. |
| Version control | Git dan GitHub | Pengelolaan perubahan kode. |

---

## 11. Kriteria Keberhasilan Produk

AntriKampus dinyatakan memenuhi tujuan MVP apabila:

1. Mahasiswa dapat mengambil nomor antrean melalui GUI.
2. Nomor antrean dibuat oleh server dan tidak duplikat.
3. Mahasiswa dapat memeriksa status antreannya.
4. Petugas dapat melihat daftar antrean setelah PIN tervalidasi.
5. Petugas dapat memanggil antrean berikutnya.
6. Petugas dapat menyelesaikan pelayanan.
7. Urutan pelayanan mengikuti FIFO.
8. Informasi dari beberapa client berasal dari server yang sama.
9. Data tetap tersedia setelah server dimulai ulang secara normal.
10. Server dapat menangani beberapa client tanpa menghentikan seluruh aplikasi.
11. Kesalahan koneksi dan request ditangani dengan baik.
12. Fungsi utama memiliki bukti pengujian yang terdokumentasi.

---

## 12. Rencana Pengujian Tingkat Produk

Pengujian rinci akan ditulis pada dokumen `test_plan.md`. Pada tingkat PRD, area pengujian yang wajib dicakup adalah:

| Area | Fokus Pengujian |
| --- | --- |
| Functional Testing | Pengambilan tiket, pemeriksaan status, pemanggilan, dan penyelesaian. |
| Networking Testing | Koneksi client--server, request-response, dan koneksi terputus. |
| Multi-client Testing | Beberapa client mengakses server yang sama. |
| Concurrency Testing | Permintaan antrean terjadi secara bersamaan. |
| Persistence Testing | Data tetap tersedia setelah server restart. |
| Error Handling | Input tidak valid, PIN salah, tiket tidak ditemukan, dan server tidak aktif. |
| Usability Testing | Mahasiswa dan petugas dapat menggunakan fungsi utama. |

Hasil aktual, status pass/fail, dan bukti pengujian harus diisi setelah pengujian dilakukan.

---

## 13. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
| --- | --- | --- |
| Server tidak aktif | Client tidak dapat melakukan operasi. | Tampilkan pesan koneksi gagal dan sediakan opsi mencoba kembali. |
| Koneksi terputus | Request tidak memperoleh respons. | Gunakan timeout dan penanganan exception. |
| Permintaan bersamaan | Nomor atau status antrean dapat tidak konsisten. | Gunakan lock dan transaksi database pada operasi kritis. |
| Format JSON salah | Server gagal memproses request. | Validasi struktur dan tipe data request. |
| PIN petugas tidak valid | Operasi petugas tidak boleh dijalankan. | Verifikasi PIN di server. |
| Waktu pengerjaan terbatas | Fitur inti berisiko tidak selesai. | Prioritaskan MVP dan hindari fitur di luar ruang lingkup. |
| Integrasi antarmodul terlambat | Aplikasi tidak dapat didemonstrasikan secara utuh. | Sepakati kontrak antarmodul dan lakukan integrasi sejak fungsi dasar tersedia. |

---

## 14. Batasan Produk

Versi pertama AntriKampus memiliki batasan berikut:

1. Hanya mendukung satu jenis layanan dan satu loket.
2. Pembaruan informasi antrean dilakukan melalui tombol Refresh.
3. Perkiraan waktu tunggu menggunakan nilai rata-rata tetap.
4. Mahasiswa tidak menggunakan akun.
5. Belum tersedia notifikasi otomatis.
6. Prototipe menggunakan TCP tanpa TLS sehingga tidak boleh dianggap aman untuk penggunaan produksi pada jaringan publik.
7. Sistem dirancang untuk demonstrasi akademik dan belum ditujukan sebagai sistem operasional kampus.

---

## 15. Keterkaitan dengan Komponen Penilaian

| Komponen Penilaian | Bobot | Kontribusi PRD |
| --- | --- | --- |
| Design | 20 poin | Menjelaskan masalah, pengguna, kebutuhan, ruang lingkup, dan kriteria keberhasilan. |
| Implementation | 50 poin | Menjadi acuan fitur, teknologi, dan perilaku sistem yang harus diwujudkan. |
| Analysis / Evaluation | 25 poin | Menentukan area pengujian dan target yang perlu dievaluasi. |
| Conclusion | 5 poin | Menjadi dasar untuk membandingkan tujuan awal dengan hasil akhir. |
| **Total** | **100 poin** |  |

PRD tidak menggantikan bukti implementasi dan pengujian. Setiap klaim bahwa suatu fitur berhasil harus didukung oleh aplikasi yang berjalan dan hasil pengujian.

---

## 16. Asumsi dan Keputusan yang Perlu Dijaga

Keputusan berikut menjadi acuan awal selama implementasi:

- Satu server menjadi pusat pengelolaan antrean.
- Database hanya diakses oleh server.
- Satu loket hanya dapat memiliki satu tiket `SERVING`.
- Nomor antrean dibuat oleh server dan disimpan secara persisten.
- Urutan antrean menggunakan FIFO.
- Mahasiswa dapat mengambil tiket dan memeriksa status tanpa login.
- Fungsi petugas dilindungi PIN yang diverifikasi di server.
- Informasi publik tidak menampilkan nama mahasiswa.
- Client dan server menggunakan format pesan JSON yang ditentukan dalam `protocol.md`.

Jika salah satu keputusan perlu diubah, perubahan harus dibahas terlebih dahulu dan diterapkan secara konsisten pada PRD, `protocol.md`, `design.md`, source code, serta test plan.

---

## 17. Dokumen Terkait

Dokumen proyek yang melengkapi PRD ini:

| Dokumen | Tujuan |
| --- | --- |
| `protocol.md` | Menetapkan format request-response JSON dan aturan komunikasi client--server. |
| `design.md` | Menjelaskan struktur folder, arsitektur, Use Case Diagram, Class Diagram, dan Activity Diagram. |
| `test_plan.md` | Menjelaskan skenario, langkah, expected result, dan pencatatan hasil pengujian. |
| `user_guide.md` | Menjelaskan cara menggunakan aplikasi untuk mahasiswa dan petugas. |
| `troubleshooting.md` | Menjelaskan masalah umum dan langkah penanganannya. |

---

**Akhir Dokumen --- AntriKampus PRD v1.0**
