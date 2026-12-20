"""
CleanWave Laundry - Prototipe Manajemen Stok & Pemantauan Pesanan
Tim Gacor Kang | Digital Problem Framing Mini Project

Jalankan: python src/main.py   (Python 3.10+)
Data disimpan sebagai CSV di folder "data" di samping file ini.
"""

import os
import csv
from datetime import datetime, timedelta


# ============================================================
# KONFIGURASI
# ============================================================

FOLDER_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# Nama tabel dan kolomnya
TABEL = {
    "pengguna": ["id", "nama", "peran", "pin"],
    "barang": ["id", "nama", "satuan", "stok", "stok_minimum"],
    "stok_harian": ["tanggal", "id_karyawan", "id_barang", "jumlah"],
    "peringatan": ["id", "tanggal", "id_barang", "status", "jumlah_beli", "alasan"],
    "pembelian": ["tanggal", "id_peringatan", "id_barang", "jumlah_masuk", "biaya", "id_karyawan"],
    "pesanan": ["id", "pelanggan", "status", "tenggat"],
}

# Data awal. CONTOH SAJA: sesuaikan PIN, satuan, dan stok minimum dengan pemilik.
DATA_AWAL = {
    "pengguna": [
        {"id": "Esa Saputra", "nama": "P001", "peran": "pemilik", "pin": "1234"},
        {"id": "Karyawan", "nama": "K001", "peran": "karyawan", "pin": "1111"},
    ],
    "barang": [
        {"id": "B01", "nama": "Deterjen", "satuan": "liter", "stok": "", "stok_minimum": "5"},
        {"id": "B02", "nama": "Pewangi", "satuan": "liter", "stok": "", "stok_minimum": "5"},
        {"id": "B03", "nama": "Parfum", "satuan": "liter", "stok": "", "stok_minimum": "2"},
        {"id": "B04", "nama": "Plastik", "satuan": "pack", "stok": "", "stok_minimum": "3"},
    ],
}

STATUS_PESANAN = ["Diterima", "Dicuci", "Dikeringkan", "Disetrika", "Selesai"]
BATAS_BERISIKO_JAM = 24   # pesanan belum selesai & tenggat <= 24 jam = BERISIKO
FORMAT_TENGGAT = "%d-%m-%Y %H:%M"


# ============================================================
# PENYIMPANAN DATA
# ============================================================

def path_tabel(nama):
    return os.path.join(FOLDER_DATA, nama + ".csv")


def baca(nama):
    with open(path_tabel(nama), mode="r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def tulis(nama, baris):
    """Menulis ulang satu tabel. Pakai file sementara agar data tidak rusak."""
    sementara = path_tabel(nama) + ".tmp"
    with open(sementara, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=TABEL[nama])
        writer.writeheader()
        writer.writerows(baris)
    os.replace(sementara, path_tabel(nama))


def tambah(nama, baris_baru):
    tulis(nama, baca(nama) + [baris_baru])


def inisialisasi():
    os.makedirs(FOLDER_DATA, exist_ok=True)
    for nama in TABEL:
        if not os.path.exists(path_tabel(nama)):
            tulis(nama, DATA_AWAL.get(nama, []))


# ============================================================
# FUNGSI BANTU
# ============================================================

def header(judul):
    print("\n" + "=" * 60)
    print(f"  {judul}")
    print("=" * 60)


def sekarang():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def input_angka(pesan, boleh_nol=True):
    """Meminta angka sampai valid. Koma desimal (2,5) juga diterima."""
    while True:
        teks = input(pesan).strip().replace(",", ".")
        try:
            angka = float(teks)
        except ValueError:
            angka = -1
        if 0 <= angka < float("inf") and (boleh_nol or angka > 0):
            return angka
        syarat = "tidak boleh negatif" if boleh_nol else "harus lebih dari 0"
        print(f"[ERROR] Jumlah wajib diisi dan {syarat}.")


def input_wajib(pesan):
    while True:
        teks = input(pesan).strip()
        if teks:
            return teks
        print("[ERROR] Tidak boleh kosong.")


def cari(baris, id_dicari):
    for data in baris:
        if data["id"].upper() == id_dicari.upper():
            return data
    return None


def nomor_baru(baris, awalan):
    return f"{awalan}{len(baris) + 1:03d}"


# ============================================================
# FITUR STOK
# ============================================================

def status_stok(barang):
    if barang["stok"] == "":
        return "Belum dicatat"
    if float(barang["stok"]) <= float(barang["stok_minimum"]):
        return "Menipis"
    return "Aman"


def perbarui_peringatan(barang):
    """Buat peringatan jika menipis, tutup peringatan jika sudah aman."""
    daftar = baca("peringatan")
    aktif = [p for p in daftar
             if p["id_barang"] == barang["id"] and p["status"] != "Selesai"]

    if status_stok(barang) == "Menipis":
        if not aktif:
            daftar.append({"id": nomor_baru(daftar, "PR"), "tanggal": sekarang(),
                           "id_barang": barang["id"], "status": "Menunggu",
                           "jumlah_beli": "", "alasan": ""})
            print(f"[PERINGATAN] {barang['nama']} menipis! Menunggu keputusan pemilik.")
    else:
        # Pembelian yang sudah disetujui tetap terbuka sampai barangnya dicatat
        for p in aktif:
            if p["status"] in ("Menunggu", "Ditunda"):
                p["status"] = "Selesai"

    tulis("peringatan", daftar)


def catat_stok(user):
    header("CATAT STOK FISIK HARIAN")
    daftar = baca("barang")

    # Isi semua barang dulu, baru disimpan sekaligus
    for barang in daftar:
        jumlah = input_angka(f"{barang['nama']} ({barang['satuan']}): ")
        barang["stok"] = f"{jumlah:g}"

    waktu = sekarang()
    for barang in daftar:
        tambah("stok_harian", {"tanggal": waktu, "id_karyawan": user["id"],
                               "id_barang": barang["id"], "jumlah": barang["stok"]})
    tulis("barang", daftar)
    print("\n[OK] Stok berhasil dicatat.")

    for barang in daftar:
        perbarui_peringatan(barang)


def lihat_stok(user):
    header("STATUS STOK")
    print(f"{'ID':<5}{'Barang':<12}{'Stok':>8} {'Min':>6}  {'Satuan':<8}Status")
    print("-" * 60)
    for b in baca("barang"):
        stok = b["stok"] or "-"
        print(f"{b['id']:<5}{b['nama']:<12}{stok:>8} {b['stok_minimum']:>6}  "
              f"{b['satuan']:<8}{status_stok(b)}")

    hari_ini = sekarang()[:10]
    if not any(r["tanggal"].startswith(hari_ini) for r in baca("stok_harian")):
        print("\n[INFO] Stok hari ini belum dicatat.")


def tampilkan_peringatan(daftar):
    barang = baca("barang")
    for p in daftar:
        b = cari(barang, p["id_barang"])
        keterangan = ""
        if p["status"] == "Disetujui":
            keterangan = f"- beli {p['jumlah_beli']} {b['satuan']}"
        elif p["status"] == "Ditunda":
            keterangan = f"- alasan: {p['alasan']}"
        print(f"{p['id']}  {b['nama']:<10} sisa {b['stok']} {b['satuan']:<6} "
              f"[{p['status']}] {keterangan}")


def putuskan_pembelian(user):
    header("KEPUTUSAN PEMBELIAN (PEMILIK)")
    daftar = baca("peringatan")
    terbuka = [p for p in daftar if p["status"] in ("Menunggu", "Ditunda")]
    if not terbuka:
        print("[INFO] Tidak ada peringatan yang perlu diputuskan.")
        return

    tampilkan_peringatan(terbuka)
    pilihan = cari(terbuka, input("\nID peringatan (Enter = batal): ").strip())
    if not pilihan:
        print("[INFO] Dibatalkan / ID tidak ditemukan.")
        return

    keputusan = input("1. Setuju beli   2. Tunda : ").strip()
    if keputusan == "1":
        jumlah = input_angka("Jumlah beli: ", boleh_nol=False)
        pilihan.update(status="Disetujui", jumlah_beli=f"{jumlah:g}", alasan="")
    elif keputusan == "2":
        pilihan.update(status="Ditunda", alasan=input_wajib("Alasan tunda: "))
    else:
        print("[ERROR] Keputusan belum dipilih.")
        return

    tulis("peringatan", daftar)
    print("[OK] Keputusan disimpan.")


def catat_barang_masuk(user):
    header("BARANG MASUK (CEK DENGAN NOTA)")
    daftar = baca("peringatan")
    disetujui = [p for p in daftar if p["status"] == "Disetujui"]
    if not disetujui:
        print("[INFO] Belum ada pembelian yang disetujui.")
        return

    tampilkan_peringatan(disetujui)
    pilihan = cari(disetujui, input("\nID peringatan (Enter = batal): ").strip())
    if not pilihan:
        print("[INFO] Dibatalkan / ID tidak ditemukan.")
        return

    jumlah = input_angka("Jumlah masuk sesuai nota: ", boleh_nol=False)
    biaya = input_angka("Total biaya (Rp, tanpa titik): ", boleh_nol=False)

    semua_barang = baca("barang")
    barang = cari(semua_barang, pilihan["id_barang"])
    barang["stok"] = f"{float(barang['stok']) + jumlah:g}"
    pilihan["status"] = "Selesai"

    tambah("pembelian", {"tanggal": sekarang(), "id_peringatan": pilihan["id"],
                         "id_barang": barang["id"], "jumlah_masuk": f"{jumlah:g}",
                         "biaya": f"{biaya:.0f}", "id_karyawan": user["id"]})
    tulis("barang", semua_barang)
    tulis("peringatan", daftar)
    print(f"[OK] Stok {barang['nama']} sekarang {barang['stok']} {barang['satuan']}.")
    perbarui_peringatan(barang)   # jika masih menipis, buat peringatan baru


def riwayat_pengeluaran(user):
    header("RIWAYAT PENGELUARAN BAHAN")
    data = baca("pembelian")
    if not data:
        print("[INFO] Belum ada pembelian.")
        return

    barang = baca("barang")
    total = 0
    for row in data:
        b = cari(barang, row["id_barang"])
        biaya = float(row["biaya"])
        total += biaya
        print(f"{row['tanggal'][:10]}  {b['nama']:<10} "
              f"{row['jumlah_masuk']:>6} {b['satuan']:<6} Rp{biaya:>12,.0f}")
    print("-" * 60)
    print(f"Total pengeluaran: Rp {total:,.0f}")


# ============================================================
# FITUR PESANAN
# ============================================================

def penanda(pesanan):
    if pesanan["status"] == "Selesai":
        return ""
    sisa = datetime.strptime(pesanan["tenggat"], FORMAT_TENGGAT) - datetime.now()
    if sisa < timedelta(0):
        return "!! TERLAMBAT"
    if sisa <= timedelta(hours=BATAS_BERISIKO_JAM):
        return "! BERISIKO"
    return ""


def tambah_pesanan(user):
    header("TAMBAH PESANAN")
    daftar = baca("pesanan")
    pelanggan = input_wajib("Nama / nomor nota pelanggan: ")
    while True:
        teks = input("Tenggat (HH-BB-TTTT JJ:MM, mis. 20-12-2026 17:00): ").strip()
        try:
            tenggat = datetime.strptime(teks, FORMAT_TENGGAT)
        except ValueError:
            print("[ERROR] Format tanggal salah.")
            continue
        if tenggat > datetime.now():
            break
        print("[ERROR] Tenggat harus setelah waktu sekarang.")

    id_baru = nomor_baru(daftar, "PS")
    tambah("pesanan", {"id": id_baru, "pelanggan": pelanggan,
                       "status": STATUS_PESANAN[0],
                       "tenggat": tenggat.strftime(FORMAT_TENGGAT)})
    print(f"[OK] Pesanan {id_baru} disimpan.")


def lihat_pesanan(user):
    header("DAFTAR PESANAN BELUM SELESAI")
    aktif = [p for p in baca("pesanan") if p["status"] != "Selesai"]
    if not aktif:
        print("[INFO] Tidak ada pesanan aktif.")
        return

    # Tenggat paling dekat ditampilkan paling atas
    aktif.sort(key=lambda p: datetime.strptime(p["tenggat"], FORMAT_TENGGAT))
    for p in aktif:
        print(f"{p['id']}  {p['pelanggan']:<15} {p['status']:<12} "
              f"{p['tenggat']}  {penanda(p)}")


def ubah_status(user):
    lihat_pesanan(user)
    daftar = baca("pesanan")
    pesanan = cari(daftar, input("\nID pesanan (Enter = batal): ").strip())
    if not pesanan:
        print("[INFO] Dibatalkan / ID tidak ditemukan.")
        return

    for nomor, status in enumerate(STATUS_PESANAN, 1):
        print(f"  {nomor}. {status}")
    pilihan = input("Status baru: ").strip()
    if pilihan not in [str(n) for n in range(1, len(STATUS_PESANAN) + 1)]:
        print("[ERROR] Pilihan tidak valid.")
        return

    pesanan["status"] = STATUS_PESANAN[int(pilihan) - 1]
    tulis("pesanan", daftar)
    print("[OK] Status diperbarui.")


# ============================================================
# LOGIN & MENU
# ============================================================

# (label, fungsi, peran yang boleh mengakses)
MENU = [
    ("Catat stok harian", catat_stok, ("karyawan", "pemilik")),
    ("Lihat status stok", lihat_stok, ("karyawan", "pemilik")),
    ("Keputusan pembelian", putuskan_pembelian, ("pemilik",)),
    ("Catat barang masuk", catat_barang_masuk, ("karyawan", "pemilik")),
    ("Riwayat pengeluaran bahan", riwayat_pengeluaran, ("pemilik",)),
    ("Tambah pesanan", tambah_pesanan, ("karyawan", "pemilik")),
    ("Lihat pesanan & keterlambatan", lihat_pesanan, ("karyawan", "pemilik")),
    ("Ubah status pesanan", ubah_status, ("karyawan", "pemilik")),
]


def login():
    header("CLEANWAVE LAUNDRY - LOGIN")
    while True:
        id_user = input("ID pengguna (0 = keluar program): ").strip()
        if id_user == "0":
            return None
        pin = input("PIN: ").strip()
        user = cari(baca("pengguna"), id_user)
        if user and user["pin"] == pin:
            return user
        print("[ERROR] ID atau PIN salah.")


def menu_pengguna(user):
    menu = [m for m in MENU if user["peran"] in m[2]]
    while True:
        header(f"MENU - {user['nama']} ({user['peran']})")

        if user["peran"] == "pemilik":
            menunggu = sum(p["status"] == "Menunggu" for p in baca("peringatan"))
            if menunggu:
                print(f"  >> {menunggu} peringatan stok menunggu keputusan Anda")
        terlambat = sum(penanda(p) != "" for p in baca("pesanan"))
        if terlambat:
            print(f"  >> {terlambat} pesanan terlambat / berisiko")

        for nomor, (label, _, _) in enumerate(menu, 1):
            print(f"  {nomor}. {label}")
        print("  0. Logout")

        pilihan = input("Pilih menu: ").strip()
        if pilihan == "0":
            return
        if pilihan in [str(n) for n in range(1, len(menu) + 1)]:
            menu[int(pilihan) - 1][1](user)
        else:
            print("[ERROR] Pilihan tidak valid!")
        input("\nTekan Enter untuk melanjutkan...")


def main():
    inisialisasi()
    try:
        while True:
            user = login()
            if user is None:
                break
            menu_pengguna(user)
    except (KeyboardInterrupt, EOFError):
        print()
    print("Terima kasih! Sampai jumpa.")


if __name__ == "__main__":
    main()