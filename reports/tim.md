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

Snapshot data yang digunakan berasal dari periode 17–20 Oktober 2026. Penarikan ulang API dan perbandingan menyeluruh terhadap snapshot baru belum dapat dibuktikan dari artefak yang tersedia.

Hasil verifikasi `python pipeline.py` (`Validasi: LOLOS`) memastikan jumlah baris di `data/gold/capstone.duckdb` sama persis dengan berkas Parquet Silver dan Gold:

| Tabel SQL (`capstone.duckdb`) | Berkas Parquet Pembanding | Baris Parquet | Baris SQL | Status |
|:---|:---|---:|---:|:---|
| `silver` | `data/silver/silver.parquet` | 798 | 798 | Cocok |
| `panel_provinsi` | `data/gold/panel_provinsi.parquet` | 342 | 342 | Cocok |
| `tabel_nasional` | `data/gold/tabel_nasional_rekonsiliasi.parquet` | 317 | 317 | Cocok |
| `rekonsiliasi` | `data/gold/rekonsiliasi.parquet` | 305 | 305 | Cocok |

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

| Masalah                                | Temuan dan jumlah terdampak                                                                                                              | Keputusan                                                                                                                                 | Referensi    |
|:---------------------------------------|:-----------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------|:-------------|
| Standar wilayah                        | Data perlu diselaraskan dengan standar 38 provinsi, termasuk daerah otonomi baru Papua                                                   | Menggunakan kode wilayah BPS 2025; tidak menggunakan nama bebas atau standar 34 provinsi                                                  | K-001, K-002 |
| Kunci panel                            | Penggabungan berdasarkan nama wilayah atau tahun saja berisiko menghasilkan pasangan yang keliru                                         | Menggunakan kunci kode wilayah dan tahun                                                                                                  | K-003        |
| Metadata satuan                        | Metadata satuan beberapa berkas CSV/JSON tidak selalu terisi                                                                             | Menetapkan satuan berdasarkan judul dan definisi indikator; tidak mengubah jumlah baris                                                   | K-004–K-012  |
| Missing var1373 dan var1584 tahun 2012 | Masing-masing 5 provinsi tidak memiliki observasi: Kalimantan Utara, Papua Barat Daya, Papua Selatan, Papua Tengah, dan Papua Pegunungan | Dipertahankan sebagai missing; tidak diimputasi                                                                                           | K-013, K-014 |
| Missing var1541 tahun 2015–2019        | Empat provinsi baru di wilayah Papua tidak memiliki observasi pada setiap tahun                                                          | Tidak mengisi nilai kosong dengan nol atau interpolasi                                                                                    | K-015        |
| Data provinsi tahun 2017               | Nilai provinsi var1373 dan var1584 tidak dipublikasikan; yang tersedia hanya nilai nasional                                              | Tidak dianggap sebagai kegagalan ekstraksi atau nilai nol                                                                                 | K-016        |
| Kandidat outlier var1373               | Papua 2012 = 115 dan Papua Barat 2012 = 109; keduanya melewati batas atas IQR 92                                                         | Dipertahankan karena sesuai dengan JSON mentah                                                                                            | K-017, K-018 |
| Kandidat outlier var1584               | Papua Barat 2012 = 74; melewati batas atas IQR 71,5                                                                                      | Dipertahankan karena sesuai dengan JSON mentah                                                                                            | K-019        |
| Perubahan tahunan var1541              | Diperiksa lima perubahan tahunan terbesar; belum ditemukan bukti meyakinkan adanya patahan struktural                                    | Tidak melakukan koreksi nilai                                                                                                             | K-020        |
| Duplikasi dan revisi                   | Satu snapshot tersedia untuk setiap sumber; belum cukup bukti untuk mengidentifikasi revisi antar-snapshot                               | Tidak menghapus baris hanya karena nilai sama; perbedaan antar-snapshot perlu diperiksa sebagai kemungkinan revisi apabila arsip tersedia | K-021        |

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

### Pemeriksaan yang telah dilakukan

Transformasi Data Silver dilakukan melalui modul `src/silver/__init__.py` dan menghasilkan berkas `data/silver/silver.parquet`.

Pemeriksaan skema dilakukan menggunakan perintah:

```powershell
python -m src.common.skema data/silver/silver.parquet
```

Hasil pemeriksaan menunjukkan status **LOLOS**, dengan rincian:

| Pemeriksaan | Hasil |
|:--|--:|
| Status pemeriksaan skema | LOLOS |
| Jumlah baris Silver | 798 |
| Jumlah seri indikator | 9 |
| Jumlah wilayah | 35 |
| Jumlah berkas sumber | 10 |

Pemeriksaan transformasi juga mencakup kelengkapan kolom sesuai skema, tipe data, keunikan kunci, serta pencocokan informasi lineage dengan MANIFEST.

Pemeriksaan hierarki indikator kematian balita dan bayi pada 35 pasangan data seri utama BPS menghasilkan 0 pelanggaran.

### Aturan validasi

Aturan validasi yang digunakan dan direncanakan mencakup:

1. Rentang nilai logis sesuai satuan indikator.
2. Batas bawah tidak melebihi batas atas untuk data WHO yang memiliki interval.
3. Nilai kematian balita tidak lebih kecil daripada nilai kematian bayi pada wilayah dan periode yang sama.
4. Keunikan kunci Silver.
5. Konsistensi satuan.
6. Missing tidak boleh diubah menjadi nol atau diisi melalui interpolasi tanpa penanda.

### Keterbatasan validasi dan reproduksibilitas

Pemeriksaan skema standar Silver telah berhasil dilakukan. Namun, validasi lanjutan Silver dan Gold menggunakan Pandera atau Great Expectations belum dapat dinyatakan selesai sebelum implementasinya tersedia dan hasil pengujiannya diperoleh.

Reproduksibilitas pipeline secara keseluruhan dari kondisi awal atau clean clone juga masih perlu dibuktikan. Pengujian transformasi Silver dan pemeriksaan skema sudah berhasil dilakukan, tetapi hal tersebut belum otomatis membuktikan seluruh pipeline dapat dijalankan dari awal hingga akhir.

Perbandingan kinerja pandas dengan DuckDB atau Dask belum dilakukan sehingga belum ada hasil benchmark yang dapat dilaporkan.

Keterbatasan lainnya meliputi belum tersedianya pemeriksaan revisi antar-snapshot dan keterbatasan data provinsi pada beberapa periode.


## Pembagian kerja

| Anggota                   | NIM       | Komponen                                                                                                | Tugas sampingan                                 | Bagian laporan yang ditulis              |
|:--------------------------|:----------|:--------------------------------------------------------------------------------------------------------|:------------------------------------------------|:-----------------------------------------|
| Pramudya Wibowo           | 121450030 | Validasi Silver dan Gold, dokumentasi data dictionary                                                   | Reproduksi & Demo | Validasi dan reproduksibilitas           |
| Audina Fitria             | 124450038 | Metadata satuan, periode, SDG; pemeriksaan Silver; profil masalah data                                  | Analis Utama dan transformasi        | Data dan lineage; masalah data           |
| Teresa Christiani Purba   | 124450046 | Profil seri BPS dan pembanding nasional, kelengkapan panel 38 provinsi, pemeriksaan outlier dan patahan | Penjaga Data & Evaluasi                            | Masalah data; integrasi dan rekonsiliasi |
| Hafidz Wahdiansyah        | 124450064 | Ekstraksi BPS, WDI, dan WHO GHO beserta lineage                                                         | Integrator                    | Data dan lineage                         |
| Muhammad Syafiqful Falakh | 124450099 | Sprint Goal dan Log Sprint; kamus satuan BPS; tabel seri nasional utama dan pembanding serta pasangan rekonsiliasi; rancangan skema SQL Silver; benchmark waktu dan memori pandas                          | Koordinator        |  Integrasi dan rekonsiliasi; rancangan skema dan benchmark                         |

