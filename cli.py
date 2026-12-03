from datetime import date
from keuangan.fileio import baca_data, baca_teks, tambah_data, tulis_laporan
from keuangan.konfigurasi import PATH_DATA, PATH_LAPORAN, siapkan_file
from keuangan.processing import (AnalisisPengeluaran, buat_record, format_rupiah, susun_laporan, teks_prediksi)
from keuangan.testing import jalankan_pengujian
from keuangan.validasi import DataTidakValidError


def menu_tambah(): 
    tanggal = input("Tanggal (YYYY-MM-DD, kosong = hari ini): ").strip() or date.today().isoformat()
    kategori = input("Kategori   : ")
    keterangan = input("Keterangan : ")
    jumlah = input("Jumlah (Rp): ")
    try:
        catatan = buat_record(tanggal=tanggal, kategori=kategori, keterangan=keterangan, jumlah=jumlah)
    except DataTidakValidError as err:
        print("Data ditolak:", err)
        return
    tambah_data(PATH_DATA, catatan)
    print("Tersimpan:", catatan)


def menu_tampilkan():
    daftar = sorted(baca_data(PATH_DATA), key=lambda p: p.tanggal)
    for nomor, p in enumerate(daftar, start=1):
        print(f"{nomor:>2}. {p.tanggal} {p.kategori:<10} {p.keterangan:<18} {format_rupiah(p.jumlah):>10}")
    print(f"Total {len(daftar)} catatan.")


def menu_cari():
    kategori = input("Kategori yang dicari: ").strip().title()
    for p in AnalisisPengeluaran(baca_data(PATH_DATA)).cari(kategori=kategori):
        print(f"  {p.tanggal} {p.keterangan:<18} {format_rupiah(p.jumlah):>10}")


def menu_laporan():
    teks = susun_laporan(AnalisisPengeluaran(baca_data(PATH_DATA)))
    tulis_laporan(PATH_LAPORAN, teks)
    print(baca_teks(PATH_LAPORAN))


def menu_prediksi():
    hasil = AnalisisPengeluaran(baca_data(PATH_DATA)).prediksi_akhir_bulan()
    print(teks_prediksi(hasil) if hasil else "Belum ada data untuk diprediksi.")


def main():
    siapkan_file()
    pilihan = {"1": menu_tambah, "2": menu_tampilkan, "3": menu_cari, "4": menu_laporan, "5": jalankan_pengujian, "6": menu_prediksi}
    while True:
        print("\n=== PENCATAT PENGELUARAN HARIAN ===")
        print("1. Tambah pengeluaran\n2. Tampilkan semua data\n3. Cari berdasarkan kategori")
        print("4. Buat laporan\n5. Jalankan pengujian\n6. Prediksi akhir bulan\n0. Keluar")
        kode = input("Pilih menu: ").strip()
        if kode == "0":
            print("Sampai jumpa!")
            break
        aksi = pilihan.get(kode)
        if aksi:
            aksi()
        else:
            print("Pilihan tidak dikenal.")


if __name__ == "__main__":
    main()