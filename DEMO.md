# Skenario Demo Sprint 2 — Kelompok 2 (Data Saviors)

**Kasus:** Kasus 02 — Kematian Anak dan Ibu  
**Target Durasi:** 3–5 menit  
**Fokus Sprint 2:** Pembentukan lapisan Gold (panel provinsi, tabel nasional, tabel rekonsiliasi), pemuatan Silver dan Gold ke SQL DuckDB berkunci primer lewat `pipeline.py`, validasi otomatis, dan dokumentasi pada `reports/tim.md`.

---

## 1. Prasyarat Sebelum Demo
* Repositori lokal sudah tersinkronisasi dengan branch `main`.
* Virtual environment Python (`.venv`) aktif dan seluruh dependensi di `requirements.txt` terpasang.
* Seluruh 16 berkas di `data/raw/` cocok dengan `MANIFEST.csv`.
* Tab editor VS Code menyiapkan `reports/validasi.md` dan `reports/tim.md`.

---

## 2. Urutan Skenario Demo

### Tahap 1 — Posisi Repositori (20 detik)
Jalankan perintah berikut di terminal untuk menunjukkan commit terbaru yang diuji:

```powershell
git log -1 --oneline