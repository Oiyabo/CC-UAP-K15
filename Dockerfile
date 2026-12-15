# Base image Python 3.11 versi slim agar ukuran image ringan dan stabil
FROM python:3.11-slim

# Agar output print/log langsung muncul di `docker logs` tanpa tertahan buffer
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Menetapkan direktori kerja utama di dalam container
WORKDIR /app

# Salin requirements terlebih dahulu untuk memanfaatkan Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin seluruh source code aplikasi web ke /app
COPY app/ .

# Informasi port yang digunakan oleh server Flask di dalam container
EXPOSE 5000

# Perintah utama untuk menjalankan aplikasi saat container menyala
CMD ["python", "app.py"]
