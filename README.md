# DriveEase – Sistem Informasi Rental Kendaraan

Aplikasi web sistem informasi rental kendaraan sederhana berbasis **Python (Flask)** dan **MySQL 8.0** yang dikemas dan dijalankan menggunakan **Docker** (*multi-container*) dengan **Docker Compose**.

Proyek ini dibuat untuk memenuhi **UAP Praktikum Cloud Computing – Universitas Lampung (S1 Ilmu Komputer)**.

---

## Anggota Kelompok 15 (S1 Ilmu Komputer)

| No | Nama | NPM | Peran Utama |
| :-: | :--- | :--- | :--- |
| 1 | **Faqih Lakaisha Putra** | `2417051037` | Backend Logika Aplikasi & Koneksi Database (`app/app.py`, `app/db.py`) |
| 2 | **Herdi Irawan** | `2417051040` | Skema Database (`db/init.sql`) & Containerization (`Dockerfile`, `.dockerignore`) |
| 3 | **M. Faris Adithya** | `2417051046` | Frontend Web (`app/templates/`), Dokumentasi (`README.md`) & Presentasi |
| 4 | **Maulana Ramadhan** | `2417051065` | Project Lead, Orkestrasi Docker Compose (`compose.yaml`) & Integrasi |

---

## Fitur Utama Aplikasi

1. **Dashboard & Armada Kendaraan (`/`)**:
   - Ringkasan statistik (Total Kendaraan, Tersedia, Sedang Disewa, Transaksi Aktif).
   - Pencarian berdasarkan nama/plat/kategori serta filter status (`Tersedia` / `Disewa`).
   - Tambah, edit, dan hapus data kendaraan (mobil/motor).
2. **Transaksi Sewa & Pengembalian (`/rentals`)**:
   - Mencatat penyewaan baru (otomatis menghitung estimasi tarif dan mengubah status kendaraan menjadi `Disewa`).
   - Memproses pengembalian kendaraan (mencatat tanggal kembali dan mengembalikan status kendaraan menjadi `Tersedia`).
3. **Health Check (`/health`)**:
   - Endpoint JSON untuk memeriksa status aplikasi web dan konektivitas ke container database.

---

## Arsitektur Docker

Aplikasi dijalankan menggunakan 2 container terpisah yang saling terhubung dalam satu Docker *bridge network* (`driveease-net`):

- **`driveease-web`** (dibangun dari `Dockerfile` berbasis `python:3.11-slim`): menjalankan server Flask pada port `5000` (dipetakan ke port `5000` host).
- **`driveease-db`** (menggunakan image resmi `mysql:8.0`): menyimpan data pada *named volume* `mysql_data` dan otomatis menjalankan `db/init.sql` saat inisialisasi awal.

---

## Struktur Proyek

```text
.
├── app/
│   ├── templates/
│   │   ├── base.html        # Layout dasar Bootstrap 5 & navigasi
│   │   ├── index.html       # Halaman dashboard & CRUD kendaraan
│   │   └── rentals.html     # Halaman transaksi sewa & pengembalian
│   ├── app.py               # Server Flask & routing aplikasi
│   └── db.py                # Modul koneksi MySQL via environment variable
├── db/
│   └── init.sql             # Pembuatan tabel & data awal (seed data)
├── .dockerignore            # Daftar file yang dikecualikan dari build context
├── .env.example             # Contoh konfigurasi environment variable
├── .gitignore
├── compose.yaml             # Orkestrasi multi-container (web + db + network + volume)
├── Dockerfile               # Resep pembuatan image aplikasi web DriveEase
├── PANDUAN_ANGGOTA.md       # Panduan belajar & pembagian materi presentasi tim
├── README.md                # Petunjuk menjalankan aplikasi
└── requirements.txt         # Dependensi Python (Flask, PyMySQL, cryptography)
```

---

## Prasyarat

- **Docker Desktop** (Windows/macOS) atau **Docker Engine + Docker Compose plugin** (Linux) sudah terpasang dan berjalan.
- **Git** (untuk clone repository).

---

## Cara Menjalankan Aplikasi

### Opsi 1: Menggunakan Docker Compose (Direkomendasikan)

1. **Clone repository dan masuk ke folder proyek:**
   ```bash
   git clone https://github.com/Oiyabo/CC-UAP-K15.git
   cd CC-UAP-K15
   ```

2. **(Opsional) Buat file `.env` jika ingin mengubah password/port default:**
   ```bash
   cp .env.example .env
   ```
   > Tanpa file `.env` pun, `compose.yaml` sudah dilengkapi nilai default sehingga tetap langsung berjalan.

3. **Build image dan jalankan seluruh container:**
   ```bash
   docker compose up -d --build
   ```

4. **Pastikan kedua container sudah berstatus `running` / `healthy`:**
   ```bash
   docker compose ps
   ```

5. **Buka aplikasi di browser:**
   - Dashboard Utama: [http://localhost:5000](http://localhost:5000)
   - Halaman Transaksi Sewa: [http://localhost:5000/rentals](http://localhost:5000/rentals)
   - Endpoint Health Check: [http://localhost:5000/health](http://localhost:5000/health)

---

### Opsi 2: Build & Run Manual Tanpa Docker Compose (Referensi Demonstrasi CLI)

Jika ingin menunjukkan proses `docker build` dan `docker run` secara manual:

```bash
# 1. Buat network & volume
docker network create driveease-net
docker volume create mysql_data

# 2. Jalankan container MySQL
docker run -d --name driveease-db --network driveease-net \
  -e MYSQL_ROOT_PASSWORD=root_driveease_2026 \
  -e MYSQL_DATABASE=driveease_db \
  -e MYSQL_USER=driveease_user \
  -e MYSQL_PASSWORD=driveease_pass \
  -v mysql_data:/var/lib/mysql \
  -v "$(pwd)/db/init.sql:/docker-entrypoint-initdb.d/init.sql:ro" \
  mysql:8.0

# 3. Build image web dari Dockerfile
docker build -t driveease-web:1.0 .

# 4. Jalankan container web
docker run -d --name driveease-web --network driveease-net -p 5000:5000 \
  -e DB_HOST=driveease-db \
  -e DB_PORT=3306 \
  -e DB_NAME=driveease_db \
  -e DB_USER=driveease_user \
  -e DB_PASSWORD=driveease_pass \
  driveease-web:1.0
```

---

## Perintah Penting Lainnya

- **Melihat log aplikasi web & database:**
  ```bash
  docker compose logs -f
  ```
- **Menghentikan container (data database tetap tersimpan di volume):**
  ```bash
  docker compose down
  ```
- **Menghentikan container sekaligus mereset ulang database (hapus volume):**
  ```bash
  docker compose down -v
  ```
