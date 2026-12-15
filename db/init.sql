-- Inisialisasi Database DriveEase (Sistem Informasi Rental Kendaraan)
CREATE DATABASE IF NOT EXISTS driveease_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE driveease_db;

-- Tabel daftar kendaraan yang disewakan
CREATE TABLE IF NOT EXISTS vehicles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(30) NOT NULL,
    plate_number VARCHAR(20) NOT NULL UNIQUE,
    daily_rate INT NOT NULL,
    status ENUM('Tersedia', 'Disewa') NOT NULL DEFAULT 'Tersedia',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabel transaksi penyewaan kendaraan
CREATE TABLE IF NOT EXISTS rentals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    vehicle_id INT NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    customer_phone VARCHAR(25) NOT NULL,
    days INT NOT NULL,
    total_price INT NOT NULL,
    rent_date DATE NOT NULL,
    return_date DATE NULL,
    status ENUM('Aktif', 'Selesai') NOT NULL DEFAULT 'Aktif',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rentals_vehicle
        FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        ON DELETE CASCADE
);

-- Data awal kendaraan (diisi hanya jika tabel masih kosong)
INSERT INTO vehicles (name, category, plate_number, daily_rate, status)
SELECT * FROM (
    SELECT 'Toyota Avanza 1.5 G' AS name, 'Mobil' AS category, 'BE 1024 AC' AS plate_number, 350000 AS daily_rate, 'Tersedia' AS status
    UNION ALL SELECT 'Honda Brio RS', 'Mobil', 'BE 1482 BD', 300000, 'Disewa'
    UNION ALL SELECT 'Mitsubishi Xpander', 'Mobil', 'BE 1875 CF', 450000, 'Tersedia'
    UNION ALL SELECT 'Yamaha NMAX 155', 'Motor', 'BE 4321 XY', 120000, 'Tersedia'
    UNION ALL SELECT 'Honda Vario 160', 'Motor', 'BE 5589 ZW', 90000, 'Tersedia'
) AS seed_vehicles
WHERE NOT EXISTS (SELECT 1 FROM vehicles LIMIT 1);

-- Data awal 1 transaksi sewa aktif (sesuai status Honda Brio RS = Disewa)
INSERT INTO rentals (vehicle_id, customer_name, customer_phone, days, total_price, rent_date, return_date, status)
SELECT v.id, 'Andi Pratama', '0812-7788-9900', 3, 900000, CURDATE(), NULL, 'Aktif'
FROM vehicles v
WHERE v.plate_number = 'BE 1482 BD'
  AND NOT EXISTS (SELECT 1 FROM rentals LIMIT 1);
