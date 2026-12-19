"""Konfigurasi server MySQL. Tidak ada kredensial di repositori."""
import os
import tempfile
from pathlib import Path

import mysql.connector


def get_db_connection():
    cloud = os.getenv("VERCEL") == "1"
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    local = host in ("127.0.0.1", "localhost", "::1")
    if cloud and local:
        raise mysql.connector.Error("MYSQL_HOST harus berupa host MySQL cloud.")
    if cloud and not os.getenv("MYSQL_DATABASE"):
        raise mysql.connector.Error("MYSQL_DATABASE wajib diatur di Vercel.")
    if not os.getenv("MYSQL_USER") or not os.getenv("MYSQL_PASSWORD"):
        raise mysql.connector.Error("Konfigurasi MySQL belum lengkap.")
    try:
        port = int(os.getenv("MYSQL_PORT", "3306"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise mysql.connector.Error("MYSQL_PORT tidak valid.") from None

    options = dict(
        host=host,
        port=port,
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.getenv("MYSQL_DATABASE", "db_pakar_diare"),
        connection_timeout=8,
        charset="utf8mb4",
        use_pure=True,
    )
    if local:
        return mysql.connector.connect(**options)

    import certifi
    ca = os.getenv("MYSQL_CA_PEM", "").strip().replace("\\n", "\n")
    options.update(ssl_verify_cert=True, ssl_verify_identity=True)
    if not ca:
        return mysql.connector.connect(**options, ssl_ca=certifi.where())
    # Connector/Python memerlukan jalur file. Hanya sertifikat publik CA.
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "ca.pem"
        path.write_text(ca + "\n", encoding="ascii")
        return mysql.connector.connect(**options, ssl_ca=str(path))
