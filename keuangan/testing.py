import os
import random
import tempfile
import unittest
from datetime import date

from .algoritma import (cari_biner_rentang, cari_kata, cari_linear, urut_gabung,
                        urut_gelembung, urutkan)
from .fileio import (baca_data, baca_data_dengan_laporan, baca_teks, buat_file_data, tambah_data, tulis_laporan)
from .processing import AnalisisPengeluaran, buat_record, total_pengeluaran
from .validasi import DataTidakValidError, validasi_jumlah, validasi_record


class TestKeuangan(unittest.TestCase):
    def setUp(self):
        # Folder sementara agar pengujian tidak menyentuh data asli
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "data.txt")

    def tearDown(self):
        self.folder.cleanup()

    def test_total_pengeluaran_args(self):
        self.assertEqual(total_pengeluaran(10000, 5000, 2500), 17500)

    def test_jumlah_negatif_memunculkan_error(self):
        with self.assertRaises(DataTidakValidError):
            validasi_jumlah(-1)

    def test_field_kosong_memunculkan_error(self):
        with self.assertRaises(DataTidakValidError):
            validasi_record(tanggal="2026-10-01", kategori="", keterangan="x", jumlah=1)

    def test_buat_file_mode_x_tidak_menimpa(self):
        self.assertTrue(buat_file_data(self.path, "2026-10-01;Makanan;Nasi;10000\n"))
        self.assertFalse(buat_file_data(self.path, "ISI BARU\n"))  # sudah ada
        self.assertEqual(len(baca_data(self.path)), 1)             # isi lama aman

    def test_tambah_data_mode_a(self):
        buat_file_data(self.path, "2026-10-01;Makanan;Nasi;10000\n")
        tambah_data(self.path, buat_record(tanggal="2026-10-02", kategori="Transport",
                                           keterangan="Bus", jumlah=5000))
        self.assertEqual(len(baca_data(self.path)), 2)

    def test_baris_rusak_dilewati(self):
        buat_file_data(self.path, "2026-10-01;Makanan;Nasi;10000\n"
                                  "2026-10-02;Makanan;Soto;abc\n"
                                  "baris asal-asalan\n"
                                  "2026-10-03;Hiburan;Film;40000\n")
        self.assertEqual(len(baca_data(self.path)), 2)

    def test_file_tidak_ada_tidak_crash(self):
        self.assertEqual(baca_data(os.path.join(self.folder.name, "tidak_ada.txt")), [])

    def test_rekap_dan_kategori_terboros(self):
        daftar = [buat_record(tanggal="2026-10-01", kategori="Makanan", keterangan="a", jumlah=20000),
                  buat_record(tanggal="2026-10-01", kategori="Makanan", keterangan="b", jumlah=10000),
                  buat_record(tanggal="2026-10-02", kategori="Hiburan", keterangan="c", jumlah=25000)]
        analisis = AnalisisPengeluaran(daftar)
        self.assertEqual(analisis.rekap_per_kategori(), {"Makanan": 30000, "Hiburan": 25000})
        self.assertEqual(analisis.kategori_terboros(), ("Makanan", 30000))

    def test_cari_dengan_kwargs(self):
        daftar = [buat_record(tanggal="2026-10-01", kategori="Makanan", keterangan="a", jumlah=1),
                  buat_record(tanggal="2026-10-02", kategori="Hiburan", keterangan="b", jumlah=2)]
        hasil = AnalisisPengeluaran(daftar).cari(kategori="Hiburan")
        self.assertEqual([p.keterangan for p in hasil], ["b"])

    def test_tulis_laporan_mode_w(self):
        tulis_laporan(self.path, "versi 1\n")
        tulis_laporan(self.path, "versi 2\n")   # harus menggantikan isi lama
        self.assertEqual(baca_teks(self.path), "versi 2\n")

    def _analisis_november(self):
        return AnalisisPengeluaran([
            buat_record(tanggal="2026-11-02", kategori="Makanan", keterangan="a", jumlah=60000),
            buat_record(tanggal="2026-11-05", kategori="Transport", keterangan="b", jumlah=40000)])

    def test_prediksi_pertengahan_bulan(self):
        # hari ke-10 dari 30: rata-rata Rp10.000 per hari, perkiraan 10.000 x 30 = Rp300.000
        hasil = self._analisis_november().prediksi_akhir_bulan(bulan="2026-11", hari_ini=date(2026, 11, 10))
        self.assertEqual(hasil["prediksi"], 300000)
        self.assertEqual(hasil["sisa_hari"], 20)
        self.assertFalse(hasil["selesai"])

    def test_prediksi_bulan_sudah_selesai(self):
        hasil = self._analisis_november().prediksi_akhir_bulan(hari_ini=date(2026, 12, 5))
        self.assertTrue(hasil["selesai"])
        self.assertEqual(hasil["prediksi"], 100000)   # bulan lampau: hasil akhir = total sebenarnya

    def test_prediksi_tanpa_data(self):
        self.assertIsNone(AnalisisPengeluaran([]).prediksi_akhir_bulan())

    def test_prediksi_format_bulan_salah(self):
        with self.assertRaises(DataTidakValidError):
            self._analisis_november().prediksi_akhir_bulan(bulan="November 2026")


    DATA_ALGO = [("Kopi", 18000), ("Bensin", 40000), ("Alat tulis", 35000), ("Nasi", 15000), ("Teh", 18000)]

    def test_urut_gabung_naik_dan_turun(self):
        naik = urut_gabung(self.DATA_ALGO, kunci=lambda x: x[1])
        self.assertEqual([x[1] for x in naik], [15000, 18000, 18000, 35000, 40000])
        turun = urut_gabung(self.DATA_ALGO, kunci=lambda x: x[1], menurun=True)
        self.assertEqual([x[1] for x in turun], [40000, 35000, 18000, 18000, 15000])

    def test_urut_gabung_stabil(self):
        # Kopi dan Teh sama-sama 18000: urutan awal (Kopi lebih dulu) harus dipertahankan
        naik = urut_gabung(self.DATA_ALGO, kunci=lambda x: x[1])
        self.assertEqual([x[0] for x in naik if x[1] == 18000], ["Kopi", "Teh"])

    def test_gelembung_dan_gabung_hasilnya_sama(self):
        acak = random.Random(1)
        data = [acak.randint(1, 500) for _ in range(200)]
        self.assertEqual(urut_gelembung(data), urut_gabung(data))
        self.assertEqual(urut_gabung(data), sorted(data))   # cocok dengan pengurutan bawaan Python
        self.assertEqual(urut_gabung([]), [])                # kasus data kosong

    def test_urutkan_algoritma_tidak_dikenal(self):
        with self.assertRaises(ValueError):
            urutkan([3, 1, 2], kunci=lambda x: x, algoritma="Sort Ajaib")

    def test_cari_linear_beberapa_kolom(self):
        hasil_nama = cari_linear(self.DATA_ALGO, "KOP", lambda x: x[0])   # tidak peduli huruf besar/kecil
        self.assertEqual([x[0] for x in hasil_nama], ["Kopi"])
        hasil_semua = cari_linear(self.DATA_ALGO, "18000", lambda x: x[0], lambda x: x[1])  # *args: dua kolom
        self.assertEqual([x[0] for x in hasil_semua], ["Kopi", "Teh"])

    def test_cari_biner_rentang(self):
        terurut = urut_gabung(self.DATA_ALGO, kunci=lambda x: x[1])
        hasil = cari_biner_rentang(terurut, 18000, lambda x: x[1])
        self.assertEqual(sorted(x[0] for x in hasil), ["Kopi", "Teh"])
        self.assertEqual(cari_biner_rentang(terurut, 99999, lambda x: x[1]), [])   # tidak ditemukan

    def test_cari_kata_memilih_metode(self):
        _, metode_linear = cari_kata(self.DATA_ALGO, "ko", lambda x: x[0])
        hasil, metode_biner = cari_kata(self.DATA_ALGO, "Teh", kunci_biner=lambda x: x[0])
        self.assertEqual(metode_linear, "Linear Search")
        self.assertEqual(metode_biner, "Binary Search")
        self.assertEqual(hasil, [("Teh", 18000)])

    def test_baca_data_dengan_laporan_mengumpulkan_pesan(self):
        buat_file_data(self.path, "2026-10-01;Makanan;Nasi;10000\nrusak\n2026-10-02;Makanan;Soto;abc\n")
        daftar, pesan = baca_data_dengan_laporan(self.path)
        self.assertEqual(len(daftar), 1)
        self.assertEqual(len(pesan), 2)                      # dua baris rusak dilaporkan
        _, pesan_hilang = baca_data_dengan_laporan(os.path.join(self.folder.name, "tidak_ada.txt"))
        self.assertIn("belum ada", pesan_hilang[0])          # file hilang dilaporkan, bukan crash


def jalankan_pengujian():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestKeuangan)
    return unittest.TextTestRunner(verbosity=2).run(suite)


if __name__ == "__main__":
    # Jalankan: python -m keuangan.testing
    jalankan_pengujian()