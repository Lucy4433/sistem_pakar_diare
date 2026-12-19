# Sistem Pakar Diare

Salinan untuk pengujian dengan data fiktif. Login lama hanya menggunakan nama dan email. Jangan memakai data pasien nyata.

Gunakan database MySQL terpisah. Ekspor struktur lengkap db_pakar_diare dan data referensi penyakit, gejala, aturan, detail_aturan. Kosongkan data pribadi users, konsultasi, detail_konsultasi. Periksa tabel lain sebelum impor. Jangan gunakan SQL aplikasi hardware.

Isi environment Vercel sesuai .env.example. Gunakan nama database lengkap yang diberikan penyedia, port dari panel dan kunci FLASK_SECRET_KEY acak minimal 32 karakter. MYSQL_CA_PEM hanya jika CA khusus diperlukan. Jangan commit rahasia. CSS berada di public/static. Pastikan proyek Vercel dan branch main benar.

Aplikasi ini menggunakan metode forward Chaining
