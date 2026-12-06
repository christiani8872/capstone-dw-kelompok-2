# Laporan Tim — Kelompok 2 · Data Saviors, Kasus 02 Kematian Anak dan Ibu

## Ringkasan

Kelompok 2 mengerjakan Kasus 02, yaitu indikator kematian anak dan ibu dalam SDG 3. Data yang dianalisis berasal dari Badan Pusat Statistik (BPS), World Development Indicators (WDI), dan WHO Global Health Observatory (WHO GHO).

Seri utama BPS yang dianalisis adalah `var1373` (angka kematian balita), `var1584` (angka kematian bayi), dan `var1541` (persalinan di fasilitas kesehatan pada kelompok 40 persen pengeluaran terbawah). Enam seri nasional WDI dan WHO digunakan sebagai pembanding.

Hasil profiling mencakup 245 observasi seri utama BPS dan 308 observasi enam seri pembanding. Transformasi menghasilkan Data Silver sebanyak **798 baris, 9 seri indikator, 35 wilayah, dan 10 berkas sumber**. Pada tahap Gold, tabel nasional (`data/gold/tabel_nasional_rekonsiliasi.parquet`) memuat **317 observasi dari sembilan seri indikator**. Sementara itu, tabel rekonsiliasi pasangan indikator (`data/gold/rekonsiliasi.parquet`) memuat **305 baris**, yang terdiri atas data berpasangan dan data yang tidak memiliki pasangan. Kedua tabel memiliki tujuan analisis yang berbeda.
Temuan utama kualitas data meliputi wilayah dan periode yang belum memiliki observasi, kandidat outlier yang tetap valid setelah pemeriksaan terhadap data mentah, serta perbedaan definisi dan metode antarsumber yang membatasi perbandingan langsung.

## Data dan lineage

Data mentah berasal dari tiga sumber:

| Sumber                | Format data  | Berkas data |
|:----------------------|:-------------|------------:|
| BPS                   | CSV dan JSON |           6 |
| WDI                   | JSON         |           1 |
| WHO GHO               | CSV          |           3 |
| **Total berkas data** |              |      **10** |

MANIFEST mencatat 16 berkas, terdiri atas 10 berkas data dan 6 berkas pendukung berupa metadata atau manifest. Pemeriksaan MANIFEST menunjukkan seluruh 16 berkas sesuai dengan snapshot yang tersedia.

Ekstraksi menghasilkan 490 baris BPS, 125 baris WDI, dan 183 baris WHO GHO, sehingga totalnya 798 baris. Setiap baris hasil ekstraksi membawa informasi lineage berupa _berkas_raw dan _sha256_raw untuk menjaga keterlacakan serta integritas data.

Snapshot data yang digunakan berasal dari periode 17–20 Oktober 2026. Penarikan ulang API dan perbandingan menyeluruh terhadap snapshot baru belum dilakukan karena hanya satu snapshot yang tersedia.

### Pembentukan Data Silver

Data Silver dibentuk melalui proses transformasi pada src/silver/__init__.py, yang meliputi:
1. Penyeragaman kode indikator, periode, nilai, dan satuan.
2. Pelengkapan kode wilayah pada data CSV BPS menggunakan pasangan data JSON.
3. Penetapan kode wilayah 9999 untuk data nasional WDI dan WHO.
4. Pemertahanan dimensi WHO (jenis kelamin, kelompok umur, dan kelompok kesejahteraan) pada kolom rincian.
5. Pencocokan nama berkas dan SHA-256 dengan jalur relatif lengkap pada MANIFEST.csv.

Hasil transformasi disimpan dalam data/silver/silver.parquet dengan total 798 baris, 9 seri indikator, 35 wilayah (34 provinsi dan 1 wilayah nasional), serta 10 berkas sumber. Dengan demikian, data yang tersedia belum mencakup seluruh 38 provinsi.

### Penyimpanan Relasional (DuckDB) vs Dokumen JSON Mentah

Seluruh lapisan Silver (`silver`) serta lapisan Gold (`panel_provinsi`, `tabel_nasional`, dan `rekonsiliasi`) dimuat ke basis data relasional **DuckDB** (`data/gold/capstone.duckdb`) melalui skrip DDL berkunci primer (`sql/silver.sql` dan `sql/gold.sql`) pada `pipeline.py`.

| Aspek | Penyimpanan Dokumen JSON Mentah (Lapis Raw) | Basis Data Relasional DuckDB (Lapis Silver & Gold) |
|:---|:---|:---|
| **Struktur & Kunci** | Bersarang (*nested*) dan bervariasi antar-API (BPS, WDI, WHO); tidak menegakkan `PRIMARY KEY` lintas sumber. | Skema tabular datar dengan `PRIMARY KEY` komposit dan `CHECK` domain yang menolak duplikasi kunci secara otomatis. |
| **Kinerja Kueri Analitik** | Memerlukan pemindaian ulang seluruh berkas dan *parsing* teks berulang untuk setiap agregasi atau *join*. | Penyimpanan berorientasi kolom (*columnar*) yang mengeksekusi *join*, agregasi panel provinsi, dan perhitungan selisih rekonsiliasi secara langsung tanpa server terpisah. |
| **Kesesuaian Lapis** | Cocok untuk **lapis Raw** (`data/raw/`) guna menjaga keaslian respons API dan verifikasi SHA-256 terhadap `MANIFEST.csv`. | Cocok untuk **lapis Silver dan Gold** yang membutuhkan integritas skema, tipe data baku, serta kueri lintas tabel siap analisis. |

Hasil eksekusi `python pipeline.py` (`Validasi: LOLOS`) memverifikasi bahwa jumlah baris pada keempat tabel di `data/gold/capstone.duckdb` sama persis dengan berkas Parquet Silver dan Gold:

| Tabel SQL (`capstone.duckdb`) | Berkas Parquet Pembanding | Baris Parquet | Baris SQL | Status |
|:---|:---|---:|---:|:---|
| `silver` | `data/silver/silver.parquet` | 798 | 798 | Cocok |
| `panel_provinsi` | `data/gold/panel_provinsi.parquet` | 342 | 342 | Cocok |
| `tabel_nasional` | `data/gold/tabel_nasional_rekonsiliasi.parquet` | 317 | 317 | Cocok |
| `rekonsiliasi` | `data/gold/rekonsiliasi.parquet` | 305 | 305 | Cocok |

## Masalah data dan penanganannya

| Masalah | Temuan dan jumlah terdampak | Keputusan | Alternatif yang ditolak | Dampak baris | ID Log |
|:---|:---|:---|:---|---:|:---|
| Standar wilayah | Data historis BPS masih menggunakan 34 provinsi; perlu diselaraskan ke standar 38 provinsi tahun 2025 (termasuk DOB Papua) | Menggunakan kode wilayah BPS 2025 untuk seluruh pemetaan wilayah | Menggunakan penamaan teks bebas, format lama 34 provinsi, atau tidak memetakan ulang | 0 | K-001, K-002 |
| Format & kunci panel | Penggabungan hanya berdasarkan nama wilayah atau tahun berisiko salah pasangan | Menggunakan kunci komposit `(kode_wilayah, periode)` pada panel provinsi | Menggabungkan berdasarkan nama provinsi atau tahun secara terpisah | 0 | K-003 |
| Metadata satuan & format katalog | Metadata satuan beberapa berkas CSV/JSON kosong (`tidak_ada`) dan kode SDG WDI kosong | Menetapkan satuan baku & kode SDG merujuk judul/definisi resmi metadata BPS, WHO, dan WDI | Mempertahankan satuan `tidak_ada` atau mengubah satuan berdasarkan kemiripan semata | 0 | K-004–K-012 |
| Missing `var1373` & `var1584` (2012) | 5 provinsi tanpa observasi: Kalimantan Utara, Papua Barat Daya, Papua Selatan, Papua Tengah, Papua Pegunungan | Dipertahankan eksplisit sebagai *missing* pada panel 38 provinsi | Mengisi nilai nol atau menyalin nilai dari provinsi induk | 0 | K-013, K-014 |
| Missing `var1541` (2015–2019) | 4 provinsi DOB Papua tanpa observasi pada setiap tahun survei | Dipertahankan eksplisit sebagai *missing* tanpa imputasi | Mengisi nol, interpolasi, atau menyalin dari provinsi induk | 0 | K-015 |
| Periode tidak diterbitkan (2017) | Nilai tingkat provinsi `var1373` dan `var1584` tahun 2017 tidak diterbitkan (hanya nasional) | Ditandai sebagai periode tidak diterbitkan di tingkat provinsi | Menganggap kegagalan ekstraksi, mengisi nol, atau interpolasi | 0 | K-016 |
| Kandidat outlier IQR (`var1373`, `var1584`) | 3 observasi melewati batas atas IQR: `var1373` Papua 2012 = 115, Papua Barat 2012 = 109 (batas 92); `var1584` Papua Barat 2012 = 74 (batas 71,5) | Dipertahankan di Silver & Gold dengan penanda `flag_outlier = True` karena cocok dengan JSON mentah | Menghapus observasi atau mengubah nilainya agar di bawah batas IQR | 0 | K-017–K-019, K-031 |
| Patahan seri (`var1541`) | Pemeriksaan 5 perubahan tahunan terbesar 2015–2019 tidak menunjukkan lonjakan struktural seragam | Nilai dipertahankan apa adanya dengan `flag_patahan = False` dan catatan pemeriksaan | Mengoreksi atau menghapus nilai berdasarkan dugaan patahan | 0 | K-020, K-032 |
| Duplikasi, snapshot, & pemilihan Gold | Satu snapshot per sumber (2026-10-20) namun ada duplikasi lintas format CSV/JSON di Silver; 798 baris Silver disaring menjadi 553 baris terpilih | Memilih snapshot terbaru dan format acuan melalui `src/gold/pemilihan_nilai.py`; perbedaan antar-snapshot dicatat sebagai revisi | Menghapus baris sembarangan atau membiarkan duplikasi kunci di Gold | 245 baris tidak terpilih di Gold (tetap di Silver) | K-021, K-026–K-030, K-033 |

Pada profil seri utama terdapat 35 observasi var1373, 35 observasi var1584, dan 175 observasi var1541, sehingga totalnya 245 observasi. Pemeriksaan hierarki var1373 ≥ var1584 pada 35 pasangan menghasilkan 0 pelanggaran.

Pada enam seri pembanding nasional, jumlah observasi terdiri atas tiga seri WDI, yaitu `SH.DYN.MORT` sebanyak 65 baris, `SH.STA.MMRT` sebanyak 39 baris, dan `SH.STA.BRTC.ZS` sebanyak 21 baris, sehingga total WDI adalah 125 baris. Tiga seri WHO GHO terdiri atas `MDG_0000000007` sebanyak 73 baris, `MDG_0000000026` sebanyak 39 baris, dan `WHOSIS_000003` sebanyak 71 baris, sehingga total WHO GHO adalah 183 baris. Dengan demikian, enam seri pembanding mencakup **308 observasi**. Jumlah tersebut dihitung berdasarkan jumlah baris setiap seri pada artefak Gold nasional.

Kandidat outlier diperiksa kembali terhadap JSON mentah dan nilainya
sesuai. Seluruh keputusan K-013 sampai K-021 tidak menghapus atau
mengubah baris data (`dampak_baris = 0`). Missing pada panel merupakan
keterbatasan cakupan data, bukan alasan untuk mengarang nilai.


## Integrasi dan rekonsiliasi

Rekonsiliasi dilakukan dengan membandingkan lima pasangan seri indikator dari BPS, WHO GHO, dan WDI. Hasilnya tersimpan dalam `data/gold/rekonsiliasi.csv` dan terdiri atas **305 baris**.

Dari 305 baris tersebut, terdapat **74 pasangan data yang berhasil dicocokkan**, **221 data yang hanya tersedia pada seri pembanding**, dan **10 data yang hanya tersedia pada seri utama**. Status tersebut menunjukkan bahwa tidak semua seri memiliki cakupan periode yang sama.

### Verifikasi Tabel Rekonsiliasi Berpasangan (`data/gold/rekonsiliasi.parquet`)

Pemeriksaan pada `data/gold/rekonsiliasi.parquet` (total **305 baris**) membuktikan periode tanpa pasangan tetap dipertahankan melalui *outer join* (**231 baris**: 221 `hanya_pembanding` dan 10 `hanya_utama`) serta kolom `kategori_penjelasan` terisi **100% (74/74 baris berpasangan, 0 kosong)** dengan `selisih_median = 0.5969`.

| Kode Pasangan | Status Pasangan | Kategori Penjelasan | Jumlah Baris |
|:---|:---|:---|---:|
| `P1_BALITA_BPS_WHO` | `berpasangan` | `metode berbeda` | 2 |
| `P1_BALITA_BPS_WHO` | `hanya_pembanding` | *(tidak beririsan)* | 71 |
| `P2_BALITA_BPS_WDI` | `berpasangan` | `metode berbeda` | 2 |
| `P2_BALITA_BPS_WDI` | `hanya_pembanding` | *(tidak beririsan)* | 63 |
| `P3_BAYI_NEONATAL_BPS_WHO` | `berpasangan` | `definisi berbeda` | 2 |
| `P3_BAYI_NEONATAL_BPS_WHO` | `hanya_pembanding` | *(tidak beririsan)* | 69 |
| `P4_PERSALINAN_BPS_WDI` | `berpasangan` | `definisi berbeda` | 4 |
| `P4_PERSALINAN_BPS_WDI` | `hanya_pembanding` | *(tidak beririsan)* | 17 |
| `P4_PERSALINAN_BPS_WDI` | `hanya_utama` | *(tidak beririsan)* | 1 |
| `P5_BALITA_WHO_WDI` | `berpasangan` | `vintage berbeda` | 64 |
| `P5_BALITA_WHO_WDI` | `hanya_pembanding` | *(tidak beririsan)* | 1 |
| `P5_BALITA_WHO_WDI` | `hanya_utama` | *(tidak beririsan)* | 9 |

Seluruh angka pada hasil rekonsiliasi dihitung kembali dari artefak `data/gold/rekonsiliasi.csv`. Jumlah baris dihitung berdasarkan seluruh observasi, sedangkan jumlah data berpasangan dan data yang tidak berpasangan diperoleh dari kolom `status_pasangan`. Nilai median dan rata-rata selisih dihitung dari kolom `selisih`, dengan rata-rata dikelompokkan berdasarkan `kode_pasangan`. Kategori penjelasan diperiksa melalui kolom `kategori_penjelasan`. Dengan demikian, angka yang disajikan dalam laporan dapat direproduksi langsung dari tabel Gold.

### Ringkasan hasil rekonsiliasi

| Pasangan | Kategori penjelasan | Data berpasangan | Rata-rata selisih |
|:--|:--|--:|--:|
| P1: BPS–WHO (kematian balita) | Metode berbeda | 2 | 7,833 |
| P2: BPS–WDI (kematian balita) | Metode berbeda | 2 | 9,150 |
| P3: BPS–WHO (bayi dan neonatal) | Definisi berbeda | 2 | 13,549 |
| P4: BPS–WDI (persalinan) | Definisi berbeda | 4 | -16,505 |
| P5: WHO–WDI (kematian balita) | Vintage berbeda | 64 | 0,566 |
| **Total** | | **74** | |

Selisih dihitung dengan rumus nilai seri utama dikurangi nilai seri pembanding. Dengan demikian, selisih positif berarti nilai seri utama lebih tinggi, sedangkan selisih negatif berarti nilai seri utama lebih rendah.

### Penjelasan setiap kategori

**1. Metode berbeda — P1 dan P2**

Pasangan P1 membandingkan BPS `var1373` dengan WHO `MDG_0000000007`, sedangkan P2 membandingkan BPS `var1373` dengan WDI `SH.DYN.MORT`. Ketiganya berkaitan dengan angka kematian balita per 1.000 kelahiran hidup.

Perbedaan angka terjadi karena BPS `var1373` berasal dari survei retrospektif SDKI dengan jendela rujukan lima tahun, sedangkan seri WHO dan WDI menggunakan estimasi model statistik UN IGME. Rata-rata selisih P1 sebesar 7,833 dan P2 sebesar 9,150. Perbedaan metode pengumpulan dan estimasi perlu dipertimbangkan sebelum membandingkan nilainya secara langsung.

**2. Definisi berbeda — P3 dan P4**

Pasangan P3 membandingkan BPS `var1584` dengan WHO `WHOSIS_000003`. BPS mengukur angka kematian bayi usia di bawah satu tahun, sedangkan WHO mengukur kematian neonatal usia 0–27 hari. Kematian neonatal merupakan bagian dari kematian bayi, sehingga kedua indikator memiliki cakupan definisi yang berbeda. Rata-rata selisih pada pasangan ini sebesar 13,549.

Pasangan P4 membandingkan BPS `var1541` dengan WDI `SH.STA.BRTC.ZS`. BPS mengukur persalinan di fasilitas kesehatan khusus kelompok 40 persen pengeluaran terbawah, sedangkan WDI mengukur persalinan yang ditolong tenaga kesehatan terlatih pada seluruh populasi. Rata-rata selisih sebesar -16,505 poin persentase menunjukkan bahwa nilai BPS pada pasangan yang tersedia lebih rendah daripada nilai WDI. Perbedaan cakupan populasi dan konsep pengukuran membuat kedua indikator tidak dapat dianggap identik.

**3. Vintage berbeda — P5**

Pasangan P5 membandingkan WHO `MDG_0000000007` dengan WDI `SH.DYN.MORT`. Keduanya mengukur angka kematian balita per 1.000 kelahiran hidup berdasarkan estimasi UN IGME. Terdapat 64 data berpasangan dengan rata-rata selisih sebesar 0,566, nilai minimum -0,847, dan maksimum 2,224.

Selisih yang relatif kecil ini dapat berkaitan dengan perbedaan vintage atau versi rilis estimasi serta pembulatan publikasi antarlembaga. Perbedaan tersebut perlu dicatat, tetapi tidak langsung dianggap sebagai kesalahan data.

### Kesimpulan rekonsiliasi

Hasil rekonsiliasi menunjukkan bahwa perbedaan angka antarsumber tidak selalu menandakan kesalahan. Perbedaan dapat disebabkan oleh metode estimasi, definisi indikator, cakupan populasi, maupun vintage data. Oleh karena itu, perbandingan perlu mempertimbangkan kesesuaian definisi dan metode setiap indikator. Data yang tidak memiliki pasangan juga tetap dipertahankan sesuai statusnya dan tidak dipaksakan untuk dicocokkan.

Sumber pemeriksaan: `data/gold/rekonsiliasi.csv` dan `data/gold/rekonsiliasi.parquet`. Definisi indikator dan keputusan transformasi merujuk pada metadata sumber serta `log-keputusan.csv`.


## Validasi dan reproduksibilitas

### Aturan validasi dan hasilnya

Seluruh pemeriksaan dijalankan otomatis pada tahap akhir `python pipeline.py` melalui `src/validasi/__init__.py` (keluaran tersimpan di `reports/validasi.md`) serta pemeriksaan skema starter `python -m src.common.skema data/silver/silver.parquet`.

| Kode / Pemeriksaan | Cakupan Validasi | Hasil |
|:---|:---|:---|
| `src.common.skema` | Skema minimal Silver (kolom wajib, tipe, keunikan kunci komposit, lineage `_berkas_raw`/`_sha256_raw` terhadap `MANIFEST.csv`) | **LOLOS** (798 baris, 9 seri, 35 wilayah, 10 berkas) |
| Integritas panel & nasional | Kelengkapan kolom wajib, tabel tidak kosong, 0 nilai kosong pada `flag_outlier`/`flag_patahan`, tepat 3 outlier tertandai sesuai Sprint 1 | **LOLOS** (0 temuan) |
| `G01` | Keunikan kunci komposit `(wilayah_kode, periode, seri_kode)` pada `panel_provinsi` (342 baris) | **LOLOS** (0 duplikat) |
| `G02` | Konsistensi satu indikator memiliki tepat satu satuan pada `panel_provinsi` | **LOLOS** |
| `G03` | Setiap nilai teramati pada `panel_provinsi` memiliki pasangan nilai yang identik (`|selisih| ≤ 1e-9`) pada Silver BPS JSON | **LOLOS** |
| `R01` | Setiap baris berpasangan (`status_pasangan = 'berpasangan'`, 74 baris) pada `rekonsiliasi` memiliki `kategori_penjelasan` resmi | **LOLOS** (74/74 terisi) |
| Hierarki indikator | Pemeriksaan `var1373 ≥ var1584` pada 35 pasangan observasi BPS | **LOLOS** (0 pelanggaran) |

### Uji reproduksibilitas dari klon bersih

Reproduksibilitas telah diuji pada folder klon bersih baru (di luar direktori kerja) menggunakan lingkungan virtual `.venv` baru dan paket data mentah yang diunduh ulang dari nol tanpa langkah manual:

- `python unduh_data.py --kasus 2` → **16 berkas cocok dengan `MANIFEST.csv`**.
- `python pipeline.py` → selesai dalam **11,48 detik** (rincian per tahap: `ekstraksi` 1,5 s, `silver` 0,2 s, `gold` 2,8 s, `validasi` 0,1 s; jauh di bawah batas 15 menit) dengan status **`Validasi: LOLOS`** dan 4/4 tabel DuckDB cocok 100% dengan Parquet.
- `python -m src.common.skema data/silver/silver.parquet` → **`LOLOS  798 baris, 9 seri, 35 wilayah, 10 berkas sumber`**.

### Perintah reproduksi

```bash
git clone https://github.com/christiani8872/capstone-dw-kelompok-2.git && cd capstone-dw-kelompok-2
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python unduh_data.py --kasus 2
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
```

### Keterbatasan yang tersisa

1. **Analisis arsip WDI 142 rilis dan benchmark skala besar:** Pengolahan arsip WDI multi-rilis (`--arsip-wdi`) untuk melacak revisi antar-vintage serta perbandingan kinerja `pandas` melawan `DuckDB`/`Dask` pada skala besar belum sempat dikerjakan (yang tersedia baru utilitas pengukuran waktu dan memori `pandas` pada `src/common/ukur.py`).
2. **Validasi deklaratif Pandera / Great Expectations:** Validasi otomatis saat ini menggunakan pemeriksa skema starter dan aturan terprogram pada `src/validasi/__init__.py`, belum dimigrasikan ke skema deklaratif Pandera secara penuh.
3. **Keterbatasan snapshot tunggal:** Paket data hanya memuat satu snapshot (17–20 Oktober 2026) sehingga deteksi revisi antar-snapshot dan penarikan ulang API pembanding belum dilakukan.
4. **Cakupan historis 38 provinsi:** Data mentah BPS 2012–2019 hanya mencakup 34 provinsi dan tidak menerbitkan angka provinsi tahun 2017 untuk `var1373`/`var1584`, sehingga 106 dari 342 sel pada `panel_provinsi` berstatus tidak tersedia.


## Pembagian kerja

| Anggota                   | NIM       | Komponen                                                                                                | Tugas sampingan                                 | Bagian laporan yang ditulis              |
|:--------------------------|:----------|:--------------------------------------------------------------------------------------------------------|:------------------------------------------------|:-----------------------------------------|
| Pramudya Wibowo           | 121450030 | Validasi Silver dan Gold, dokumentasi data dictionary                                                   | Reproduksi & Demo | Validasi dan reproduksibilitas           |
| Audina Fitria             | 124450038 | Metadata satuan, periode, SDG; pemeriksaan Silver; profil masalah data                                  | Analis Utama dan transformasi        | Data dan lineage; masalah data           |
| Teresa Christiani Purba   | 124450046 | Profil seri BPS dan pembanding nasional, kelengkapan panel 38 provinsi, pemeriksaan outlier dan patahan | Penjaga Data & Evaluasi                            | Masalah data; integrasi dan rekonsiliasi |
| Hafidz Wahdiansyah        | 124450064 | Ekstraksi BPS, WDI, dan WHO GHO beserta lineage                                                         | Integrator                    | Data dan lineage                         |
| Muhammad Syafiqful Falakh | 124450099 | Sprint Goal dan Log Sprint; kamus satuan BPS; tabel seri nasional utama dan pembanding serta pasangan rekonsiliasi; rancangan skema SQL Silver; benchmark waktu dan memori pandas                          | Koordinator        |  Integrasi dan rekonsiliasi; rancangan skema dan benchmark                         |

