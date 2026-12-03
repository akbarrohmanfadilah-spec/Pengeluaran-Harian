"""ui.py - Antarmuka grafis (Tkinter) Pencatat Pengeluaran Harian.

Modul ini hanya mengurus tampilan dan input pengguna. Seluruh logika memakai ulang modul lain:
validasi.py (pengecekan data), processing.py (class dan analisis), fileio.py (baca/tulis file),
dan algoritma.py (pengurutan serta pencarian buatan sendiri).
Jalankan aplikasi lewat: python main.py
"""
import re
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from . import algoritma
from .fileio import baca_data_dengan_laporan, baca_teks, tambah_data, tulis_laporan
from .konfigurasi import PATH_DATA, PATH_LAPORAN, siapkan_file
from .processing import (AnalisisPengeluaran, buat_record, format_bulan, format_rupiah,
                         susun_laporan, teks_prediksi)
from .validasi import DataTidakValidError

# ---------- Tema warna dan font ----------
BG = "#F4F6FA"        # latar jendela
CARD = "#FFFFFF"      # latar kartu
NAVY = "#1F3A5F"      # warna utama
ACCENT = "#2F6FDE"    # warna tombol utama
TEXT = "#1B2430"
MUTED = "#6B7685"
STRIPE = "#F3F6FB"    # warna baris selang-seling tabel
WARNA_BAR = ["#2F6FDE", "#16A085", "#E67E22", "#8E44AD", "#C0392B", "#7F8C8D"]
FONT = ("Segoe UI", 10)
FONT_KECIL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 10, "bold")

KATEGORI_DEFAULT = ["Makanan", "Transport", "Belanja", "Hiburan", "Lainnya"]
JUDUL_KOLOM = {"tanggal": "Tanggal", "kategori": "Kategori",
               "keterangan": "Keterangan", "jumlah": "Jumlah"}

# Fungsi pengambil nilai kolom dari item (indeks_asli, Pengeluaran) untuk PENGURUTAN
KUNCI_URUT = {"tanggal": lambda ip: ip[1].tanggal,
              "kategori": lambda ip: ip[1].kategori.lower(),
              "keterangan": lambda ip: ip[1].keterangan.lower(),
              "jumlah": lambda ip: ip[1].jumlah}
# Fungsi pengambil nilai kolom untuk PENCARIAN (huruf besar/kecil diurus oleh algoritma.cari_linear)
KUNCI_CARI = {"Tanggal": lambda ip: ip[1].tanggal, "Kategori": lambda ip: ip[1].kategori,
              "Keterangan": lambda ip: ip[1].keterangan, "Jumlah": lambda ip: ip[1].jumlah}
KOLOM_CARI = ["Semua kolom"] + list(KUNCI_CARI)
POLA_TANGGAL = re.compile(r"\d{4}-\d{2}-\d{2}")   # tanggal lengkap -> dicari dengan Binary Search


class AplikasiKeuangan(tk.Tk):
    """Jendela utama aplikasi."""

    def __init__(self):
        super().__init__()
        self.title("Pencatat Pengeluaran Harian")
        self.geometry("1180x840")
        self.minsize(1000, 700)
        self.configure(bg=BG)

        self.daftar = []                   # seluruh catatan yang dibaca dari file
        self.urut_kolom = "tanggal"        # kolom yang sedang dipakai mengurutkan
        self.urut_menurun = False
        self.metode_cari = "-"             # metode pencarian terakhir (Linear / Binary Search)
        self.durasi_urut = 0.0             # lama pengurutan terakhir (milidetik)
        self.peringatan = []               # pesan peringatan saat membaca file data

        self._buat_gaya()
        self._buat_tampilan()
        self._buat_menu()
        self.muat_data(tampilkan_peringatan=True)

    # ------------------------------------------------------------------
    # Tampilan
    # ------------------------------------------------------------------
    def _buat_gaya(self):
        """Mengatur tema ttk agar tampilan konsisten."""
        gaya = ttk.Style(self)
        gaya.theme_use("clam")
        gaya.configure(".", font=FONT, background=BG, foreground=TEXT)
        gaya.configure("TLabel", background=BG)
        gaya.configure("Card.TFrame", background=CARD)
        gaya.configure("Card.TLabel", background=CARD)
        gaya.configure("Judul.TLabel", font=("Segoe UI", 18, "bold"), foreground=NAVY)
        gaya.configure("Sub.TLabel", foreground=MUTED)
        gaya.configure("Seksi.TLabel", font=("Segoe UI", 11, "bold"), foreground=NAVY, background=CARD)
        gaya.configure("Ket.TLabel", font=FONT_KECIL, foreground=MUTED, background=CARD)
        gaya.configure("Angka.TLabel", font=("Segoe UI", 16, "bold"), foreground=NAVY, background=CARD)
        gaya.configure("Sorot.TFrame", background="#E8F0FE")
        gaya.configure("SorotKet.TLabel", font=FONT_KECIL, foreground=MUTED, background="#E8F0FE")
        gaya.configure("SorotAngka.TLabel", font=("Segoe UI", 16, "bold"), foreground=ACCENT, background="#E8F0FE")
        gaya.configure("TButton", padding=(10, 6))
        gaya.configure("Accent.TButton", background=ACCENT, foreground="white", padding=(10, 8),
                       font=FONT_BOLD)
        gaya.map("Accent.TButton", background=[("active", "#2559B5")])
        gaya.configure("Treeview", rowheight=27, background=CARD, fieldbackground=CARD, borderwidth=0)
        gaya.configure("Treeview.Heading", font=FONT_BOLD, background=NAVY, foreground="white",
                       padding=(6, 6))
        gaya.map("Treeview.Heading", background=[("active", "#2D4F7E")])
        gaya.map("Treeview", background=[("selected", "#CFE0FA")], foreground=[("selected", TEXT)])

    def _buat_tampilan(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        # Header
        header = ttk.Frame(self, padding=(20, 14, 20, 6))
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Label(header, text="Pencatat Pengeluaran Harian", style="Judul.TLabel").pack(anchor="w")
        ttk.Label(header, text="Catat, cari, dan analisis pengeluaran Anda", style="Sub.TLabel").pack(anchor="w")

        self._buat_form()
        self._buat_panel_utama()

        # Status bar
        self.var_status = tk.StringVar(value="Siap.")
        ttk.Label(self, textvariable=self.var_status, style="Sub.TLabel",
                  padding=(20, 4)).grid(row=2, column=0, columnspan=2, sticky="ew")

    def _buat_form(self):
        """Kartu form di sisi kiri untuk menambah pengeluaran."""
        kartu = ttk.Frame(self, style="Card.TFrame", padding=18)
        kartu.grid(row=1, column=0, sticky="ns", padx=(20, 10), pady=10)
        ttk.Label(kartu, text="Tambah Pengeluaran", style="Seksi.TLabel").pack(anchor="w", pady=(0, 10))

        self.var_tanggal = tk.StringVar(value=date.today().isoformat())
        self.var_kategori = tk.StringVar()
        self.var_ket = tk.StringVar()
        self.var_jumlah = tk.StringVar()

        def baris(teks, widget):
            ttk.Label(kartu, text=teks, style="Ket.TLabel").pack(anchor="w", pady=(8, 2))
            widget.pack(fill="x")
            return widget

        self.ent_tanggal = baris("Tanggal (YYYY-MM-DD)", ttk.Entry(kartu, textvariable=self.var_tanggal, width=28))
        self.cmb_kategori = baris("Kategori", ttk.Combobox(kartu, textvariable=self.var_kategori, width=26))
        baris("Keterangan", ttk.Entry(kartu, textvariable=self.var_ket))
        self.ent_jumlah = baris("Jumlah (Rp)", ttk.Entry(kartu, textvariable=self.var_jumlah))
        self.ent_jumlah.bind("<Return>", lambda _e: self.simpan())

        ttk.Label(kartu, text="Contoh jumlah: 15000 atau 15.000", style="Ket.TLabel").pack(anchor="w", pady=(4, 12))
        ttk.Button(kartu, text="Simpan", style="Accent.TButton", command=self.simpan).pack(fill="x")
        ttk.Button(kartu, text="Bersihkan Form", command=self.bersihkan).pack(fill="x", pady=(8, 0))

    def _buat_panel_utama(self):
        """Panel kanan: toolbar, tabel, kartu ringkasan, dan grafik."""
        panel = ttk.Frame(self)
        panel.grid(row=1, column=1, sticky="nsew", padx=(0, 20), pady=10)
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(2, weight=1)

        # --- Toolbar baris 1: filter kategori dan pencarian kata kunci ---
        bar = ttk.Frame(panel)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        ttk.Label(bar, text="Kategori").pack(side="left")
        self.var_filter = tk.StringVar(value="Semua")
        self.cmb_filter = ttk.Combobox(bar, textvariable=self.var_filter, state="readonly", width=12)
        self.cmb_filter.pack(side="left", padx=(6, 12))
        self.cmb_filter.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        ttk.Label(bar, text="Cari di").pack(side="left")
        self.var_kolom_cari = tk.StringVar(value=KOLOM_CARI[0])
        cmb_kolom = ttk.Combobox(bar, textvariable=self.var_kolom_cari, values=KOLOM_CARI,
                                 state="readonly", width=12)
        cmb_kolom.pack(side="left", padx=(6, 12))
        cmb_kolom.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        ttk.Label(bar, text="Kata kunci").pack(side="left")
        self.var_cari = tk.StringVar()
        self.var_cari.trace_add("write", lambda *_a: self.refresh())
        ttk.Entry(bar, textvariable=self.var_cari, width=18).pack(side="left", padx=6)
        ttk.Button(bar, text="Hapus", command=self.reset_pencarian).pack(side="left")

        # --- Toolbar baris 2: tombol aksi ---
        bar2 = ttk.Frame(panel)
        bar2.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(bar2, text="Hapus Data", command=self.hapus).pack(side="left")
        ttk.Button(bar2, text="Buat Laporan", command=self.buat_laporan).pack(side="left", padx=6)

        # --- Tabel data ---
        isi = ttk.Frame(panel, style="Card.TFrame")
        isi.grid(row=2, column=0, sticky="nsew")
        isi.columnconfigure(0, weight=1)
        isi.rowconfigure(0, weight=1)
        kolom = ("no", "tanggal", "kategori", "keterangan", "jumlah")
        self.tabel = ttk.Treeview(isi, columns=kolom, show="headings", selectmode="extended", height=10)
        self.tabel.heading("no", text="No")
        for k, judul in JUDUL_KOLOM.items():
            self.tabel.heading(k, text=judul, command=lambda kol=k: self.urutkan(kol))
        self.tabel.column("no", width=45, anchor="center", stretch=False)
        self.tabel.column("tanggal", width=110, anchor="center", stretch=False)
        self.tabel.column("kategori", width=120, stretch=False)
        self.tabel.column("keterangan", width=300)
        self.tabel.column("jumlah", width=120, anchor="e", stretch=False)
        self.tabel.tag_configure("ganjil", background=STRIPE)
        gulung = ttk.Scrollbar(isi, orient="vertical", command=self.tabel.yview)
        self.tabel.configure(yscrollcommand=gulung.set)
        self.tabel.grid(row=0, column=0, sticky="nsew")
        gulung.grid(row=0, column=1, sticky="ns")
        self.tabel.bind("<Delete>", lambda _e: self.hapus())

        # --- Kartu ringkasan ---
        ringkas = ttk.Frame(panel)
        ringkas.grid(row=3, column=0, sticky="ew", pady=10)
        self.var_ringkasan = {}   # kunci -> (teks nilai, teks keterangan)
        daftar_kartu = [("total", "Total pengeluaran", False), ("rata", "Rata-rata per hari", False),
                        ("boros", "Kategori terboros", False), ("prediksi", "Prediksi akhir bulan", True)]
        for i, (kunci, teks, sorot) in enumerate(daftar_kartu):
            ringkas.columnconfigure(i, weight=1, uniform="kartu")
            kartu = ttk.Frame(ringkas, style="Sorot.TFrame" if sorot else "Card.TFrame", padding=(14, 10))
            kartu.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            gaya_ket = "SorotKet.TLabel" if sorot else "Ket.TLabel"
            gaya_angka = "SorotAngka.TLabel" if sorot else "Angka.TLabel"
            var_nilai, var_ket = tk.StringVar(value="-"), tk.StringVar(value="")
            isi = [ttk.Label(kartu, text=teks, style=gaya_ket),
                   ttk.Label(kartu, textvariable=var_nilai, style=gaya_angka),
                   ttk.Label(kartu, textvariable=var_ket, style=gaya_ket)]
            for label in isi:
                label.pack(anchor="w")
            self.var_ringkasan[kunci] = (var_nilai, var_ket)
            if sorot:  # klik kartu prediksi untuk melihat penjelasan lengkap
                for widget in [kartu] + isi:
                    widget.configure(cursor="hand2")
                    widget.bind("<Button-1>", lambda _e: self.tampilkan_prediksi())

        # --- Grafik batang per kategori ---
        kartu_grafik = ttk.Frame(panel, style="Card.TFrame", padding=(14, 10))
        kartu_grafik.grid(row=4, column=0, sticky="ew")
        ttk.Label(kartu_grafik, text="Pengeluaran per Kategori", style="Seksi.TLabel").pack(anchor="w")
        area_grafik = ttk.Frame(kartu_grafik, style="Card.TFrame")
        area_grafik.pack(fill="x", pady=(6, 0))
        area_grafik.columnconfigure(0, weight=1)
        self.kanvas = tk.Canvas(area_grafik, height=130, bg=CARD, highlightthickness=0)
        gulung_grafik = ttk.Scrollbar(area_grafik, orient="vertical", command=self.kanvas.yview)
        self.kanvas.configure(yscrollcommand=gulung_grafik.set)
        self.kanvas.grid(row=0, column=0, sticky="ew")
        gulung_grafik.grid(row=0, column=1, sticky="ns")
        self.kanvas.bind("<Configure>", lambda _e: self.gambar_grafik(self.analisis_tampil))
        # Roda mouse menggulir grafik hanya saat pointer berada di atasnya
        self.kanvas.bind("<Enter>", lambda _e: self.kanvas.bind_all("<MouseWheel>", self._gulir_grafik))
        self.kanvas.bind("<Leave>", lambda _e: self.kanvas.unbind_all("<MouseWheel>"))
        self.analisis_tampil = AnalisisPengeluaran([])

    def _buat_menu(self):
        """Menu bar untuk navigasi: File, Data, Alat, dan Bantuan."""
        bar = tk.Menu(self, tearoff=0)

        menu_file = tk.Menu(bar, tearoff=0)
        menu_file.add_command(label="Muat ulang data", accelerator="Ctrl+R",
                              command=lambda: self.muat_data(tampilkan_peringatan=True))
        menu_file.add_command(label="Buat laporan", command=self.buat_laporan)
        menu_file.add_separator()
        menu_file.add_command(label="Keluar", command=self.destroy)
        bar.add_cascade(label="File", menu=menu_file)

        menu_data = tk.Menu(bar, tearoff=0)
        menu_data.add_command(label="Tambah pengeluaran", command=self.fokus_form)
        menu_data.add_command(label="Hapus terpilih", accelerator="Del", command=self.hapus)
        menu_data.add_command(label="Reset pencarian", command=self.reset_pencarian)
        menu_urut = tk.Menu(menu_data, tearoff=0)
        for kolom, judul in JUDUL_KOLOM.items():
            menu_urut.add_command(label=judul, command=lambda k=kolom: self.urutkan(k))
        menu_data.add_cascade(label="Urutkan berdasarkan", menu=menu_urut)
        bar.add_cascade(label="Data", menu=menu_data)

        menu_alat = tk.Menu(bar, tearoff=0)
        menu_alat.add_command(label="Bandingkan algoritma pengurutan", command=self.bandingkan_algoritma)
        bar.add_cascade(label="Alat", menu=menu_alat)

        menu_bantuan = tk.Menu(bar, tearoff=0)
        menu_bantuan.add_command(label="Tentang aplikasi", command=self.tentang)
        bar.add_cascade(label="Bantuan", menu=menu_bantuan)

        self.config(menu=bar)
        self.bind("<Control-r>", lambda _e: self.muat_data(tampilkan_peringatan=True))

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------
    def muat_data(self, tampilkan_peringatan=False):
        """Membaca ulang file data (mode r) lalu menyegarkan tampilan.

        Baris rusak dilewati dan file hilang tidak membuat aplikasi crash; pesannya
        ditampilkan di status bar (dan di dialog bila tampilkan_peringatan=True).
        """
        self.daftar, self.peringatan = baca_data_dengan_laporan(PATH_DATA)
        kategori = sorted(set(KATEGORI_DEFAULT) | {p.kategori for p in self.daftar})
        self.cmb_kategori["values"] = kategori
        ada = sorted({p.kategori for p in self.daftar})
        self.cmb_filter["values"] = ["Semua"] + ada
        if self.var_filter.get() not in self.cmb_filter["values"]:
            self.var_filter.set("Semua")
        self.refresh()
        if self.peringatan and tampilkan_peringatan:
            messagebox.showwarning("Peringatan data", "\n".join(self.peringatan[:8]), parent=self)

    def data_terfilter(self):
        """Mengembalikan list (indeks_asli, Pengeluaran) sesuai filter, pencarian, dan urutan."""
        hasil = list(enumerate(self.daftar))
        kategori = self.var_filter.get()
        if kategori != "Semua":
            hasil = [ip for ip in hasil if ip[1].kategori == kategori]

        # --- Pencarian kata kunci (algoritma.cari_kata) ---
        kata = self.var_cari.get().strip()
        kolom = self.var_kolom_cari.get()
        kunci_kolom = list(KUNCI_CARI.values()) if kolom == "Semua kolom" else [KUNCI_CARI[kolom]]
        # Tanggal lengkap (YYYY-MM-DD) pada kolom Tanggal dicari dengan Binary Search; selain itu Linear Search
        pakai_biner = kolom == "Tanggal" and POLA_TANGGAL.fullmatch(kata)
        hasil, self.metode_cari = algoritma.cari_kata(
            hasil, kata, *kunci_kolom, kunci_biner=KUNCI_CARI["Tanggal"] if pakai_biner else None)

        # --- Pengurutan kolom dengan Merge Sort buatan sendiri (algoritma.urutkan) ---
        hasil, self.durasi_urut = algoritma.urutkan(
            hasil, KUNCI_URUT[self.urut_kolom], menurun=self.urut_menurun, algoritma="Merge Sort")
        return hasil

    def refresh(self):
        """Mengisi ulang tabel, kartu ringkasan, dan grafik dari data yang tampil."""
        terfilter = self.data_terfilter()
        self.tabel.delete(*self.tabel.get_children())
        for nomor, (indeks, p) in enumerate(terfilter, start=1):
            self.tabel.insert("", "end", iid=str(indeks),
                              values=(nomor, p.tanggal, p.kategori, p.keterangan, format_rupiah(p.jumlah)),
                              tags=("ganjil",) if nomor % 2 == 0 else ())
        # tanda panah pada judul kolom yang dipakai mengurutkan
        for k, judul in JUDUL_KOLOM.items():
            panah = (" \u25BC" if self.urut_menurun else " \u25B2") if k == self.urut_kolom else ""
            self.tabel.heading(k, text=judul + panah)

        analisis = AnalisisPengeluaran([p for _, p in terfilter])
        self.analisis_tampil = analisis
        terboros = analisis.kategori_terboros()
        self._isi_kartu("total", format_rupiah(analisis.total()), f"{len(terfilter)} catatan")
        self._isi_kartu("rata", format_rupiah(analisis.rata_rata_harian()), "per hari yang ada catatan")
        self._isi_kartu("boros", terboros[0] if terboros else "-", format_rupiah(terboros[1]) if terboros else "")
        self._isi_prediksi(analisis)
        self.gambar_grafik(analisis)
        teks_status = f"Menampilkan {len(terfilter)} dari {len(self.daftar)} catatan  |  Cari: {self.metode_cari}"
        if self.peringatan:
            teks_status += f"  |  {len(self.peringatan)} peringatan data"
        self.status(teks_status)

    def _isi_kartu(self, kunci, nilai, keterangan):
        """Mengisi teks nilai dan keterangan pada satu kartu ringkasan."""
        var_nilai, var_ket = self.var_ringkasan[kunci]
        var_nilai.set(nilai)
        var_ket.set(keterangan)

    def _isi_prediksi(self, analisis):
        """Mengisi kartu prediksi akhir bulan dari data yang sedang ditampilkan."""
        hasil = analisis.prediksi_akhir_bulan()
        if not hasil:
            self._isi_kartu("prediksi", "-", "Belum ada data")
            return
        nama = format_bulan(hasil["bulan"], singkat=True)
        if hasil["selesai"]:
            keterangan = f"{nama}: sudah berakhir"
        else:
            keterangan = f"{nama}: hari {hasil['hari_berjalan']}/{hasil['hari_dalam_bulan']}"
        self._isi_kartu("prediksi", format_rupiah(hasil["prediksi"]), keterangan)

    def tampilkan_prediksi(self):
        """Dialog penjelasan prediksi (mengikuti filter kategori yang aktif)."""
        hasil = self.analisis_tampil.prediksi_akhir_bulan()
        judul = "Prediksi akhir bulan"
        if self.var_filter.get() != "Semua":
            judul += f" ({self.var_filter.get()})"
        messagebox.showinfo(judul, teks_prediksi(hasil) if hasil else "Belum ada data untuk diprediksi.", parent=self)

    def _gulir_grafik(self, event):
        """Menggulir grafik ke atas/bawah mengikuti arah putaran roda mouse."""
        self.kanvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    def gambar_grafik(self, analisis):
        """Menggambar grafik batang horizontal total per kategori di Canvas."""
        c = self.kanvas
        c.delete("all")
        rekap = algoritma.urut_gabung(list(analisis.rekap_per_kategori().items()),
                                      kunci=lambda it: it[1], menurun=True)   # semua kategori (dapat digulir)
        lebar = max(c.winfo_width(), 500)
        if not rekap:
            c.configure(scrollregion=(0, 0, lebar, 130))
            c.create_text(lebar / 2, 60, text="Belum ada data untuk ditampilkan", fill=MUTED, font=FONT)
            return
        terbesar = rekap[0][1] or 1
        x0, x1 = 100, lebar - 130
        for i, (kategori, jumlah) in enumerate(rekap):
            y = 8 + i * 28
            panjang = max(3, (x1 - x0) * jumlah / terbesar)
            c.create_text(4, y + 10, text=kategori, anchor="w", fill=TEXT, font=FONT)
            c.create_rectangle(x0, y, x0 + panjang, y + 20, fill=WARNA_BAR[i % len(WARNA_BAR)], outline="")
            c.create_text(x0 + panjang + 8, y + 10, text=format_rupiah(jumlah), anchor="w", fill=TEXT, font=FONT_KECIL)
        c.configure(scrollregion=(0, 0, lebar, 8 + len(rekap) * 28 + 4))   # tinggi isi menentukan area gulir

    # ------------------------------------------------------------------
    # Aksi pengguna
    # ------------------------------------------------------------------
    def status(self, teks):
        self.var_status.set(teks)

    def urutkan(self, kolom):
        """Klik judul kolom: urutkan; klik lagi untuk membalik arah."""
        if kolom == self.urut_kolom:
            self.urut_menurun = not self.urut_menurun
        else:
            self.urut_kolom, self.urut_menurun = kolom, False
        self.refresh()

    def reset_pencarian(self):
        """Mengosongkan kata kunci, kolom cari, dan filter kategori."""
        self.var_cari.set("")
        self.var_kolom_cari.set(KOLOM_CARI[0])
        self.var_filter.set("Semua")
        self.refresh()

    def fokus_form(self):
        """Memindahkan kursor ke form tambah pengeluaran."""
        self.ent_tanggal.focus_set()

    def bersihkan(self):
        self.var_tanggal.set(date.today().isoformat())
        self.var_kategori.set("")
        self.var_ket.set("")
        self.var_jumlah.set("")

    def simpan(self):
        """Memvalidasi form lalu menambahkan data ke file (mode a)."""
        jumlah = self.var_jumlah.get().replace("Rp", "").replace(".", "").strip()
        try:
            catatan = buat_record(tanggal=self.var_tanggal.get().strip(), kategori=self.var_kategori.get(),
                                  keterangan=self.var_ket.get(), jumlah=jumlah)
        except DataTidakValidError as err:
            messagebox.showwarning("Data tidak valid", str(err), parent=self)
            return
        try:
            tambah_data(PATH_DATA, catatan)
        except OSError as err:  # mis. file dikunci / tidak ada izin: tampilkan pesan, jangan crash
            messagebox.showerror("Gagal menyimpan", f"Data tidak dapat ditulis ke file:\n{err}", parent=self)
            return
        self.bersihkan()
        self.muat_data()
        self.status(f"Tersimpan: {catatan.keterangan} ({format_rupiah(catatan.jumlah)})")

    def hapus(self):
        """Menghapus baris terpilih lalu menulis ulang file data (mode w)."""
        terpilih = {int(iid) for iid in self.tabel.selection()}
        if not terpilih:
            messagebox.showinfo("Hapus data", "Pilih baris yang ingin dihapus terlebih dahulu.", parent=self)
            return
        if not messagebox.askyesno("Konfirmasi", f"Hapus {len(terpilih)} catatan terpilih?", parent=self):
            return
        sisa = [p for i, p in enumerate(self.daftar) if i not in terpilih]
        # Catatan: baris rusak di file (yang dilewati saat membaca) ikut hilang saat file ditulis ulang
        try:
            tulis_laporan(PATH_DATA, "".join(p.ke_baris() + "\n" for p in sisa))
        except OSError as err:
            messagebox.showerror("Gagal menghapus", f"File data tidak dapat ditulis:\n{err}", parent=self)
            return
        self.muat_data()
        self.status(f"{len(terpilih)} catatan dihapus.")

    def buat_laporan(self):
        """Menyusun laporan dari seluruh data, menulisnya ke file, lalu menampilkannya."""
        teks = susun_laporan(AnalisisPengeluaran(self.daftar))
        try:
            tulis_laporan(PATH_LAPORAN, teks)
        except OSError as err:
            messagebox.showerror("Gagal membuat laporan", f"Laporan tidak dapat ditulis:\n{err}", parent=self)
            return
        self.tampilkan_teks("Laporan Pengeluaran", baca_teks(PATH_LAPORAN))
        self.status("Laporan disimpan di " + PATH_LAPORAN)

    def bandingkan_algoritma(self):
        """Mengukur kecepatan setiap algoritma pengurutan pada 1500 data acak."""
        hasil = algoritma.bandingkan_algoritma(jumlah=1500)
        waktu = dict(hasil)
        baris = ["Mengurutkan 1500 angka acak:", ""]
        baris += [f"  {nama:<12}: {ms:9.2f} ms" for nama, ms in hasil]
        if waktu["Merge Sort"] > 0:
            baris += ["", f"Merge Sort sekitar {waktu['Bubble Sort'] / waktu['Merge Sort']:.0f}x lebih cepat dari Bubble Sort."]
        baris += ["", "Bubble Sort : O(n^2)", "Merge Sort  : O(n log n)"]
        self.tampilkan_teks("Perbandingan Algoritma Pengurutan", "\n".join(baris))

    def tentang(self):
        """Dialog informasi aplikasi."""
        messagebox.showinfo(
            "Tentang aplikasi",
            "Pencatat Pengeluaran Harian\nProyek UAS Pemrograman Terstruktur\n\n"
            "Pengurutan : Merge Sort dan Bubble Sort\nPencarian  : Linear Search dan Binary Search\n"
            "Penyimpanan: file teks (mode x, a, r, w)", parent=self)

    def tampilkan_teks(self, judul, isi):
        """Membuka jendela kecil berisi teks yang dapat digulir (hanya baca)."""
        jendela = tk.Toplevel(self)
        jendela.title(judul)
        jendela.geometry("680x520")
        jendela.configure(bg=BG)
        area = ScrolledText(jendela, font=("Consolas", 10), wrap="none", bg=CARD, relief="flat", padx=12, pady=10)
        area.pack(fill="both", expand=True, padx=12, pady=(12, 6))
        area.insert("1.0", isi)
        area.configure(state="disabled")
        ttk.Button(jendela, text="Tutup", command=jendela.destroy).pack(pady=(0, 12))


def jalankan():
    """Menyiapkan file data (mode x) lalu membuka jendela aplikasi."""
    siapkan_file()
    AplikasiKeuangan().mainloop()


if __name__ == "__main__":
    jalankan()      # atau: python -m keuangan.ui