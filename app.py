import os
import secrets
import mysql.connector
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session
from config import get_db_connection
from inference_fc import ambil_basis_pengetahuan, jalankan_forward_chaining

app = Flask(__name__, static_folder="public/static", static_url_path="/static")
app.secret_key = os.getenv("FLASK_SECRET_KEY")
if os.getenv("VERCEL") == "1" and len(app.secret_key or "") < 32:
    raise RuntimeError("Atur FLASK_SECRET_KEY minimal 32 karakter.")
app.secret_key = app.secret_key or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.getenv("VERCEL") == "1")


@app.errorhandler(mysql.connector.Error)
def database_error(exc):
    app.logger.error("MySQL error %s", exc.errno)
    return "Database belum tersedia. Silakan coba lagi nanti.", 503



def user_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated


@app.route("/", methods=["GET", "POST"])
def index():
    if session.get("user_id") and request.method == "GET":
        return redirect(url_for("dashboard"))

    error = None
    if request.method == "POST":
        mode = request.form.get("mode", "login")
        nama = request.form.get("nama_lengkap", "").strip()
        email = request.form.get("email", "").strip().lower()
        no_telp = request.form.get("no_telepon", "").strip()

        if not nama or not email:
            error = "Nama dan email wajib diisi."
        elif mode == "register" and not no_telp:
            error = "Nomor telepon wajib diisi untuk pengguna baru."
        else:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            try:
                if mode == "register":
                    cursor.execute("SELECT id_user FROM users WHERE email = %s", (email,))
                    existing = cursor.fetchone()
                    if existing:
                        error = "Email sudah terdaftar. Silakan beralih ke tab Masuk."
                    else:
                        cursor.execute(
                            """
                            INSERT INTO users (nama_lengkap, email, no_telepon)
                            VALUES (%s, %s, %s)
                            """,
                            (nama, email, no_telp),
                        )
                        conn.commit()
                        session["user_id"] = cursor.lastrowid
                        session["user_nama"] = nama
                        session["user_email"] = email
                        return redirect(url_for("dashboard"))
                else:
                    cursor.execute(
                        """
                        SELECT id_user, nama_lengkap, email
                        FROM users
                        WHERE email = %s AND LOWER(nama_lengkap) = LOWER(%s)
                        """,
                        (email, nama),
                    )
                    user_row = cursor.fetchone()
                    if user_row:
                        session["user_id"] = user_row["id_user"]
                        session["user_nama"] = user_row["nama_lengkap"]
                        session["user_email"] = user_row["email"]
                        return redirect(url_for("dashboard"))
                    error = "Nama atau email tidak cocok. Jika pengguna baru, pilih tab Daftar."
            finally:
                cursor.close()
                conn.close()

    return render_template("index.html", error=error)


@app.route("/keluar")
def keluar():
    session.pop("user_id", None)
    session.pop("user_nama", None)
    session.pop("user_email", None)
    return redirect(url_for("index"))


@app.route("/dashboard", methods=["GET"])
@user_required
def dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT k.id_konsultasi, k.tanggal, k.usia_tahun,
                   k.id_penyakit_hasil, k.catatan_hasil, p.nama_penyakit
            FROM konsultasi k
            LEFT JOIN penyakit p ON k.id_penyakit_hasil = p.id_penyakit
            WHERE k.id_user = %s
            ORDER BY k.tanggal DESC, k.id_konsultasi DESC
            """,
            (session["user_id"],),
        )
        riwayat_user = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return render_template(
        "dashboard.html",
        user_nama=session.get("user_nama"),
        user_email=session.get("user_email"),
        riwayat_user=riwayat_user,
    )


@app.route("/konsultasi", methods=["GET"])
@user_required
def konsultasi():
    _, gejala_map, _ = ambil_basis_pengetahuan()
    daftar_gejala = list(gejala_map.values())
    return render_template(
        "konsultasi.html",
        user_nama=session.get("user_nama"),
        daftar_gejala=daftar_gejala,
    )


@app.route("/diagnosa", methods=["POST"])
@user_required
def diagnosa():
    nama_pengguna = request.form.get("nama_pengguna", "").strip() or session.get("user_nama")
    usia_raw = request.form.get("usia_tahun", "").strip()
    usia_tahun = int(usia_raw) if usia_raw.isdigit() else None
    gejala_dipilih = request.form.getlist("gejala")

    hasil = jalankan_forward_chaining(gejala_dipilih)

    # === PERBAIKAN: Gabungkan diagnosis dan red flag agar tidak saling menimpa ===
    id_penyakit_hasil = None
    catatan_hasil_parts = []

    if hasil["diagnosis_utama"]:
        id_penyakit_hasil = hasil["diagnosis_utama"]["id_penyakit"]
        catatan_hasil_parts.append(hasil["diagnosis_utama"]["nama_penyakit"])

    # Jika ada red flag, tambahkan peringatan darurat
    if hasil["red_flags"]:
        catatan_hasil_parts.append("TERDETEKSI TANDA BAHAYA (RED FLAG): Segera periksa ke dokter/IGD!")

    if not catatan_hasil_parts:
        catatan_hasil = "Belum dapat menyimpulkan diagnosis spesifik berdasarkan gejala yang dipilih"
    else:
        catatan_hasil = " | ".join(catatan_hasil_parts)
    # === AKHIR PERBAIKAN ===

    conn = get_db_connection()
    cursor = conn.cursor()
    id_konsultasi = None
    try:
        cursor.execute(
            """
            INSERT INTO konsultasi (id_user, nama_pengguna, usia_tahun, id_penyakit_hasil, catatan_hasil)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (session.get("user_id"), nama_pengguna, usia_tahun, id_penyakit_hasil, catatan_hasil),
        )
        id_konsultasi = cursor.lastrowid

        for kode_g in hasil["working_memory"]:
            cursor.execute(
                """
                INSERT INTO detail_konsultasi (id_konsultasi, id_gejala, jawaban)
                VALUES (%s, %s, 'YA')
                """,
                (id_konsultasi, kode_g),
            )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    _, gejala_map, _ = ambil_basis_pengetahuan()
    detail_gejala_terpilih = [
        gejala_map[kode] for kode in hasil["working_memory"] if kode in gejala_map
    ]

    return render_template(
        "hasil.html",
        id_konsultasi=id_konsultasi,
        nama_pengguna=nama_pengguna,
        usia_tahun=usia_tahun,
        hasil=hasil,
        detail_gejala_terpilih=detail_gejala_terpilih,
    )


if __name__ == "__main__":
    app.run(debug=False, port=5002)