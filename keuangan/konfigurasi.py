import os

from .fileio import buat_file_data

# Path dibuat dari lokasi folder proyek (induk package) agar program bisa dijalankan dari folder mana pun
FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH_DATA = os.path.join(FOLDER, "data", "pengeluaran.txt")
PATH_LAPORAN = os.path.join(FOLDER, "laporan", "laporan_pengeluaran.txt")

# Data contoh yang ditulis saat file data dibuat pertama kali
DATA_AWAL = (
    "2026-10-01;Makanan;Nasi goreng;15000\n"
    "2026-10-01;Transport;Ojek online;22000\n"
    "2026-10-02;Makanan;Makan siang;20000\n"
    "2026-10-02;Belanja;Alat tulis;35000\n"
    "2026-10-03;Hiburan;Tiket bioskop;50000\n"
    "2026-10-04;Makanan;Kopi;18000\n"
    "2026-10-05;Transport;Bensin;40000\n"
    "2026-10-05;Belanja;Buku catatan;27000\n"
)


def siapkan_file():
    os.makedirs(os.path.dirname(PATH_DATA), exist_ok=True)
    os.makedirs(os.path.dirname(PATH_LAPORAN), exist_ok=True)
    if buat_file_data(PATH_DATA, isi_awal=DATA_AWAL):
        print("File data baru dibuat dengan contoh data.")