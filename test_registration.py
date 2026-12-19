import unittest
from unittest.mock import MagicMock, patch
import mysql.connector as mysql
import app

class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        self.data = dict(mode="register", nama_lengkap="Uji", email="uji@example.com", no_telepon="000")
        self.db = MagicMock()
        self.cursor = self.db.cursor.return_value
        self.cursor.lastrowid = 42
        self.cursor.fetchall.return_value = []
        self.cursor.fetchone.return_value = dict(id_user=42, nama_lengkap="Uji", email="uji@example.com")
        self.connect = self.enterContext(patch("app.get_db_connection", return_value=self.db))
        self.enterContext(patch("app.time.sleep"))
        self.busy = mysql.Error(errno=1226, msg="private_error")

    def test_register(self):
        result = self.client.post("/", data=self.data, follow_redirects=True)
        self.assertIn(b"Pendaftaran berhasil", result.data)
        self.db.commit.assert_called_once()
        self.connect.assert_called_once()
        self.cursor.execute.assert_called_once()
        self.db.close.assert_called_once()
        self.client.get("/dashboard")
        self.assertEqual(self.connect.call_count, 2)

    def test_duplicate(self):
        self.cursor.execute.side_effect = mysql.IntegrityError(errno=1062)
        self.assertIn(b"Email sudah terdaftar", self.client.post("/", data=self.data).data)
        self.db.commit.assert_not_called()
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_uncertain_commit(self):
        self.db.commit.side_effect = self.busy
        result = self.client.post("/", data=self.data)
        self.assertEqual(result.status_code, 503)
        self.assertIn(b"coba login", result.data)
        self.assertNotIn(b"private_error", result.data)
        self.connect.assert_called_once()
        self.cursor.execute.assert_called_once()

    def test_login_and_history(self):
        self.connect.side_effect = [self.busy, self.db, self.busy, self.busy, self.db]
        result = self.client.post("/", data=dict(self.data, mode="login"), follow_redirects=True)
        self.assertIn(b"Coba muat lagi", result.data)
        self.assertNotIn(b"Belum ada riwayat", result.data)
        self.assertEqual(self.connect.call_count, 4)
        self.assertIn(b"Belum ada riwayat", self.client.get("/dashboard").data)
        self.client.get("/keluar")
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_busy_register(self):
        self.connect.side_effect = self.busy
        result = self.client.post("/", data=self.data)
        self.assertIn(b"Pendaftaran belum dapat dikonfirmasi", result.data)
        self.connect.assert_called_once()

    def test_busy_consultation(self):
        with self.client.session_transaction() as session:
            session["user_id"] = 42
        with patch("app.ambil_basis_pengetahuan", side_effect=self.busy):
            result = self.client.get("/konsultasi")
        self.assertIn(b"Kembali ke dashboard", result.data)
        self.assertEqual(result.status_code, 503)
