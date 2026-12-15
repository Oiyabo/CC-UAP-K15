import os
import pymysql
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

from db import format_rupiah, get_connection

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "driveease-secret-uap-2026")
app.jinja_env.filters["rupiah"] = format_rupiah


@app.route("/")
def index():
    """Halaman utama: ringkasan statistik armada dan daftar kendaraan."""
    keyword = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip()

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_vehicles,
                    SUM(CASE WHEN status = 'Tersedia' THEN 1 ELSE 0 END) AS available_vehicles,
                    SUM(CASE WHEN status = 'Disewa' THEN 1 ELSE 0 END) AS rented_vehicles
                FROM vehicles
                """
            )
            stats = cur.fetchone() or {}

            cur.execute("SELECT COUNT(*) AS active_rentals FROM rentals WHERE status = 'Aktif'")
            rental_stats = cur.fetchone() or {}

            query = "SELECT * FROM vehicles WHERE 1=1"
            params = []
            if keyword:
                query += " AND (name LIKE %s OR plate_number LIKE %s OR category LIKE %s)"
                like = f"%{keyword}%"
                params.extend([like, like, like])
            if status_filter in ("Tersedia", "Disewa"):
                query += " AND status = %s"
                params.append(status_filter)
            query += " ORDER BY id DESC"

            cur.execute(query, params)
            vehicles = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "index.html",
        vehicles=vehicles,
        stats={
            "total": int(stats.get("total_vehicles") or 0),
            "available": int(stats.get("available_vehicles") or 0),
            "rented": int(stats.get("rented_vehicles") or 0),
            "active_rentals": int(rental_stats.get("active_rentals") or 0),
        },
        keyword=keyword,
        status_filter=status_filter,
    )


@app.route("/vehicles/add", methods=["POST"])
def add_vehicle():
    """Menambahkan data kendaraan baru ke database."""
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    plate_number = request.form.get("plate_number", "").strip().upper()
    daily_rate_raw = request.form.get("daily_rate", "0").strip()

    if not name or category not in ("Mobil", "Motor") or not plate_number:
        flash("Lengkapi nama kendaraan, kategori, dan nomor polisi dengan benar.", "danger")
        return redirect(url_for("index"))

    try:
        daily_rate = int(daily_rate_raw)
        if daily_rate <= 0:
            raise ValueError
    except ValueError:
        flash("Tarif sewa per hari harus berupa angka lebih dari 0.", "danger")
        return redirect(url_for("index"))

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO vehicles (name, category, plate_number, daily_rate, status)
                VALUES (%s, %s, %s, %s, 'Tersedia')
                """,
                (name, category, plate_number, daily_rate),
            )
        conn.commit()
        flash(f"Kendaraan '{name}' ({plate_number}) berhasil ditambahkan.", "success")
    except pymysql.err.IntegrityError:
        conn.rollback()
        flash(f"Nomor polisi '{plate_number}' sudah terdaftar.", "warning")
    finally:
        conn.close()

    return redirect(url_for("index"))


@app.route("/vehicles/edit/<int:vehicle_id>", methods=["POST"])
def edit_vehicle(vehicle_id: int):
    """Memperbarui informasi kendaraan yang sudah ada."""
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    plate_number = request.form.get("plate_number", "").strip().upper()
    daily_rate_raw = request.form.get("daily_rate", "0").strip()

    if not name or category not in ("Mobil", "Motor") or not plate_number:
        flash("Data kendaraan tidak valid.", "danger")
        return redirect(url_for("index"))

    try:
        daily_rate = int(daily_rate_raw)
        if daily_rate <= 0:
            raise ValueError
    except ValueError:
        flash("Tarif sewa per hari harus berupa angka lebih dari 0.", "danger")
        return redirect(url_for("index"))

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE vehicles
                SET name = %s, category = %s, plate_number = %s, daily_rate = %s
                WHERE id = %s
                """,
                (name, category, plate_number, daily_rate, vehicle_id),
            )
        conn.commit()
        flash(f"Data kendaraan '{name}' berhasil diperbarui.", "success")
    except pymysql.err.IntegrityError:
        conn.rollback()
        flash(f"Nomor polisi '{plate_number}' sudah digunakan kendaraan lain.", "warning")
    finally:
        conn.close()

    return redirect(url_for("index"))


@app.route("/vehicles/delete/<int:vehicle_id>", methods=["POST"])
def delete_vehicle(vehicle_id: int):
    """Menghapus kendaraan jika statusnya tidak sedang disewa."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT name, status FROM vehicles WHERE id = %s", (vehicle_id,))
            vehicle = cur.fetchone()
            if not vehicle:
                flash("Kendaraan tidak ditemukan.", "warning")
                return redirect(url_for("index"))
            if vehicle["status"] == "Disewa":
                flash("Kendaraan sedang disewa, selesaikan transaksi sebelum menghapus.", "warning")
                return redirect(url_for("index"))

            cur.execute("DELETE FROM vehicles WHERE id = %s", (vehicle_id,))
        conn.commit()
        flash(f"Kendaraan '{vehicle['name']}' berhasil dihapus.", "success")
    finally:
        conn.close()

    return redirect(url_for("index"))


@app.route("/rentals")
def rentals():
    """Halaman transaksi penyewaan dan pengembalian kendaraan."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, category, plate_number, daily_rate FROM vehicles WHERE status = 'Tersedia' ORDER BY name ASC"
            )
            available_vehicles = cur.fetchall()

            cur.execute(
                """
                SELECT
                    r.id, r.customer_name, r.customer_phone, r.days,
                    r.total_price, r.rent_date, r.return_date, r.status,
                    v.name AS vehicle_name, v.category AS vehicle_category,
                    v.plate_number AS plate_number
                FROM rentals r
                JOIN vehicles v ON r.vehicle_id = v.id
                ORDER BY FIELD(r.status, 'Aktif', 'Selesai'), r.id DESC
                """
            )
            rental_list = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "rentals.html",
        available_vehicles=available_vehicles,
        rentals=rental_list,
    )


@app.route("/rentals/create", methods=["POST"])
def create_rental():
    """Mencatat transaksi sewa baru dan mengubah status kendaraan menjadi Disewa."""
    vehicle_id_raw = request.form.get("vehicle_id", "").strip()
    customer_name = request.form.get("customer_name", "").strip()
    customer_phone = request.form.get("customer_phone", "").strip()
    days_raw = request.form.get("days", "1").strip()

    try:
        vehicle_id = int(vehicle_id_raw)
        days = int(days_raw)
        if days <= 0:
            raise ValueError
    except ValueError:
        flash("Pilih kendaraan dan masukkan lama sewa minimal 1 hari.", "danger")
        return redirect(url_for("rentals"))

    if not customer_name or not customer_phone:
        flash("Nama penyewa dan nomor HP wajib diisi.", "danger")
        return redirect(url_for("rentals"))

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, daily_rate, status FROM vehicles WHERE id = %s FOR UPDATE",
                (vehicle_id,),
            )
            vehicle = cur.fetchone()
            if not vehicle or vehicle["status"] != "Tersedia":
                conn.rollback()
                flash("Kendaraan tidak tersedia untuk disewa.", "warning")
                return redirect(url_for("rentals"))

            total_price = int(vehicle["daily_rate"]) * days
            cur.execute(
                """
                INSERT INTO rentals (vehicle_id, customer_name, customer_phone, days, total_price, rent_date, status)
                VALUES (%s, %s, %s, %s, %s, CURDATE(), 'Aktif')
                """,
                (vehicle_id, customer_name, customer_phone, days, total_price),
            )
            cur.execute("UPDATE vehicles SET status = 'Disewa' WHERE id = %s", (vehicle_id,))
        conn.commit()
        flash(f"Penyewaan '{vehicle['name']}' oleh {customer_name} berhasil dicatat.", "success")
    except pymysql.MySQLError:
        conn.rollback()
        flash("Terjadi kesalahan saat menyimpan transaksi sewa.", "danger")
    finally:
        conn.close()

    return redirect(url_for("rentals"))


@app.route("/rentals/return/<int:rental_id>", methods=["POST"])
def return_rental(rental_id: int):
    """Menyelesaikan penyewaan dan mengembalikan status kendaraan menjadi Tersedia."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, vehicle_id, status FROM rentals WHERE id = %s FOR UPDATE",
                (rental_id,),
            )
            rental = cur.fetchone()
            if not rental:
                conn.rollback()
                flash("Data penyewaan tidak ditemukan.", "warning")
                return redirect(url_for("rentals"))
            if rental["status"] == "Selesai":
                conn.rollback()
                flash("Transaksi sewa ini sudah selesai.", "info")
                return redirect(url_for("rentals"))

            cur.execute(
                "UPDATE rentals SET status = 'Selesai', return_date = CURDATE() WHERE id = %s",
                (rental_id,),
            )
            cur.execute(
                "UPDATE vehicles SET status = 'Tersedia' WHERE id = %s",
                (rental["vehicle_id"],),
            )
        conn.commit()
        flash("Kendaraan berhasil dikembalikan dan status kembali Tersedia.", "success")
    except pymysql.MySQLError:
        conn.rollback()
        flash("Terjadi kesalahan saat memproses pengembalian.", "danger")
    finally:
        conn.close()

    return redirect(url_for("rentals"))


@app.route("/health")
def health():
    """Endpoint pengecekan status aplikasi dan koneksi database."""
    try:
        conn = get_connection(retries=1)
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return jsonify({"status": "ok", "database": "connected"}), 200
    except pymysql.MySQLError as err:
        return jsonify({"status": "error", "database": str(err)}), 503


if __name__ == "__main__":
    # Wajib listen di 0.0.0.0 (bukan 127.0.0.1) agar bisa diakses dari luar container Docker
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
