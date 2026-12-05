import mysql.connector

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3307, 
    "user": "root",
    "password": "", 
    "database": "db_pakar_diare",
}


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)