# Capstone Data Wrangling — Kasus 02: Kematian Anak dan Ibu

**Kelompok 2 · Data Saviors** | Program Studi Sains Data, Institut Teknologi Sumatera (ITERA)  
**Mata Kuliah:** Data Wrangling (Data Science Workbench) | **Klaster:** A. Pangan dan Kesehatan | **Tujuan SDG:** SDG 3 (Kehidupan Sehat dan Sejahtera)

Repositori ini berisi *pipeline* data wrangling yang dapat dijalankan ulang dari nol untuk mengolah indikator kematian anak dan ibu di Indonesia dari tiga sumber resmi (**BPS**, **World Bank WDI**, dan **WHO GHO**) mulai dari lapis mentah (*Bronze*) hingga tabel siap analisis (*Silver* dan *Gold*), penyimpanan relasional SQL (**DuckDB** & **SQLite**), rekonsiliasi lintas sumber, dan validasi otomatis.

---

## Pertanyaan yang Dijawab

1. **Kelengkapan dan dinamika indikator provinsi:** Bagaimana pola serta kelengkapan data angka kematian balita (`var1373`), angka kematian bayi (`var1584`), dan persalinan di fasilitas kesehatan pada kelompok 40% pengeluaran terbawah (`var1541`) pada grid 38 provinsi Indonesia tahun 2025?
2. **Kualitas dan integritas data mentah:** Masalah data apa saja yang muncul pada data mentah (kekosongan akibat pemekaran wilayah atau tahun survei, kandidat *outlier*, dan konsistensi hierarki indikator) serta bagaimana penanganannya tanpa mengarang nilai?
3. **Rekonsiliasi lintas sumber:** Seberapa besar selisih antara indikator nasional BPS dengan enam seri pembanding dari World Bank WDI dan WHO GHO, dan apakah selisih tersebut disebabkan oleh perbedaan **metode estimasi**, **definisi indikator**, atau **vintage rilis**?

---

## Sumber Data

Data mentah (*snapshot* 17–20 Oktober 2026) terdiri atas **16 berkas** yang tercatat dan diverifikasi hash SHA-256 pada `data/raw/MANIFEST.csv` (**10 berkas data** dan **6 berkas metadata/manifest**):

| Sumber | Format | Berkas Data | Baris Ekstraksi | Cakupan |
| :--- | :--- | ---: | ---: | :--- |
| **BPS** (Badan Pusat Statistik) | CSV & JSON | 6 | 490 | 34 provinsi + nasional |
| **World Bank WDI** | JSON | 1 | 125 | Nasional Indonesia (`9999`) |
| **WHO GHO** | CSV | 3 | 183 | Nasional Indonesia (`9999`) |
| **Total** | | **10** | **798** | **9 seri indikator** |

### Daftar Seri Indikator

**Seri utama (BPS — tingkat provinsi & nasional):**

| Sumber | Kode Seri | SDG | Indikator | Satuan | Periode |
| :--- | :--- | :--- | :--- | :--- | :--- |
| BPS | `var1373` | 3.2.1 | Angka Kematian Balita (AKBa) | per 1.000 kelahiran hidup | 2012, 2017 |
| BPS | `var1584` | 3.2.1 | Angka Kematian Bayi (AKB) | per 1.000 kelahiran hidup | 2012, 2017 |
| BPS | `var1541` | 3.1.2 | Persalinan di fasilitas kesehatan (40% pengeluaran terbawah) | persen | 2015–2019 |

**Seri pembanding (nasional Indonesia):**

| Sumber | Kode Seri | SDG | Indikator | Periode |
| :--- | :--- | :--- | :--- | :--- |
| WDI | `SH.DYN.MORT` | 3.2.1 | Under-5 mortality rate (per 1.000 kelahiran hidup) | 1960–2024 |
| WDI | `SH.STA.MMRT` | 3.1.1 | Maternal mortality ratio (per 100.000 kelahiran hidup) | 1985–2023 |
| WDI | `SH.STA.BRTC.ZS` | 3.1.2 | Births attended by skilled health staff (%) | 1987–2019 |
| WHO GHO | `MDG_0000000007` | 3.2.1 | Under-five mortality rate (per 1.000 kelahiran hidup) | 1951–2023 |
| WHO GHO | `MDG_0000000026` | 3.1.1 | Maternal mortality ratio (per 100.000 kelahiran hidup) | 1985–2023 |
| WHO GHO | `WHOSIS_000003` | 3.2.2 | Neonatal mortality rate (per 1.000 kelahiran hidup) | 1953–2023 |

---

## Alur Pipeline: Bronze → Silver → Gold → SQL → Rekonsiliasi

Seluruh alur dieksekusi dalam satu perintah `python pipeline.py`:

```text
data/raw/ (Bronze: 16 berkas, verifikasi SHA-256 via MANIFEST.csv)
   │
   ▼  [1] Ekstraksi — src/ekstraksi/ (bps.py, wdi.py, who.py, gabung_ekstrak.py)
          Membaca CSV & JSON lintas sumber + menyematkan _berkas_raw & _sha256_raw
   │
   ▼  [2] Silver — src/silver/ (__init__.py)
          Penyeragaman skema, kode wilayah BPS, kode nasional 9999, satuan, dimensi WHO
          Keluaran: data/silver/silver.parquet (798 baris, 9 seri, 35 wilayah, 10 berkas)
   │
   ▼  [3] Gold — src/gold/ (__init__.py, panel_provinsi.py, rekonsiliasi_nasional.py)
          • panel_provinsi.parquet (342 baris: grid 38 provinsi × periode survei, flag outlier/patahan)
          • tabel_nasional_rekonsiliasi.parquet (317 baris long, 9 seri)
          • tabel_nasional_periode_x_seri.parquet (74 baris wide)
   │
   ▼  [4] Rekonsiliasi — src/gold/rekonsiliasi.py
          Outer join 5 pasangan seri (P1–P5) + selisih + kategori_penjelasan
          Keluaran: data/gold/rekonsiliasi.parquet & .csv (305 baris)
   │
   ▼  [5] Penyimpanan SQL — src/gold/muat_duckdb.py, sql/silver.sql, sql/gold.sql
          Pemuatan Silver & Gold ke DuckDB (data/gold/capstone.duckdb) ber-PRIMARY KEY & CHECK
          serta SQLite (data/gold/gold.sqlite) — diverifikasi cocok 100% terhadap Parquet
   │
   ▼  [6] Validasi Otomatis — src/validasi/__init__.py
          Pemeriksaan skema Silver (src.common.skema) + 4 aturan Gold (G01, G02, G03, R01)
          Keluaran: reports/validasi.md (Status: LOLOS)
```

---

## Temuan Utama

1. **Kualitas Data & Kelengkapan 38 Provinsi**
   - Data mentah BPS mencakup 34 provinsi sehingga pemetaan ke standar 38 provinsi tahun 2025 menampakkan *missing value* pada 4 provinsi DOB Papua (dan Kalimantan Utara pada 2012) serta ketiadaan angka provinsi tahun 2017 untuk `var1373`/`var1584`. Seluruh *missing* dipertahankan secara eksplisit tanpa imputasi atau pengisian nol (`log-keputusan.csv` K-013 s.d. K-016).
   - Tiga kandidat *outlier* IQR (`var1373` Papua 2012 = 115, Papua Barat 2012 = 109; `var1584` Papua Barat 2012 = 74) terverifikasi identik dengan JSON mentah sehingga dipertahankan dengan penanda `flag_outlier = True`.
   - Pemeriksaan hierarki `var1373 ≥ var1584` pada 35 pasangan menghasilkan **0 pelanggaran**.
2. **Rekonsiliasi 5 Pasangan Indikator (305 Baris)**
   - Dari 305 baris hasil *outer join*, terdapat **74 baris berpasangan**, **221 baris hanya pembanding**, dan **10 baris hanya utama**. Seluruh 74 baris berpasangan memiliki `kategori_penjelasan` terisi 100% dengan median selisih `0,5969`:

   | Pasangan | Seri yang Dibandingkan | Kategori Penjelasan | Berpasangan | Rata-rata Selisih |
   | :--- | :--- | :--- | ---: | ---: |
   | **P1** | BPS `var1373` vs WHO `MDG_0000000007` (balita) | Metode berbeda (SDKI vs UN IGME) | 2 | +7,833 |
   | **P2** | BPS `var1373` vs WDI `SH.DYN.MORT` (balita) | Metode berbeda (SDKI vs UN IGME) | 2 | +9,150 |
   | **P3** | BPS `var1584` vs WHO `WHOSIS_000003` (bayi vs neonatal) | Definisi berbeda (<1 thn vs 0–27 hari) | 2 | +13,549 |
   | **P4** | BPS `var1541` vs WDI `SH.STA.BRTC.ZS` (persalinan) | Definisi berbeda (40% terbawah vs total) | 4 | -16,505 |
   | **P5** | WHO `MDG_0000000007` vs WDI `SH.DYN.MORT` (balita) | Vintage berbeda (rilis & pembulatan) | 64 | +0,566 |

3. **Verifikasi SQL & Validasi Pipeline**
   - Jumlah baris seluruh tabel di `data/gold/capstone.duckdb` cocok 100% dengan berkas Parquet: `silver` (798), `panel_provinsi` (342), `tabel_nasional` (317), dan `rekonsiliasi` (305).
   - Validasi otomatis (`G01`, `G02`, `G03`, `R01`) dan pemeriksa skema starter (`python -m src.common.skema data/silver/silver.parquet`) berstatus **LOLOS**.

---

## Struktur Folder

```text
.
├── pipeline.py                 # Satu perintah reproduksi: ekstraksi -> silver -> gold -> validasi
├── unduh_data.py               # Unduh paket data mentah Kasus 02 & verifikasi SHA-256 MANIFEST.csv
├── audit_nasional.py           # Skrip audit asal agregasi tabel nasional (Gold)
├── requirements.txt            # Dependensi Python
├── log-keputusan.csv           # Catatan keputusan wrangling (K-001 s.d. K-025)
├── AI_LOG.md                   # Log pemakaian AI tim
├── DEMO.md                     # Skenario demo pipeline
├── src/
│   ├── common/                 # Utilitas starter: manifest, skema, hasil, ukur
│   ├── ekstraksi/              # Pembaca BPS, WDI, WHO GHO & penggabungan ekstrak
│   ├── silver/                 # Pembentukan tabel Silver, profil, pembanding, loader DuckDB
│   ├── gold/                   # Panel 38 provinsi, tabel nasional, rekonsiliasi P1–P5, loader SQL
│   └── validasi/               # Validasi otomatis Silver, Gold, dan rekonsiliasi
├── sql/
│   ├── silver.sql              # DDL tabel Silver berkunci primer
│   └── gold.sql                # DDL tabel Gold & rekonsiliasi berkunci primer
├── data/
│   ├── raw/                    # Data mentah Bronze (diunduh via unduh_data.py; tidak di-commit)
│   ├── silver/                 # Keluaran Silver (silver.parquet, ekstrak per sumber)
│   └── gold/                   # Keluaran Gold (Parquet & CSV; *.duckdb & *.sqlite tidak di-commit)
├── docs/                       # Kamus data Silver/Gold, aturan validasi, pasangan rekonsiliasi
├── reports/                    # Laporan tim, laporan validasi, profil, dan grafik (reports/gambar/)
├── results/                    # Metrik per anggota (results/<nim>/metrics.json)
└── sprint/                     # Log dan catatan sprint
```

---

## Anggota Tim

| Nama | NIM | Komponen Utama | Peran |
| :--- | :--- | :--- | :--- |
| **Pramudya Wibowo** | 121450030 | Validasi Silver & Gold, data dictionary | Reproduksi & Demo |
| **Audina Fitria** | 124450038 | Metadata satuan/periode/SDG, pemeriksaan Silver, profil masalah data | Analis Utama & Transformasi |
| **Teresa Christiani Purba** | 124450046 | Profil seri BPS & pembanding, panel 38 provinsi, outlier & patahan | Penjaga Data & Evaluasi |
| **Hafidz Wahdiansyah** | 124450064 | Ekstraksi BPS, WDI, dan WHO GHO beserta lineage | Integrator |
| **Muhammad Syafiqful Falakh** | 124450099 | Kamus satuan, rekonsiliasi P1–P5, DDL SQL DuckDB, benchmark | Koordinator |

---

## Tautan Laporan dan Dokumentasi

- **Laporan Tim:** [`reports/tim.md`](reports/tim.md)
- **Laporan Perorangan:** [`reports/individu/`](reports/individu/)
- **Laporan Validasi Otomatis:** [`reports/validasi.md`](reports/validasi.md)
- **Log Pemakaian AI:** [`AI_LOG.md`](AI_LOG.md)
- **Log Keputusan Wrangling:** [`log-keputusan.csv`](log-keputusan.csv)
- **Kamus Data Silver:** [`docs/data-dictionary.md`](docs/data-dictionary.md)
- **Kamus Data Gold:** [`docs/data-dictionary-gold.md`](docs/data-dictionary-gold.md)
- **Aturan Validasi:** [`docs/aturan-validasi.md`](docs/aturan-validasi.md)
- **Pasangan Rekonsiliasi:** [`docs/pasangan-rekonsiliasi.md`](docs/pasangan-rekonsiliasi.md)

---

## Cara Menjalankan Ulang

Jalankan perintah berikut dari klon bersih untuk mengunduh data mentah Kasus 02, membangun ulang seluruh tabel Silver, Gold, dan basis data SQL, lalu memverifikasi skema Silver:

```bash
git clone https://github.com/christiani8872/capstone-dw-kelompok-2.git && cd capstone-dw-kelompok-2
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python unduh_data.py --kasus 2
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
```

---

## Lisensi

- **Kode:** MIT License ([`LICENSE`](LICENSE)).
- **Data turunan:** ODbL 1.0 dengan atribusi kepada Badan Pusat Statistik (BPS), World Bank (WDI), dan World Health Organization (WHO GHO).
