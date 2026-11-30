# \# Laporan Validasi Silver dan Gold — Sprint 2

# 

# \## Ringkasan data

# 

# | Komponen | Jumlah baris |

# |---|---:|

# | Silver | 798 |

# | Panel provinsi | 342 |

# | Rekonsiliasi nasional | 317 |

# | Tabel nasional wide | 74 |

# 

# \## Hasil validasi

# 

# Berdasarkan `results/121450030/metrics.json`:

# 

# | Metrik | Hasil |

# |---|---:|

# | Jumlah aturan validasi | 4 |

# | Aturan yang lolos | 4 |

# | Status berdasarkan metrik | LOLOS |

# 

# \## Aturan validasi Gold dan rekonsiliasi

# 

# Aturan yang menjadi cakupan card #30:

# 

# 1\. Keunikan kunci panel Gold.

# 2\. Konsistensi satu indikator dengan satu satuan.

# 3\. Setiap baris Gold berpasangan dalam rekonsiliasi memiliki kategori.

# 4\. Pelaksanaan validasi melalui pipeline dengan pemanggilan `validasi.jalankan(silver, gold)`.

# 

# \## Bukti dan keterlacakan

# 

# \- Implementasi: `src/validasi/\_\_init\_\_.py`

# \- Metrik: `results/121450030/metrics.json`

# \- Eksekusi pipeline: `python pipeline.py`

# 

# \## Catatan

# 

# Metrik mencatat 4 aturan validasi dan 4 aturan lolos. Rincian status per aturan perlu merujuk pada keluaran eksekusi validasi.

