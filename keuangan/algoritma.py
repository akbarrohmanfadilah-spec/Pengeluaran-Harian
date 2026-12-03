import random
import time

# PENGURUTAN
def urut_gelembung(data, kunci=lambda x: x, menurun=False):
    hasil = list(data)                       # salinan: data asli tidak diubah
    n = len(hasil)
    for i in range(n - 1):                   # setiap putaran menempatkan satu elemen di posisi akhir
        for j in range(n - 1 - i):
            a, b = kunci(hasil[j]), kunci(hasil[j + 1])
            salah_urut = (a < b) if menurun else (a > b)
            if salah_urut:
                hasil[j], hasil[j + 1] = hasil[j + 1], hasil[j]
    return hasil


def _gabung(kiri, kanan, kunci, menurun):
    hasil, i, j = [], 0, 0
    while i < len(kiri) and j < len(kanan):
        a, b = kunci(kiri[i]), kunci(kanan[j])
        # '<=' / '>=' (bukan '<' / '>') membuat elemen sama tetap berurutan seperti aslinya (stabil)
        ambil_kiri = (a >= b) if menurun else (a <= b)
        if ambil_kiri:
            hasil.append(kiri[i])
            i += 1
        else:
            hasil.append(kanan[j])
            j += 1
    hasil.extend(kiri[i:])                   # sisa salah satu list (sudah terurut)
    hasil.extend(kanan[j:])
    return hasil


def urut_gabung(data, kunci=lambda x: x, menurun=False):
    if len(data) <= 1:                       # kasus dasar rekursi
        return list(data)
    tengah = len(data) // 2
    kiri = urut_gabung(data[:tengah], kunci, menurun)
    kanan = urut_gabung(data[tengah:], kunci, menurun)
    return _gabung(kiri, kanan, kunci, menurun)


# Daftar algoritma yang dapat dipilih pengguna di antarmuka
ALGORITMA_URUT = {"Merge Sort": urut_gabung, "Bubble Sort": urut_gelembung}


def urutkan(data, kunci, menurun=False, algoritma="Merge Sort"):
    if algoritma not in ALGORITMA_URUT:
        raise ValueError(f"Algoritma pengurutan tidak dikenal: {algoritma!r}")
    mulai = time.perf_counter()
    hasil = ALGORITMA_URUT[algoritma](data, kunci=kunci, menurun=menurun)
    return hasil, (time.perf_counter() - mulai) * 1000


# PENCARIAN
def cari_linear(data, kata, *kunci_kolom):
    kata = kata.strip().lower()
    hasil = []
    for item in data:
        if any(kata in str(kunci(item)).lower() for kunci in kunci_kolom):
            hasil.append(item)
    return hasil


def _batas_bawah(data, nilai, kunci):
    kiri, kanan = 0, len(data)
    while kiri < kanan:
        tengah = (kiri + kanan) // 2
        if kunci(data[tengah]) < nilai:
            kiri = tengah + 1
        else:
            kanan = tengah
    return kiri


def _batas_atas(data, nilai, kunci):
    kiri, kanan = 0, len(data)
    while kiri < kanan:
        tengah = (kiri + kanan) // 2
        if kunci(data[tengah]) <= nilai:
            kiri = tengah + 1
        else:
            kanan = tengah
    return kiri


def cari_biner_rentang(data_terurut, nilai, kunci):
    return data_terurut[_batas_bawah(data_terurut, nilai, kunci):_batas_atas(data_terurut, nilai, kunci)]


def cari_kata(data, kata, *kunci_kolom, kunci_biner=None):
    kata = kata.strip()
    if not kata:
        return list(data), "-"
    if kunci_biner is not None:
        terurut = urut_gabung(data, kunci=kunci_biner)
        return cari_biner_rentang(terurut, kata, kunci_biner), "Binary Search"
    return cari_linear(data, kata, *kunci_kolom), "Linear Search"


# PERBANDINGAN KECEPATAN (bukti optimasi)
def bandingkan_algoritma(jumlah=1500, benih=7):
    acak = random.Random(benih)
    data = [acak.randint(1, 1_000_000) for _ in range(jumlah)]
    hasil = []
    for nama in ALGORITMA_URUT:
        urutan, durasi = urutkan(data, kunci=lambda x: x, algoritma=nama)
        assert urutan == sorted(data), f"{nama} menghasilkan urutan yang salah"
        hasil.append((nama, durasi))
    return hasil


if __name__ == "__main__":
    # Pengujian lokal (dijalankan: python keuangan/algoritma.py)
    contoh = [("Kopi", 18000), ("Bensin", 40000), ("Alat tulis", 35000), ("Nasi", 15000)]
    print("Merge Sort naik  :", urut_gabung(contoh, kunci=lambda x: x[1]))
    print("Bubble Sort turun:", urut_gelembung(contoh, kunci=lambda x: x[1], menurun=True))
    print("Linear Search 'n':", cari_linear(contoh, "n", lambda x: x[0]))
    terurut = urut_gabung(contoh, kunci=lambda x: x[1])
    print("Binary Search 35000:", cari_biner_rentang(terurut, 35000, lambda x: x[1]))
    print(f"\nPerbandingan kecepatan (1500 data acak):")
    for nama, ms in bandingkan_algoritma():
        print(f"  {nama:<12}: {ms:8.2f} ms")