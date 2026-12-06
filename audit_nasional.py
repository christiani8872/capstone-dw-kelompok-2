import pandas as pd

def audit_tabel_nasional():
    print("=== AUDIT TABEL NASIONAL (KARTU #27) ===\n")
    
    # 1. Tunjukkan jalur pipeline
    print("1. JALUR PIPELINE:")
    print("pipeline.py -> src/gold/__init__.py (jalankan) -> src/gold/tabel_nasional.py (buat_tabel_nasional)")
    print("Output tersimpan di: data/gold/nasional.parquet\n")
    
    # Baca file hasil
    df = pd.read_parquet("data/gold/nasional.parquet")
    
    # 2. Jelaskan status per seri
    print("2. STATUS AGREGASI PER SERI:")
    # Ambil seri unik
    daftar_seri = df['seri'].unique()
    
    for seri in daftar_seri:
        df_seri = df[df['seri'] == seri]
        # Cek asal angka (apakah ada kata 'Agregat' atau 'Indonesia')
        status = df_seri['asal_angka'].iloc[0]
        print(f"   - Seri {seri:<15} : {status}")
    
    print("\n3. DAFTAR SELURUH SERI DI TABEL NASIONAL:")
    # Hitung jumlah baris per seri
    hitung_seri = df.groupby(['seri', 'tipe_seri']).size().reset_index(name='jumlah_baris')
    print(hitung_seri.to_string(index=False))
    
    print("\n4. SAMPEL DATA NASIONAL (1 baris per seri):")
    sampel = df.groupby('seri').head(1)
    print(sampel[['tahun', 'seri', 'nilai_nasional', 'asal_angka']].to_string(index=False))

if __name__ == "__main__":
    audit_tabel_nasional()
