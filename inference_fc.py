from config import get_db_connection


def ambil_basis_pengetahuan():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT id_penyakit, nama_penyakit, prioritas, min_gejala,
                   deskripsi, solusi, catatan_rujukan
            FROM penyakit
            ORDER BY prioritas ASC, id_penyakit ASC
            """
        )
        penyakit_rows = cursor.fetchall()

        cursor.execute(
            """
            SELECT id_gejala, nama_gejala, pertanyaan,
                   is_tanda_dehidrasi, is_red_flag, catatan_pakar
            FROM gejala
            ORDER BY id_gejala ASC
            """
        )
        gejala_rows = cursor.fetchall()

        cursor.execute(
            """
            SELECT a.id_aturan, a.id_penyakit, a.keterangan,
                   da.id_gejala, da.wajib_ada
            FROM aturan a
            JOIN detail_aturan da ON a.id_aturan = da.id_aturan
            ORDER BY a.id_aturan ASC, da.id_gejala ASC
            """
        )
        detail_rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    penyakit_map = {row["id_penyakit"]: row for row in penyakit_rows}
    gejala_map = {row["id_gejala"]: row for row in gejala_rows}

    # wajib_ada = 1 -> premis wajib ada (AND)
    # wajib_ada = 2 -> cukup salah satu premis dalam kelompok ini (OR)
    aturan_map = {}
    for row in detail_rows:
        id_a = row["id_aturan"]
        if id_a not in aturan_map:
            aturan_map[id_a] = {
                "id_aturan": id_a,
                "id_penyakit": row["id_penyakit"],
                "keterangan": row["keterangan"],
                "syarat": [],
                "salah_satu": [],
            }
        if row["wajib_ada"] == 1:
            aturan_map[id_a]["syarat"].append(row["id_gejala"])
        elif row["wajib_ada"] == 2:
            aturan_map[id_a]["salah_satu"].append(row["id_gejala"])

    return penyakit_map, gejala_map, list(aturan_map.values())


def jalankan_forward_chaining(fakta_gejala):
    """
    fakta_gejala: list/set kode gejala aktif di working memory, misal ['G01', 'G02', 'G07']
    """
    working_memory = {kode.strip().upper() for kode in fakta_gejala if kode}
    penyakit_map, gejala_map, daftar_aturan = ambil_basis_pengetahuan()

    jumlah_tanda_dehidrasi = sum(
        1
        for kode in working_memory
        if kode in gejala_map and gejala_map[kode]["is_tanda_dehidrasi"] == 1
    )

    red_flags_terdeteksi = [
        {
            "id_gejala": kode,
            "nama_gejala": gejala_map[kode]["nama_gejala"],
            "catatan": gejala_map[kode]["catatan_pakar"],
        }
        for kode in sorted(working_memory)
        if kode in gejala_map and gejala_map[kode]["is_red_flag"] == 1
    ]

    aturan_cocok = []
    for rule in daftar_aturan:
        syarat = rule["syarat"]
        salah_satu = rule["salah_satu"]

        # aturan tanpa premis sama sekali diabaikan
        if not syarat and not salah_satu:
            continue

        # semua premis wajib (AND) harus ada di working memory
        if not all(g in working_memory for g in syarat):
            continue

        # premis kelompok OR: minimal satu harus ada di working memory
        pemicu_or = [g for g in salah_satu if g in working_memory]
        if salah_satu and not pemicu_or:
            continue

        p_info = penyakit_map.get(rule["id_penyakit"])
        if not p_info:
            continue

        if jumlah_tanda_dehidrasi < (p_info["min_gejala"] or 0):
            continue

        aturan_cocok.append(
            {
                "id_aturan": rule["id_aturan"],
                "id_penyakit": rule["id_penyakit"],
                "nama_penyakit": p_info["nama_penyakit"],
                "prioritas": p_info["prioritas"],
                "syarat_terpenuhi": syarat + pemicu_or,
                "keterangan": rule["keterangan"],
            }
        )

    # Prioritas angka lebih kecil didahulukan (derajat dehidrasi diprioritaskan lebih dulu)
    aturan_cocok.sort(key=lambda item: (item["prioritas"], item["id_aturan"]))

    diagnosis_utama = None
    if aturan_cocok:
        top = aturan_cocok[0]
        p_top = penyakit_map[top["id_penyakit"]]
        diagnosis_utama = {
            "id_penyakit": top["id_penyakit"],
            "nama_penyakit": top["nama_penyakit"],
            "prioritas": top["prioritas"],
            "aturan_pemicu": top["id_aturan"],
            "gejala_pemicu": top["syarat_terpenuhi"],
            "deskripsi": p_top["deskripsi"],
            "solusi": p_top["solusi"],
            "catatan_rujukan": p_top["catatan_rujukan"],
        }

    return {
        "working_memory": sorted(working_memory),
        "jumlah_tanda_dehidrasi": jumlah_tanda_dehidrasi,
        "red_flags": red_flags_terdeteksi,
        "aturan_cocok": aturan_cocok,
        "diagnosis_utama": diagnosis_utama,
    }


if __name__ == "__main__":
    contoh_fakta = ["G01", "G02", "G07", "G08"]
    hasil = jalankan_forward_chaining(contoh_fakta)
    print("Working Memory:", hasil["working_memory"])
    print("Jumlah Tanda Dehidrasi:", hasil["jumlah_tanda_dehidrasi"])
    print("Red Flags:", hasil["red_flags"])
    print("Aturan Cocok:", hasil["aturan_cocok"])
    print("Diagnosis Utama:", hasil["diagnosis_utama"])