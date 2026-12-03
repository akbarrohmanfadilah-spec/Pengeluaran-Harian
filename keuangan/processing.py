import calendar
from datetime import date

from .algoritma import urut_gabung
from .validasi import DataTidakValidError, validasi_bulan, validasi_record

NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
              "Agustus", "September", "Oktober", "November", "Desember"]


def total_pengeluaran(*jumlah):
    # assert: jumlah negatif tidak seharusnya sampai ke tahap perhitungan
    assert all(j >= 0 for j in jumlah), "Jumlah pengeluaran tidak boleh negatif"
    return sum(jumlah)


def format_rupiah(angka):
    return "Rp" + f"{angka:,.0f}".replace(",", ".")


def format_bulan(bulan, singkat=False):
    tahun, nomor = bulan.split("-")
    nama = NAMA_BULAN[int(nomor) - 1]
    return f"{nama[:3] if singkat else nama} {tahun}"


def teks_prediksi(hasil):
    nama = format_bulan(hasil["bulan"])
    if hasil["selesai"]:
        return f"Bulan {nama} sudah berakhir. Total pengeluaran akhirnya {format_rupiah(hasil['total_sekarang'])}."
    return (f"Dengan pola saat ini, bulan {nama} diperkirakan {format_rupiah(hasil['prediksi'])} "
            f"(sudah {format_rupiah(hasil['total_sekarang'])} dalam {hasil['hari_berjalan']} hari, "
            f"rata-rata {format_rupiah(hasil['rata_per_hari'])} per hari, sisa {hasil['sisa_hari']} hari).")


def baris_prediksi(hasil):
    nama = format_bulan(hasil["bulan"])
    if hasil["selesai"]:
        return [f"Prediksi akhir bulan ({nama}):",
                f"  Bulan sudah berakhir, total akhir {format_rupiah(hasil['total_sekarang'])}"]
    return [f"Prediksi akhir bulan ({nama}):",
            f"  Terpakai sejauh ini : {format_rupiah(hasil['total_sekarang'])} "
            f"(hari ke-{hasil['hari_berjalan']} dari {hasil['hari_dalam_bulan']})",
            f"  Rata-rata per hari  : {format_rupiah(hasil['rata_per_hari'])}",
            f"  Perkiraan total     : {format_rupiah(hasil['prediksi'])}"]


class Pengeluaran:

    def __init__(self, tanggal, kategori, keterangan, jumlah):
        self.tanggal = tanggal
        self.kategori = kategori
        self.keterangan = keterangan
        self.jumlah = jumlah

    def ke_baris(self):
        return f"{self.tanggal};{self.kategori};{self.keterangan};{self.jumlah}"

    @classmethod
    def dari_baris(cls, baris):
        bagian = baris.strip().split(";")
        if len(bagian) != 4:
            raise DataTidakValidError(f"Jumlah kolom harus 4, ditemukan {len(bagian)}")
        tanggal, kategori, keterangan, jumlah = bagian
        return cls(**validasi_record(tanggal=tanggal, kategori=kategori, keterangan=keterangan, jumlah=jumlah))

    def __repr__(self):
        return f"Pengeluaran({self.ke_baris()})"


def buat_record(**atribut):
    return Pengeluaran(**validasi_record(**atribut))


class AnalisisPengeluaran:

    def __init__(self, daftar):
        self.daftar = daftar

    def total(self):
        return total_pengeluaran(*[p.jumlah for p in self.daftar])

    def rata_rata_harian(self):
        if not self.daftar:
            return 0
        hari_unik = {p.tanggal for p in self.daftar}
        return self.total() / len(hari_unik)

    def rekap_per_kategori(self):
        rekap = {}
        for p in self.daftar:
            rekap[p.kategori] = rekap.get(p.kategori, 0) + p.jumlah
        return rekap

    def kategori_terboros(self):
        rekap = self.rekap_per_kategori()
        if not rekap:
            return None
        return max(rekap.items(), key=lambda item: item[1])  # lambda sebagai key

    def terbesar(self, n=3):
        return urut_gabung(self.daftar, kunci=lambda p: p.jumlah, menurun=True)[:n]  # Merge Sort buatan sendiri

    def cari(self, **kriteria):
        return list(filter(
            lambda p: all(getattr(p, k, None) == v for k, v in kriteria.items()),
            self.daftar))

    def prediksi_akhir_bulan(self, bulan=None, hari_ini=None):
        if not self.daftar:
            return None
        hari_ini = hari_ini or date.today()
        if bulan is None:
            bulan = max(p.tanggal for p in self.daftar)[:7]
        bulan = validasi_bulan(bulan)  # raise DataTidakValidError jika format salah
        data_bulan = [p for p in self.daftar if p.tanggal.startswith(bulan)]
        if not data_bulan:
            return None

        tahun, nomor = int(bulan[:4]), int(bulan[5:7])
        hari_dalam_bulan = calendar.monthrange(tahun, nomor)[1]
        hari_terakhir_data = max(int(p.tanggal[8:10]) for p in data_bulan)
        selesai = hari_ini > date(tahun, nomor, hari_dalam_bulan)
        if selesai:
            hari_berjalan = hari_dalam_bulan                 # bulan lampau: seluruh hari sudah lewat
        elif hari_ini < date(tahun, nomor, 1):
            hari_berjalan = hari_terakhir_data               # bulan di masa depan: pakai hari terakhir data
        else:
            hari_berjalan = max(hari_ini.day, hari_terakhir_data)

        total = total_pengeluaran(*[p.jumlah for p in data_bulan])
        rata_per_hari = total / hari_berjalan
        return {"bulan": bulan, "total_sekarang": total, "hari_berjalan": hari_berjalan,
                "hari_dalam_bulan": hari_dalam_bulan, "sisa_hari": hari_dalam_bulan - hari_berjalan,
                "rata_per_hari": rata_per_hari,
                "prediksi": total if selesai else round(rata_per_hari * hari_dalam_bulan),
                "selesai": selesai}


def susun_laporan(analisis):
    baris = ["LAPORAN PENGELUARAN HARIAN", "=" * 40]
    baris.append(f"Jumlah catatan       : {len(analisis.daftar)}")
    baris.append(f"Total pengeluaran    : {format_rupiah(analisis.total())}")
    baris.append(f"Rata-rata per hari   : {format_rupiah(analisis.rata_rata_harian())}")
    baris.append("-" * 40)
    baris.append("Rekap per kategori:")
    total = analisis.total() or 1  # hindari pembagian dengan nol
    for kategori, jumlah in urut_gabung(list(analisis.rekap_per_kategori().items()),
                                        kunci=lambda item: item[1], menurun=True):
        baris.append(f"  {kategori:<10}: {format_rupiah(jumlah):>12} ({jumlah / total * 100:.1f}%)")
    terboros = analisis.kategori_terboros()
    if terboros:
        baris.append(f"Kategori terboros    : {terboros[0]} ({format_rupiah(terboros[1])})")
    baris.append("-" * 40)
    baris.append("3 pengeluaran terbesar:")
    for p in analisis.terbesar(n=3):  # keyword argument
        baris.append(f"  {p.tanggal} {p.keterangan:<18} {format_rupiah(p.jumlah):>10}")
    hasil_prediksi = analisis.prediksi_akhir_bulan()
    if hasil_prediksi:
        baris.append("-" * 40)
        baris.extend(baris_prediksi(hasil_prediksi))
    return "\n".join(baris) + "\n"


if __name__ == "__main__":
    # Pengujian lokal (dijalankan: python -m keuangan.processing)
    contoh = [buat_record(tanggal="2026-10-01", kategori="makanan", keterangan="Makan siang", jumlah=20000),
              buat_record(tanggal="2026-10-01", kategori="transport", keterangan="Ojek", jumlah=15000)]
    print(susun_laporan(AnalisisPengeluaran(contoh)))