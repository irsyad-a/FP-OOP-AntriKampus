# AntriKampus — Test Plan

| Informasi | Keterangan |
|---|---|
| Produk | AntriKampus |
| Dokumen | Test Plan |
| Versi | 1.0 |
| Status | Draft — untuk ditinjau dan dilaksanakan tim |
| Tanggal | 16 Desember 2026 |
| Acuan | [PRD.md](PRD.md), [protocol.md](protocol.md), [design.md](design.md) v1.0 |
| Teknologi pengujian | Python `unittest`, socket TCP, SQLite, threading, pengujian GUI manual |

> Dokumen ini adalah rancangan pengujian, bukan laporan hasil. Tim harus meninjau skenario, menentukan data pengujian, menjalankan pengujian pada implementasinya sendiri, dan mencatat bukti aktual. Tidak ada hasil PASS yang diklaim sebelum pengujian dilakukan.

## 1. Tujuan pengujian

Pengujian dilakukan untuk membuktikan bahwa AntriKampus:

1. Memungkinkan mahasiswa mengambil dan memantau antrean melalui GUI.
2. Memungkinkan petugas mengelola satu loket menggunakan PIN yang diperiksa server.
3. Menjaga antrean FIFO dan mencegah nomor tiket duplikat atau lebih dari satu tiket aktif (`SERVING`).
4. Mengirim request dan response JSON melalui TCP sesuai kontrak protokol.
5. Menangani beberapa client, kegagalan koneksi, input tidak valid, dan kegagalan penyimpanan.
6. Mempertahankan data setelah restart server secara normal.
7. Menyediakan dasar evaluasi terukur bagi komponen Analysis/Evaluation (25 poin), serta bukti bahwa implementasi berfungsi (50 poin).

### 1.1 Pertanyaan evaluasi

- Apakah mahasiswa dan petugas mendapatkan informasi yang konsisten dari server bersama?
- Apakah urutan pelayanan benar ketika permintaan datang dari beberapa client?
- Apakah server tetap dapat melayani client lain ketika satu client gagal?
- Apakah waktu respons memenuhi target PRD dalam jaringan lokal?
- Apakah fungsi utama cukup mudah digunakan tanpa instruksi panjang?

## 2. Ruang lingkup dan prioritas

| Jenis pengujian | Objek | Metode |
|---|---|---|
| Unit | Ticket, QueueManager, repository | `unittest`; repository sementara atau stub |
| Integration | QueueManager–repository; QueueClient–QueueServer | Uji otomatis dengan SQLite dan socket nyata |
| Protocol | Keenam command, framing, validasi, kode error | Request JSON melalui socket nyata |
| Stub / contract | GUI–QueueClient; QueueClient–server; server–repository | Komponen tiruan untuk skenario terkontrol |
| System / GUI | Dashboard mahasiswa dan petugas | Manual end-to-end |
| Concurrency | Pembuatan, pemanggilan, penyelesaian tiket | Minimal 10 client, permintaan serentak |
| Network failure | Server mati, timeout, client terputus | Simulasi kegagalan secara terkontrol |
| Persistence | Database sebelum dan sesudah restart | Uji integrasi |
| Distributed | Server dan client pada perangkat berbeda | Pengujian nyata melalui LAN |
| Performance & usability | Waktu respons dan keberhasilan tugas | Pengukuran dan observasi |

Di luar ruang lingkup: layanan cloud, multi-loket, reset harian, akun mahasiswa, notifikasi, pembayaran, TLS, dan aplikasi mobile. Tidak perlu menambahkan fitur hanya untuk memenuhi kasus uji di luar MVP.

**Prioritas:**

- **P0:** fungsi inti, integritas data, keamanan akses dasar, kontrak protokol, dan penanganan kegagalan wajib. Dikerjakan terlebih dahulu.
- **P1:** cakupan batas input, pengujian silang, pengukuran, kemudahan penggunaan, dan pemeriksaan lanjutan. Tetap diupayakan sebelum pengumpulan.

Prioritas ini adalah usulan urutan pengerjaan, bukan pembagian nilai resmi dosen.

## 3. Lingkungan dan persiapan

### 3.1 Lingkungan uji

| Parameter | Rencana | Aktual |
|---|---|---|
| Versi aplikasi / commit Git | Commit yang akan didemonstrasikan | |
| Sistem operasi | Windows / OS yang digunakan tim | |
| Versi Python | Python 3.x | |
| Host lokal | `127.0.0.1` | |
| Port default | `5050` (port berbeda per uji jika perlu) | |
| Bind server LAN | `0.0.0.0` sesuai protokol | |
| Database | SQLite sementara, tabel `tickets` | |
| Timeout client | Awal 5 detik, sesuai konfigurasi | |
| Jumlah client | 1, 2, dan minimal 10 | |
| Jaringan | Loopback dan LAN tepercaya | |
| Waktu pelayanan estimasi | 5 menit/tiket | |
| PIN | PIN khusus pengujian melalui `ANTRIKAMPUS_STAFF_PIN` | Tidak perlu mencatat nilai rahasia |

### 3.2 Persiapan setiap kasus

1. Gunakan database khusus uji, bukan data layanan nyata. Identitas mahasiswa menggunakan nama fiktif.
2. Buat fixture sesuai kasus dengan mengambil tiket dan mengubah status melalui server/manager. Untuk uji unit yang memerlukan keadaan khusus, fixture dapat disiapkan melalui repository uji.
3. Catat nomor tiket yang benar-benar dikembalikan server; jangan mengasumsikan nomor kembali ke Q0001 ketika database lama digunakan.
4. Jalankan server pada port yang tersedia. Untuk pengujian otomatis, port efemeral dapat digunakan agar uji independen.
5. Jalankan client yang diperlukan. Gunakan satu koneksi TCP untuk satu request dan satu response.
6. Rekam response, kondisi database atau tampilan terkait, dan durasi bila diperlukan.
7. Tutup koneksi, hentikan server secara normal, dan bersihkan database uji setelah kasus selesai. Kasus restart sengaja menggunakan database yang sama hingga selesai.
8. Jalankan ulang kasus yang gagal setelah perbaikan dan simpan hasil sebelumnya sebagai riwayat.

### 3.3 Fixture standar

| Fixture | Keadaan awal |
|---|---|
| A — Kosong | Tidak ada tiket. |
| B — Menunggu | T1, T2, T3 berstatus WAITING dan dibuat berurutan (Andi, Budi, Citra). |
| C — Aktif | T1 SERVING, T2 dan T3 WAITING, dengan urutan awal T1 → T2 → T3. |
| D — Selesai | T1 DONE, T2 SERVING, T3 WAITING. |
| E — Tanpa aktif | T1 DONE, T2 WAITING; tidak ada SERVING. |

T1, T2, T3 adalah alias nomor tiket aktual, bukan teks literal yang dikirim ke server. Setiap kasus dimulai dengan fixture yang disebutkan, kecuali dinyatakan sebagai kelanjutan kasus lain.

## 4. Kriteria penerimaan dan pencatatan

- **PASS:** seluruh keluaran yang diharapkan terpenuhi, termasuk pemeriksaan keadaan database bila relevan.
- **FAIL:** sekurang-kurangnya satu keluaran tidak sesuai.
- **BLOCKED:** pengujian tidak dapat dilakukan, misalnya komponen belum tersedia atau LAN mengisolasi perangkat.
- **NOT RUN:** belum dijalankan.

Untuk setiap kasus, isi hasil aktual, status, waktu pengujian, commit, dan referensi bukti. Seluruh kolom aktual/status di bawah sengaja kosong. Jika satu baris berisi beberapa input, catat hasil setiap variasi pada log bukti; status PASS hanya jika semua variasi lulus.

### 4.1 Target utama

| Indikator | Target / kriteria |
|---|---|
| Keberhasilan fungsi inti | Seluruh kasus fungsi inti P0 PASS |
| Nomor tiket duplikat | 0 |
| Tiket hilang pada pengujian konkurensi normal | 0 |
| Jumlah tiket SERVING | Maksimal 1 pada satu waktu |
| Akurasi pemanggilan FIFO | 100% pada skenario yang diuji |
| Persistensi data restart normal | 100% tiket dan status yang diuji tetap tersedia |
| Client bersamaan | Minimal 10 |
| Waktu respons normal LAN | Maksimal 1.000 ms per request dalam skenario uji normal |
| Privasi | Tidak ada nama mahasiswa dalam response publik |
| Kegagalan koneksi | GUI tidak crash; server tetap melayani client lain bila hanya satu client gagal |

Target performa tersebut berasal dari PRD, bukan hasil pengukuran. Batas timeout 5 detik berbeda dari target respons normal 1 detik.

## 5. Functional dan unit testing

Uji metode sesuai desain (misalnya `create_ticket`, `get_position`, `call_next`, `complete_ticket`). Nama implementasi akhir dapat berbeda hanya jika perubahan desain disepakati tim.

| ID | Prioritas | Fixture / langkah dan input | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| F-01 | P0 | A; buat tiket dengan nama Andi. | Tiket baru WAITING, nomor unik berformat Q + minimal empat digit, tersimpan; `created_at` terisi. | | |
| F-02 | P0 | A; coba nama kosong dan hanya spasi. | Ditolak; jumlah tiket tetap 0. | | |
| F-03 | P1 | A; nama memiliki spasi tepi, panjang 50 dan 51 karakter setelah trim. | Nama di-trim; 50 diterima, 51 ditolak; tidak ada tiket dari input tidak valid. | | |
| F-04 | P0 | A; buat tiga tiket secara berurutan. | Tiga nomor unik; daftar WAITING sesuai urutan pendaftaran/ID. | | |
| F-05 | P0 | A; minta GET_QUEUE sebagai mahasiswa. | `current_ticket=null`, `waiting_count=0`, `waiting_tickets=[]`. | | |
| F-06 | P0 | C; minta GET_QUEUE sebagai mahasiswa. | T1 SERVING, waiting_count=2, T2 lalu T3 WAITING; tanpa nama. | | |
| F-07 | P0 | C; minta GET_QUEUE sebagai petugas dengan PIN valid. | T1, T2, T3 dan nama sesuai fixture; jumlah menunggu 2. | | |
| F-08 | P0 | B; GET_TICKET untuk T1 dan T3. | Posisi T1=1, estimasi 0; T3=3, estimasi 10 menit. | | |
| F-09 | P0 | C; GET_TICKET untuk T2 dan T3. | T2 posisi 1, estimasi 5 menit; T3 posisi 2, estimasi 10 menit. | | |
| F-10 | P0 | C; GET_TICKET T1. | SERVING, position=0, estimated_wait_minutes=0. | | |
| F-11 | P0 | D; GET_TICKET T1. | DONE, position=null, estimated_wait_minutes=null. | | |
| F-12 | P0 | A; GET_TICKET Q9999 (pastikan tidak ada). | `NOT_FOUND`; data tidak berubah. | | |
| F-13 | P0 | B; CALL_NEXT dengan PIN valid. | T1 SERVING; T2 dan T3 tetap WAITING; called_at terisi. | | |
| F-14 | P0 | C; CALL_NEXT dengan PIN valid. | `ALREADY_SERVING`; T1 tetap satu-satunya SERVING. | | |
| F-15 | P0 | A; CALL_NEXT dengan PIN valid. | `QUEUE_EMPTY`; tidak ada perubahan. | | |
| F-16 | P0 | C; COMPLETE_TICKET T1 dengan PIN valid. | T1 DONE, completed_at terisi; tidak ada SERVING sampai panggilan berikutnya. | | |
| F-17 | P0 | D; COMPLETE_TICKET T3 (WAITING) dan T1 (DONE) saat T2 aktif. | `INVALID_STATUS` untuk keduanya; semua status tetap. | | |
| F-18 | P0 | E; COMPLETE_TICKET T2 saat tidak ada SERVING. | Ditolak, data tetap; `NO_ACTIVE_TICKET` atau `INVALID_STATUS` sesuai urutan validasi yang disepakati (lihat §15). | | |
| F-19 | P0 | C; COMPLETE_TICKET nomor valid secara format tetapi tidak ditemukan. | `NOT_FOUND`; tiket aktif tidak berubah. | | |
| F-20 | P0 | B; CALL_NEXT → COMPLETE_TICKET tiap tiket sampai semua DONE. | Urutan panggil T1,T2,T3; tidak ada tiket terlewat atau dilayani dua kali. | | |

### 5.1 Pemeriksaan khusus repository

| ID | Prioritas | Langkah | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| DB-01 | P0 | Inisialisasi SQLite uji; simpan dan baca kembali tiket. | Tabel tickets tersedia dan seluruh atribut tiket terbaca sesuai model. | | |
| DB-02 | P0 | Pada database uji, coba memasukkan nomor tiket yang sudah ada dan status di luar tiga nilai sah. | Constraint UNIQUE dan CHECK menolak data; data asli tetap konsisten. | | |
| DB-03 | P0 | Paksa repository uji gagal sebelum commit pembuatan tiket (stub yang melempar exception atau kegagalan transaksi terkontrol). | Server mengirim SERVER_ERROR jika masih terhubung; tidak mengklaim sukses; tidak ada perubahan sebagian. | | |
| DB-04 | P0 | Buat A/B/C lalu panggil dan selesaikan tiket hingga fixture D; hentikan server normal, jalankan kembali dengan database yang sama, lalu GET_QUEUE dan GET_TICKET untuk tiap nomor. | Semua nomor, status, dan timestamp tetap sama; tiket aktif tetap T2; nomor baru tidak menduplikasi tiket lama. | | |
| DB-05 | P1 | Paksa operasi pembaruan gagal sebelum commit menggunakan stub/fixture database uji. | SERVER_ERROR, perubahan status dan timestamp dibatalkan; server tetap berjalan. | | |

DB-03 dan DB-05: jika hanya memakai stub, hasilnya membuktikan penanganan error pada pemanggil, bukan transaksi SQLite sesungguhnya. Lakukan uji rollback nyata pada database uji jika memungkinkan dan catat jenis simulasi yang digunakan.

## 6. Protocol dan authorization testing

Semua contoh JSON di bawah harus di-encode UTF-8 dan diakhiri newline, kecuali kasus yang memang menguji pesan tidak lengkap. Untuk operasi petugas gunakan PIN valid konfigurasi uji, bukan PIN yang ditanam dalam source code. Uji langsung melalui socket agar validasi server tidak tertutupi validasi GUI.

Untuk semua response berhasil, verifikasi `ok` benar-benar boolean true dan field hasil sesuai protocol.md. Untuk response gagal, verifikasi `ok=false`, `error` berupa kode yang sesuai, dan `message` aman ditampilkan. Pesan error tidak mengandung traceback, PIN, atau query SQL.

| ID | Prioritas | Fixture / request atau langkah | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| P-01 | P0 | A; `{"cmd":"PING"}`. | `{"ok":true,"reply":"PONG"}`. | | |
| P-02 | P0 | A; kirim `{not json` + newline. | INVALID_JSON; koneksi ditutup; PING dari koneksi baru tetap berhasil. | | |
| P-03 | P0 | A; kirim `[]`, `{}`, dan `{"cmd":123}` pada koneksi terpisah. | INVALID_REQUEST untuk tiap input. | | |
| P-04 | P0 | A; kirim `{"cmd":"UNKNOWN"}`. | UNKNOWN_COMMAND, server tetap aktif. | | |
| P-05 | P0 | A; TAKE_TICKET tanpa field name dan dengan name bertipe integer; GET_TICKET tanpa ticket_number atau dengan integer. | INVALID_REQUEST, tidak ada perubahan data. | | |
| P-06 | P0 | A; TAKE_TICKET dengan name hanya spasi atau 51 karakter. | VALIDATION_ERROR. | | |
| P-07 | P1 | A; GET_QUEUE dengan role tidak tersedia, bukan string, atau tidak dikenal. | Ditolak; untuk tipe/field salah INVALID_REQUEST; role tidak dikenal memakai kode validasi yang disepakati. | | |
| P-08 | P0 | B; GET_QUEUE role STAFF dengan PIN salah dan tanpa PIN. | NOT_AUTHORIZED; tidak ada nama atau data petugas. | | |
| P-09 | P0 | B; CALL_NEXT dengan PIN salah dan tanpa PIN. | NOT_AUTHORIZED; tidak ada tiket SERVING. | | |
| P-10 | P0 | C; COMPLETE_TICKET T1 dengan PIN salah dan tanpa PIN. | NOT_AUTHORIZED; T1 tetap SERVING. | | |
| P-11 | P0 | C; GET_QUEUE role STUDENT dan GET_TICKET untuk semua tiket. | Response publik tidak memuat customer_name atau nilai nama mahasiswa. | | |
| P-12 | P0 | A; pecah request PING menjadi beberapa kiriman byte dengan newline terakhir. | Server menggabungkan hingga newline dan mengirim PONG tepat satu kali. | | |
| P-13 | P1 | A; kirim JSON PING valid yang dipanjangkan dengan whitespace menjadi tepat 4096 byte sebelum newline; ulangi dengan 4097 byte. | 4096 diterima; 4097 ditolak dengan REQUEST_TOO_LARGE bila response dapat dikirim; server tetap hidup. | | |
| P-14 | P1 | A; TAKE_TICKET dengan nama fiktif Unicode, misalnya "José". | Nama ter-encode/decode UTF-8 dengan benar; tersimpan dan terlihat sesuai pada response petugas. | | |
| P-15 | P0 | A; gunakan satu socket untuk PING; baca response hingga newline, lalu amati penutupan koneksi. | Satu objek JSON per respons, newline di akhir, koneksi ditutup; request berikutnya memakai koneksi baru. | | |
| P-16 | P1 | A; GET_TICKET dengan nomor salah format (mis. ABC). | Ditolak; tim memastikan kode error validasi konsisten (lihat §15); server tetap aktif. | | |

## 7. Stub testing dan pengujian silang antarmuka

Stub adalah komponen tiruan sederhana dengan keluaran yang sudah ditentukan. Stub bukan bukti bahwa jaringan atau database nyata sudah bekerja.

| ID | Prioritas | Antarmuka dan metode uji | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| S-01 | P1 | QueueGUI → QueueClient: gunakan client tiruan yang mengembalikan tiket Q0007 WAITING. | GUI menampilkan nomor dan status dari response, bukan membuat nomor sendiri. | | |
| S-02 | P0 | QueueGUI → QueueClient: client tiruan mengembalikan NOT_AUTHORIZED dan exception koneksi. | GUI menampilkan pesan tepat, tidak crash atau mengklaim berhasil. | | |
| S-03 | P1 | QueueClient → server: stub TCP mengembalikan response PONG dalam beberapa segmen byte. | QueueClient membaca sampai newline dan mendapatkan satu response utuh. | | |
| S-04 | P0 | QueueClient → server: stub TCP menerima request tetapi tidak membalas dalam timeout. | Client menangani timeout, menutup socket dan tidak menganggap operasi berhasil. | | |
| S-05 | P1 | QueueManager → QueueRepository: repository tiruan menyediakan WAITING T2 dan T1 menurut urutan yang dikontrol; uji skenario tidak ada SERVING lalu ada SERVING. | Manager memilih tiket paling awal (berdasarkan created_at dan ID), menolak jika loket sibuk. | | |
| S-06 | P1 | QueueServer → QueueManager: manager tiruan menerima TAKE_TICKET valid dan mengembalikan tiket fixture. | Server meneruskan nama yang valid dan memformat hasil sesuai kontrak. | | |

**Pengujian silang sesuai panduan proyek Bab 15.11.4:**

| Batas antarmuka | Pengujian dari pemakai komponen | Pengujian dari penyedia komponen |
|---|---|---|
| Client ↔ Server | Pengembang client menguji command dan response server. | Pengembang server menguji format kiriman, framing, timeout client. |
| Manager ↔ Repository | Pemakai repository menguji operasi CRUD, urutan dan persistensi. | Penyedia repository menguji penggunaan kontrak, transaksi dan penanganan kegagalan oleh manager. |
| GUI ↔ Client | Pemakai QueueClient menguji response sukses/gagal dengan stub. | Penyedia QueueClient menguji cara GUI mengirim input dan menampilkan hasil. |

Nama penguji dan peninjau diisi berdasarkan pembagian tugas yang ditetapkan sendiri oleh tim. Setelah pengujian stub selesai, jalankan kembali alur dengan komponen nyata.

## 8. Multi-client dan concurrency testing

Bedakan antara **multi-client** (beberapa client menggunakan server yang sama) dan **concurrency** (permintaan benar-benar bertumpang tindih). Untuk uji serentak, gunakan `threading.Barrier` dan/atau `ThreadPoolExecutor(max_workers=10)` dengan satu socket per worker. Tunggu semua worker mencapai titik mulai sebelum melepasnya bersamaan.

| ID | Prioritas | Fixture / langkah | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| C-01 | P0 | A; Student A dan Student B mengambil tiket; staff melihat antrean dari client lain. | Nomor berbeda; kedua tiket muncul pada server yang sama dan berurutan sesuai penyimpanan. | | |
| C-02 | P0 | A; 10 client mengirim TAKE_TICKET bersamaan dengan 10 nama fiktif berbeda. | 10 response sukses, 10 nomor unik, 10 baris baru tersimpan; tidak ada tiket hilang. | | |
| C-03 | P0 | B; dua atau lebih client petugas mengirim CALL_NEXT secara bersamaan dengan PIN valid. | Tepat satu sukses untuk T1, sisanya ALREADY_SERVING; hanya satu SERVING dalam database. | | |
| C-04 | P0 | C; dua client petugas mengirim COMPLETE_TICKET T1 bersamaan. | Tepat satu sukses; request berikutnya ditolak sesuai aturan status/no active; T1 DONE sekali dan timestamp tidak ditimpa. | | |
| C-05 | P1 | C; secara serentak kirim GET_QUEUE sebagai mahasiswa dan petugas, tanpa mengubah antrean. | Keduanya memperoleh status, nomor, urutan dan jumlah menunggu yang sama; nama hanya untuk petugas valid. | | |
| C-06 | P1 | Setelah C-02, layani semua tiket berdasarkan urutan created_at dan ID database. | FIFO 100% berdasarkan urutan pendaftaran server, bukan urutan thread dimulai; seluruh tiket selesai. | | |

### 8.1 Prosedur C-02 yang dapat direplikasi

1. Catat jumlah data awal (fixture A = 0) dan konfigurasi server.
2. Siapkan 10 worker dengan nama Uji01–Uji10 dan satu koneksi per worker.
3. Mulai seluruh worker melalui penghalang sinkronisasi (barrier).
4. Simpan seluruh response dan durasi request masing-masing.
5. Hitung response sukses, himpunan ticket_number unik, dan jumlah baris database setelah selesai.
6. Bandingkan tiga jumlah tersebut; catat apabila terdapat exception, timeout atau nomor duplikat.
7. Ulangi pengujian 3 kali dengan database uji baru apabila waktu memungkinkan. Catat jumlah putaran aktual.

Jangan menilai FIFO dari urutan nama Uji01–Uji10, karena jaringan dan penjadwalan thread dapat menyebabkan urutan penerimaan berbeda. Gunakan urutan pendaftaran yang tersimpan pada server.

## 9. Failure handling dan distributed testing

Uji kegagalan dilakukan pada aplikasi dan perangkat sendiri. Gunakan jaringan lokal tepercaya, data fiktif, dan database pengujian.

| ID | Prioritas | Fixture / langkah | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| N-01 | P0 | Server belum berjalan; buka client dan tekan Refresh / Take Queue. | GUI memberi pesan server tidak tersedia; tidak crash dan tidak menampilkan tiket palsu. | | |
| N-02 | P0 | C; dua GUI terhubung; hentikan server saat GUI terbuka, lalu Refresh. | Kedua GUI mengenali kegagalan pada permintaan berikutnya; data lama tidak dianggap terbaru; tidak ada klaim sukses baru. | | |
| N-03 | P0 | Setelah N-02, jalankan server kembali dengan database yang sama dan coba Refresh manual. | Client kembali memperoleh data server; status tiket sama seperti sebelum restart. | | |
| N-04 | P0 | A; client A membuka koneksi dan mengirim sebagian TAKE_TICKET tanpa newline, lalu tutup paksa koneksi. Client B melakukan PING dan mengambil tiket. | Request tidak lengkap dari A tidak dieksekusi; server membersihkan koneksi A dan B tetap dilayani. | | |
| N-05 | P0 | Gunakan stub server lambat/tidak memberi respons; lakukan request GUI. | Timeout sesuai konfigurasi, pesan kegagalan tampil; GUI kembali dapat digunakan dan tidak menunggu tanpa batas. | | |
| N-06 | P0 | Simulasikan request mutasi terkirim tetapi response terputus (stub atau uji integrasi terkontrol). | GUI menyatakan hasil belum dapat dipastikan; tidak mengirim ulang mutasi otomatis. Cek Refresh/dashboard petugas sebelum mencoba lagi. | | |
| N-07 | P1 | Jalankan beberapa siklus client membuka koneksi dan terputus; amati log/thread server; lakukan PING setelahnya. | Handler client selesai dan resource dibersihkan setelah disconnect/timeout; server masih melayani. | | |
| N-08 | P0 | Laptop A server; laptop B menjalankan Student GUI; Staff GUI di laptop A atau perangkat C. Jalankan pengambilan, pemanggilan, refresh, dan penyelesaian tiket. | Semua operasi menggunakan IP server via LAN, perubahan terlihat pada client lain setelah Refresh, bukan melalui akses langsung SQLite. | | |
| N-09 | P1 | Saat server berjalan, ubah konfigurasi host/port client ke alamat yang salah lalu kembalikan ke alamat benar. | Pesan koneksi gagal saat konfigurasi salah; client berfungsi kembali saat konfigurasi benar dan dicoba ulang. | | |

Catatan: karena protokol MVP memakai koneksi per request, label koneksi menunjukkan status pemeriksaan terakhir, bukan sesi TCP yang terhubung permanen. Client mengetahui server down saat melakukan request atau pengecekan berikutnya. Tidak ada kewajiban push notification atau heartbeat periodik pada versi ini.

Pada N-06, putusnya koneksi setelah request terkirim tidak selalu berarti transaksi gagal. Jika commit sudah terjadi, tiket dapat tetap tersimpan walaupun client tidak menerima respons. Jangan menyimpulkan rollback atau mengulang TAKE_TICKET/CALL_NEXT secara otomatis tanpa verifikasi.

### 9.1 Prosedur pengujian LAN

1. Hubungkan minimal dua laptop pada jaringan lokal yang sama dan diizinkan.
2. Jalankan server pada laptop A dengan bind address untuk LAN dan port konfigurasi.
3. Catat alamat IP lokal server tanpa membagikannya di luar tim. Client pada laptop B memakai IP server, bukan localhost.
4. Pastikan firewall/jaringan mengizinkan akses TCP ke port uji; jangan membuka port ke internet atau menonaktifkan proteksi keamanan secara menyeluruh.
5. Lakukan PING, buat tiket dari client B, panggil dari Staff GUI, lalu Refresh dan periksa status pada client B.
6. Selesaikan tiket. Ulangi pengecekan dari kedua client.
7. Simpan screenshot dari kedua perangkat, response/log yang telah disamarkan, dan waktu pengujian.

Jika hanya loopback yang berhasil, jangan mengklaim distributed testing PASS. Catat LAN sebagai BLOCKED atau FAIL, penyebabnya, dan upaya perbaikan.

## 10. System dan GUI testing

| ID | Prioritas | Langkah | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| G-01 | P0 | A; Student Dashboard, isi nama, tekan Take Queue. | Nomor dan status WAITING tampil dari response server. | | |
| G-02 | P0 | A; Student Dashboard, masukkan nama kosong. | Pesan validasi jelas; tidak muncul tiket berhasil. | | |
| G-03 | P0 | C; Student Dashboard, cek nomor T3. | Status WAITING, posisi 2, estimasi 10 menit ditampilkan. | | |
| G-04 | P0 | B; Staff Dashboard, isi PIN valid, tekan Refresh. | Daftar antrean beserta nama dan jumlah tiket sesuai server. | | |
| G-05 | P0 | B; Staff Dashboard, PIN salah, tekan Refresh atau Call Next. | Pesan penolakan; data pribadi tidak ditampilkan dari request gagal; antrean tidak berubah. | | |
| G-06 | P0 | B; Staff Call Next, Student Refresh dan cek T1; Staff Complete T1; Student cek lagi. | Status berubah WAITING → SERVING → DONE sesuai server; kedua GUI tidak menampilkan informasi bertentangan setelah refresh. | | |
| G-07 | P1 | C; coba Call Next saat sibuk lalu Complete tiket yang aktif. | GUI menjelaskan penolakan; setelah selesai, loket dapat memanggil tiket berikutnya. | | |
| G-08 | P1 | B/C/D; inspeksi tampilan nomor, label status, tombol, input, pesan error. | Informasi terbaca; status tidak ditandai oleh warna saja; langkah penggunaan jelas. | | |

Alur G-06 adalah **smoke test end-to-end utama**. Ulangi setelah integrasi atau perubahan pada server/client/GUI.

## 11. Performance dan usability testing

### 11.1 Pengukuran waktu respons

Gunakan jam monotonik, misalnya `time.perf_counter()`, untuk mengukur waktu dari sebelum client membuka koneksi sampai response JSON lengkap diterima dan diparse. Catat durasi dalam milidetik. Jangan memasukkan waktu pengguna mengetik atau merender GUI ke dalam metrik ini.

Skenario pengukuran yang diusulkan (dapat ditinjau tim):

| ID | Prioritas | Skenario | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| E-01 | P1 | 1 client, lakukan 20 request GET_QUEUE berurutan pada fixture C melalui LAN. | Semua sukses; tiap respons normal ≤ 1.000 ms. | | |
| E-02 | P1 | 10 client, masing-masing mengirim 1 GET_QUEUE serentak; lakukan 3 putaran jika waktu tersedia. | Server melayani semua request; laporkan latency maksimum dan rata-rata, bandingkan dengan target 1.000 ms. | | |
| E-03 | P1 | 10 client TAKE_TICKET bersamaan (gunakan C-02). | Semua data konsisten; laporkan latency dan throughput aktual; tidak ada request hilang. | | |
| E-04 | P1 | Uji 3–5 pengguna sukarela bila tersedia: mahasiswa mengambil tiket, mengecek status dan Refresh; petugas melihat antrean, memanggil, menyelesaikan. | Pengguna mampu menyelesaikan tugas utama; catat waktu, kesalahan, bantuan, dan masukan aktual. | | |

E-01 adalah penilaian terhadap target waktu respons PRD. E-02 dan E-03 mengeksplorasi dampak beban; target 1 detik juga dilaporkan sebagai pembanding, bukan jaminan. Jumlah ulangan dan peserta adalah target praktis usulan, bukan jumlah yang sudah tercapai atau ketentuan resmi dosen.

### 11.2 Tabel hasil performa

| Skenario | N request dikirim | N sukses | Rata-rata (ms) | Minimum (ms) | Maksimum (ms) | P95 (ms, opsional) | Jumlah >1.000 ms | Timeout/gagal | Lingkungan |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| E-01 — 1 client | | | | | | | | | |
| E-02 — 10 client read | | | | | | | | | |
| E-03 — 10 client write | | | | | | | | | |

Hitung latency atas response yang lengkap dan valid; laporkan kegagalan/timeout secara terpisah agar tidak tampak seolah-olah seluruh request sukses. Untuk P95 opsional, urutkan durasi dan gunakan nilai pada peringkat ceil(0,95 × N), dimulai dari peringkat 1; sampel kecil harus diinterpretasikan hati-hati.

Throughput putaran = jumlah request yang selesai dengan sukses / durasi putaran (detik). Durasi putaran diukur dari mulai serentak hingga semua worker selesai. Jangan menjumlahkan durasi masing-masing worker untuk memperoleh durasi putaran.

### 11.3 Form observasi usability

Gunakan peserta yang bersedia dan nama/kode anonim. Jangan menyimpulkan kepuasan seluruh populasi kampus dari sampel kecil.

| Kode peserta | Peran | Tugas | Selesai tanpa bantuan? | Durasi (detik) | Kesalahan/kendala | Masukan peserta |
|---|---|---|---|---:|---|---|
| | | Mengambil tiket / melihat status | | | | |
| | | Memanggil dan menyelesaikan tiket | | | | |

Pertanyaan kualitatif setelah tugas:

1. Apakah informasi nomor, posisi, dan status mudah ditemukan?
2. Apakah pengguna memahami fungsi tombol utama?
3. Apa bagian yang membingungkan atau membutuhkan perbaikan?

## 12. Requirement Traceability Matrix

Setiap kebutuhan utama ditautkan ke satu atau beberapa kasus. F08 adalah ID fitur Refresh, bukan FR-08; PRD mendefinisikan FR-01 hingga FR-07.

| PRD | Kebutuhan | Kasus uji utama |
|---|---|---|
| FR-01 / F01 | Mengambil tiket | F-01–F-04, P-05–P-06, C-02, G-01–G-02 |
| FR-02 / F02, F08 | Dashboard dan refresh | F-05–F-07, P-08, P-11, C-01/C-05, G-04–G-06, N-08 |
| FR-03 / F03–F05 | Status, posisi, estimasi | F-08–F-12, P-16, G-03 |
| FR-04 / F06 | Call Next | F-13–F-15/F-20, P-09, C-03, G-06–G-07 |
| FR-05 / F07 | Complete Ticket | F-16–F-20, P-10, C-04, G-06–G-07 |
| FR-06 / F09 | Persistensi | DB-01–DB-05, N-03 |
| FR-07 / F10 | Koneksi dan kesalahan | P-01–P-10, S-02/S-04, N-01–N-07/N-09 |
| F11 / NFR-02 | Multi-client | C-01–C-06, N-08, E-02/E-03 |
| NFR-01 | Waktu respons | E-01–E-03 |
| NFR-03 | Reliability | N-02–N-07 |
| NFR-04 | Persistence | DB-04, N-03 |
| NFR-05 | Usability | G-08, E-04 |
| NFR-06 | Access control | P-08–P-10, G-05 |
| NFR-07 | Privacy | F-06/F-07, P-08/P-11, C-05 |
| NFR-08 | Maintainability | S-01–S-06 dan peninjauan relasi kelas/interface |

## 13. Format laporan hasil pengujian

### 13.1 Rekap keseluruhan

| Kategori | Direncanakan | PASS | FAIL | BLOCKED | NOT RUN |
|---|---:|---:|---:|---:|---:|
| Functional / unit (F) | 20 | | | | |
| Database (DB) | 5 | | | | |
| Protocol / authorization (P) | 16 | | | | |
| Stub / contract (S) | 6 | | | | |
| Concurrency (C) | 6 | | | | |
| Network / distributed (N) | 9 | | | | |
| GUI / system (G) | 8 | | | | |
| Performance / usability (E) | 4 | | | | |
| **Total** | **74** | | | | |

Satu kasus dapat digunakan sebagai bukti beberapa kebutuhan tetapi dihitung satu kali dalam rekap. Semua kasus memperoleh tepat satu status akhir untuk commit yang diuji. Ringkasan dapat memuat status sebelumnya secara terpisah.

### 13.2 Metrik evaluasi

| Metrik | Rumus / metode | Target | Aktual |
|---|---|---|---|
| Test pass rate | PASS / (PASS + FAIL) × 100% | Seluruh P0 lulus | |
| Test execution coverage | (PASS + FAIL) / total kasus direncanakan × 100% | Laporkan termasuk kasus yang belum dijalankan | |
| Ticket success rate | Response pembuatan sukses / request pembuatan valid pada C-02 × 100% | 100% pada pengujian normal | |
| Duplicate ticket | Jumlah tiket sukses − jumlah nomor unik di antara tiket sukses | 0 | |
| Missing ticket | Bandingkan nomor yang direspons sukses dengan nomor yang tersimpan | 0 | |
| FIFO accuracy | Pemanggilan yang sesuai urutan FIFO / pemanggilan yang diuji × 100% | 100% | |
| Persistence rate | Tiket dan status yang sama setelah restart / tiket sebelum restart × 100% | 100% | |
| Average response time | Jumlah latency response valid / jumlah response valid | Laporkan dan bandingkan dengan target | |
| Maximum response time | Durasi paling tinggi pada skenario normal LAN | ≤ 1.000 ms | |
| Task completion | Tugas selesai tanpa bantuan / semua tugas yang dicoba × 100% | Laporkan; target usulan minimal 80% | |

Jika penyebut nol, catat N/A, bukan 100%. Angka target 80% pada usability adalah usulan evaluasi tim, bukan ketentuan PRD atau dosen. Jangan mengganti target setelah melihat hasil kecuali perubahan dijelaskan dan didokumentasikan.

### 13.3 Log pelaksanaan dan bukti

| Run ID | Case ID | Tanggal/jam | Commit | Penguji / peninjau | Aktual | Status | Bukti |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

Bukti bisa berupa output `unittest`, log request-response tanpa PIN/nama nyata, screenshot GUI, snapshot data SQLite uji, atau hasil pengukuran. Beri nama yang dapat ditelusuri ke Case ID; simpan sesuai struktur repository yang dipilih tim. Database produksi dan kredensial tidak boleh diunggah.

### 13.4 Catatan temuan dan regression testing

| Defect ID | Case ID | Gejala / penyebab | Tingkat dampak | Perbaikan / commit | Kasus diuji ulang | Status |
|---|---|---|---|---|---|---|
| | | | | | | |

- **Critical:** data hilang, duplikasi tiket, lebih dari satu SERVING, server crash, akses petugas tanpa PIN.
- **Major:** fungsi inti gagal, protokol berbeda, atau GUI tidak dapat digunakan.
- **Minor:** masalah label, tampilan, atau pesan yang tidak menghalangi fungsi inti.

Setelah perbaikan, ulangi kasus yang gagal, kasus terkait, dan G-06. Jangan menghapus hasil gagal sebelumnya; catat bahwa defect telah diperbaiki dan diuji ulang.

## 14. Urutan pelaksanaan untuk tenggat terbatas

| Tahap | Fokus | Bukti minimum |
|---|---|---|
| 1. Smoke test | PING; buat 2 tiket; GET_QUEUE; CALL_NEXT; COMPLETE_TICKET | Response JSON dan data tersimpan |
| 2. Core rules | FIFO, estimasi, status, PIN, input salah | Hasil kasus F/P prioritas P0 |
| 3. Integrasi | GUI dan komponen nyata; stub serta uji silang | G-06 dan catatan integrasi |
| 4. Ketahanan | 10 client, race condition, restart dan server/client down | C-02–C-04, DB-04, N-01–N-06 |
| 5. Evaluasi | LAN, latency, observasi pengguna jika waktu memungkinkan | Tabel hasil, screenshot, analisis dan keterbatasan |

Gunakan `unittest` untuk kasus yang dapat diotomatisasi. Contoh perintah standar `python -m unittest discover -v` dapat dipakai dari direktori proyek setelah struktur pengujian disiapkan tim. Perintah entry point server dan client belum ditentukan dalam dokumen ini.

### 14.1 Exit criteria sebelum demo

- [ ] Seluruh enam command bekerja sesuai protokol.
- [ ] Alur utama GUI (G-06) berhasil pada implementasi nyata.
- [ ] Pengujian nomor unik, FIFO dan satu SERVING telah dilakukan.
- [ ] Minimal 10 client telah diuji secara serentak.
- [ ] Persistensi restart normal telah dibuktikan.
- [ ] Pengujian server down dan client down telah dilakukan.
- [ ] Pengujian keamanan akses PIN dan privasi publik telah dilakukan.
- [ ] Uji stub dan lintas perangkat telah dilakukan atau keterbatasannya dicatat jujur.
- [ ] Tidak ada defect critical atau major yang membuat fungsi inti tidak dapat digunakan.
- [ ] Bukti aktual, commit yang diuji, dan hasil pengujian ulang tersedia.
- [ ] Target yang belum tercapai dan kasus BLOCKED/NOT RUN diungkapkan dalam laporan.

Checklist ini tidak menyatakan aplikasi telah lulus. Jika tenggat tidak memungkinkan seluruh cakupan, jalankan P0 terlebih dahulu, catat yang terlewat, dan jangan mengklaim hasil yang belum diuji.

## 15. Keputusan yang perlu dikonfirmasi tim

Sebelum membekukan pengujian, cocokkan tiga dokumen acuan dan kode implementasi:

- Pada `protocol.md` bagian 12, GET_QUEUE tercantum FR-08, padahal PRD hanya memiliki FR-01–FR-07. Refresh adalah fitur F08; GET_TICKET berkaitan dengan FR-03 dan fitur F03–F05, bukan FR-05 (Complete Ticket). Matriks di atas mengikuti PRD.
- Protokol menyebut NO_ACTIVE_TICKET dan INVALID_STATUS untuk COMPLETE_TICKET tanpa menetapkan urutan validasi jika keduanya berlaku. Kasus F-18/C-04 menguji penolakan dan integritas terlebih dahulu; tim perlu menetapkan satu kode yang deterministik di protocol.md dan menyesuaikan ekspektasi sebelum pengujian final.
- Untuk role tidak dikenal atau nomor tiket salah format, kode error spesifik juga harus disepakati (misalnya VALIDATION_ERROR untuk nilai string di luar aturan). Jangan mengubah kode error hanya pada client.
- Nama tabel mengikuti `design.md` terbaru (`tickets`); konfirmasi nama aktual bersama implementasi.
- Timeout awal 5 detik, tiga putaran concurrency, 20 request performa, dan jumlah peserta merupakan usulan praktis. Catat konfigurasi dan jumlah pelaksanaan yang nyata.

## 16. Kerangka analisis dan kesimpulan laporan

Setelah pengujian, tim dapat menulis analisis berdasarkan pertanyaan berikut:

1. **Fungsional:** fungsi mana yang berhasil dan gagal? Bukti apa yang menunjukkan hal itu?
2. **Integritas:** apakah ada tiket duplikat, hilang, salah urutan, atau lebih dari satu SERVING? Mengapa?
3. **Performa:** bagaimana latency satu client dibandingkan sejumlah client? Apakah target tercapai? Jelaskan lingkungan dan beban pengujian.
4. **Reliability:** apa yang terjadi setelah server dihentikan atau client terputus? Bagaimana aplikasi pulih melalui Refresh?
5. **Usability:** masalah nyata apa yang diamati, bukan diasumsikan?
6. **Keterbatasan:** apa yang belum diuji, dan risiko apa yang masih tersisa?
7. **Kesimpulan:** bandingkan tujuan PRD dengan hasil aktual, lalu usulkan pengembangan selanjutnya.

Penggunaan AI dalam dokumen ini bersifat rancangan bantuan awal. Tim harus meninjau, memilih dan menyesuaikan kasus, mengembangkan serta menjalankan pengujian sendiri sesuai integritas akademik, dan mengisi hasil serta kesimpulan berdasarkan bukti yang benar-benar diperoleh. Catat penggunaan AI sesuai aturan dosen.

## 17. Dokumen acuan

- `PRD.md` v1.0 — kebutuhan produk dan target performa.
- `protocol.md` v1.0 — kontrak request-response, validasi dan koneksi.
- `design.md` v1.0 — komponen, kelas, database, GUI, concurrency.
- Buku Pemrograman Berorientasi Objek, Bab 15.10 dan 15.11.4, 15.11.7–15.11.8 — pengujian jaringan, pengujian silang, stub, multithread, distributed, dan penanganan kegagalan.
- Final Exam EF234302 Object-Oriented Programming, khususnya halaman 2–4 — spesifikasi, test case, kriteria penilaian, dan integritas akademik.

---

**Akhir Dokumen — AntriKampus Test Plan v1.0**
