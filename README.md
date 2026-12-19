# Sistem Pakar Diare

[Buka aplikasi](https://sistempakardiare.vercel.app/)

Aplikasi Flask ini menggunakan metode **Forward Chaining** untuk mencocokkan gejala yang dipilih dengan aturan di MySQL. Halaman hasil menampilkan kesimpulan sistem, gejala yang dipilih, dan penjelasan aturan. Pengguna dapat melihat riwayat konsultasi di dashboard.

> Gunakan data fiktif untuk pengujian. Aplikasi hanya memeriksa nama lengkap dan email saat login. Siapa pun yang mengetahui keduanya dapat membuka riwayat akun tersebut. Jangan memasukkan data pasien nyata atau menggunakan hasil aplikasi sebagai pengganti pemeriksaan medis.

## Cara mencoba

1. Pilih **Daftar sekarang**, lalu masukkan nama, email, dan nomor telepon fiktif. Gunakan alamat unik dengan domain `example.com`.
2. Pilih **Mulai Tes**, centang gejala, lalu klik **Proses Diagnosa**.
3. Untuk menguji aturan R01 dengan data referensi awal, pilih hanya G01 dan G06. Hasil yang diharapkan adalah P01.
4. Kembali ke dashboard, keluar, lalu masuk dengan nama dan email yang sama. Pastikan hasil tadi masih ada di riwayat.

## Menjalankan aplikasi di Windows

Siapkan Python, MySQL 8, dan database kosong khusus aplikasi ini. Gunakan salinan database pengujian yang terpisah dari produksi.

1. Di MySQL Workbench, pilih schema kosong dan jalankan skrip inisialisasi yang diperoleh dari pengelola proyek. File SQL disimpan terpisah dari repositori.
2. Pastikan data awal berisi 5 penyakit, 16 gejala, 5 aturan, dan 10 detail aturan. Tabel `users`, `konsultasi`, dan `detail_konsultasi` harus tersedia untuk menyimpan data pengujian. Tabel `admin` dan dua tabel cadangan tidak digunakan dalam proses diagnosis.
3. Buka PowerShell di folder proyek dan jalankan perintah berikut.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:MYSQL_HOST = "127.0.0.1"
$env:MYSQL_PORT = "3306"
$env:MYSQL_DATABASE = "db_pakar_diare"
$env:MYSQL_USER = Read-Host "Pengguna MySQL"
$env:MYSQL_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Password MySQL" -AsSecureString)).Password
$env:FLASK_SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
.\.venv\Scripts\python.exe app.py
```

Sesuaikan host, port, dan nama database dengan server lokal. Buka [localhost pada port 5002](http://127.0.0.1:5002/). Aplikasi membaca variabel dari lingkungan proses. File `.env.example` hanya berisi daftar nama variabel.

## Deployment di Vercel

Gunakan branch `main` dan preset Flask. File CSS berada di `public/static/style.css`. Atur variabel berikut untuk lingkungan Production.

| Variabel | Nilai |
| --- | --- |
| `MYSQL_HOST` | Host MySQL dari penyedia layanan |
| `MYSQL_PORT` | Port yang tercantum di panel penyedia |
| `MYSQL_DATABASE` | Nama lengkap database, termasuk akhiran dari penyedia |
| `MYSQL_USER` | Pengguna database aplikasi |
| `MYSQL_PASSWORD` | Kata sandi database, simpan sebagai Secret |
| `FLASK_SECRET_KEY` | Kunci acak khusus aplikasi minimal 32 karakter, simpan sebagai Secret dan pertahankan antar-deployment |
| `MYSQL_CA_PEM` | Opsional, isi sertifikat CA publik jika penyedia menggunakan CA khusus |

Jangan commit kredensial, file SQL, atau data pengguna. Setelah mengubah variabel, lakukan deployment baru dari revisi yang benar. Periksa status deployment dan commit yang aktif sebelum menguji aplikasi. Jika muncul HTTP 503, periksa kode kesalahan MySQL di Runtime Logs serta pengaturan koneksi dan TLS.

### Memeriksa deployment setelah push

1. Buka commit terbaru di GitHub dan catat ID pendeknya.
2. Periksa status Vercel pada commit itu. Jika gagal, buka **Details** untuk melihat alasannya.
3. Di Vercel, buka **Deployments** dan cocokkan ID commit dengan bagian **Source**. Pastikan deployment Production berstatus **Ready** dan **Current**.
4. Buka domain produksi dan periksa apakah halaman login beserta tampilannya dimuat dengan benar.
