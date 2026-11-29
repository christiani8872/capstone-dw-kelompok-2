
"""Tahap 8 — Validasi dan dokumentasi Silver."""

from pathlib import Path
import pandas as pd

from src.common.skema import KOLOM, KUNCI, periksa_silver


def validasi_v01(silver):
    """Memeriksa batas logis nilai berdasarkan satuan."""
    batas = {
        "persen": (0, 100),
        "per_1000_kelahiran_hidup": (0, 1000),
        "per_100000_kelahiran_hidup": (0, 100000),
    }

    pelanggaran = []

    for satuan, (bawah, atas) in batas.items():
        bagian = silver[silver["satuan"] == satuan]
        salah = bagian[
            (bagian["nilai"] < bawah) |
            (bagian["nilai"] > atas)
        ]

        if not salah.empty:
            pelanggaran.append(
                f"{len(salah)} nilai di luar batas satuan {satuan}"
            )

    satuan_tidak_dikenal = (
        set(silver["satuan"].dropna()) - set(batas)
    )

    if satuan_tidak_dikenal:
        pelanggaran.append(
            f"Satuan belum memiliki aturan batas: {sorted(satuan_tidak_dikenal)}"
        )

    return pelanggaran


def validasi_v03(silver):
    """Memeriksa kematian balita tidak lebih kecil dari kematian bayi."""
    bps = silver[silver["sumber"] == "BPS"]

    balita = bps[bps["seri_kode"] == "var1373"]
    bayi = bps[bps["seri_kode"] == "var1584"]

    kunci = ["wilayah_kode", "periode", "rincian"]

    pasangan = balita.merge(
        bayi,
        on=kunci,
        suffixes=("_balita", "_bayi"),
        how="inner"
    )

    salah = pasangan[
        pasangan["nilai_balita"] < pasangan["nilai_bayi"]
    ]

    if not salah.empty:
        return [
            f"{len(salah)} pasangan memiliki angka kematian balita "
            "lebih kecil daripada kematian bayi"
        ]

    return []


def validasi_v04(silver):
    """Memeriksa keunikan kunci Silver."""
    duplikat = silver.duplicated(KUNCI).sum()

    if duplikat:
        return [f"{duplikat} baris memiliki kunci duplikat"]

    return []


def validasi_v05(silver):
    """Memeriksa konsistensi satuan dalam setiap seri."""
    jumlah_satuan = (
        silver.groupby(["sumber", "seri_kode"])["satuan"]
        .nunique()
    )

    tidak_konsisten = jumlah_satuan[jumlah_satuan != 1]

    if not tidak_konsisten.empty:
        return [
            f"{len(tidak_konsisten)} seri memiliki satuan "
            "kosong atau tidak konsisten"
        ]

    return []

def validasi_v02(path_who="data/silver/who_ekstrak.parquet"):
    """Memeriksa konsistensi nilai dan interval estimasi WHO."""
    path = Path(path_who)

    if not path.exists():
        return None

    who = pd.read_parquet(path)

    kolom = {"nilai", "nilai_bawah", "nilai_atas"}
    if not kolom.issubset(who.columns):
        return [
            "File ekstraksi WHO tidak memiliki kolom interval yang diperlukan"
        ]

    # Hanya baris yang memiliki kedua batas interval
    interval = who.dropna(
        subset=["nilai_bawah", "nilai_atas"]
    ).copy()

    batas_salah = interval[
        interval["nilai_bawah"] > interval["nilai_atas"]
    ]

    nilai_salah = interval[
        (interval["nilai"] < interval["nilai_bawah"]) |
        (interval["nilai"] > interval["nilai_atas"])
    ]

    pelanggaran = []

    if not batas_salah.empty:
        pelanggaran.append(
            f"{len(batas_salah)} baris memiliki batas bawah lebih besar dari batas atas"
        )

    if not nilai_salah.empty:
        pelanggaran.append(
            f"{len(nilai_salah)} nilai utama berada di luar interval WHO"
        )

    return pelanggaran


def validasi_g01(gold):
    """G01: Memeriksa keunikan kunci panel Gold."""
    panel = gold["panel_provinsi"]
    kunci = ["wilayah_kode", "periode", "seri_kode"]

    duplikat = panel.duplicated(kunci).sum()

    if duplikat:
        return [f"{duplikat} baris memiliki kunci panel duplikat"]

    return []


def validasi_g02(gold):
    """G02: Memeriksa konsistensi satuan setiap indikator."""
    panel = gold["panel_provinsi"]

    jumlah = panel.groupby("seri_kode")["satuan"].nunique(
        dropna=False
    )

    salah = jumlah[jumlah != 1]

    if not salah.empty:
        return [
            f"{len(salah)} indikator memiliki satuan kosong "
            "atau tidak konsisten"
        ]

    return []


def validasi_g03(silver, gold):
    """G03: Memeriksa nilai Gold terhadap observasi Silver."""
    panel = gold["panel_provinsi"]
    kunci = ["wilayah_kode", "periode", "seri_kode"]

    gold_teramati = panel[panel["nilai"].notna()].copy()

    observasi = silver[
        silver["sumber"].eq("BPS")
        & silver["seri_kode"].isin(["var1373", "var1584", "var1541"])
        & silver["wilayah_kode"].astype(str).ne("9999")
        & silver["_berkas_raw"].str.lower().str.endswith(".json")
    ].copy()

    for kolom in kunci:
        gold_teramati[kolom] = gold_teramati[kolom].astype(str)
        observasi[kolom] = observasi[kolom].astype(str)

    hasil = gold_teramati[kunci + ["nilai"]].merge(
        observasi[kunci + ["nilai"]],
        on=kunci,
        how="left",
        suffixes=("_gold", "_silver"),
        indicator=True,
        validate="one_to_one"
    )

    salah = hasil[
        hasil["_merge"].ne("both")
        | (
            (hasil["nilai_gold"] - hasil["nilai_silver"]).abs()
            > 1e-9
        )
    ]

    if not salah.empty:
        return [
            f"{len(salah)} nilai Gold tidak cocok dengan Silver"
        ]

    return []


def validasi_r01(gold):
    """R01: Memeriksa kategori setiap pasangan rekonsiliasi."""
    rek = gold["rekonsiliasi"]

    kategori_resmi = {
        "definisi berbeda",
        "metode berbeda",
        "vintage berbeda",
        "cakupan berbeda",
        "belum terjelaskan",
    }

    berpasangan = rek[
        rek["status_pasangan"].eq("berpasangan")
    ]

    salah = berpasangan[
        ~berpasangan["kategori_penjelasan"].isin(kategori_resmi)
    ]

    if not salah.empty:
        return [
            f"{len(salah)} baris berpasangan tidak memiliki kategori resmi"
        ]

    return []



def jalankan(silver, gold):
    """Menjalankan validasi Silver, Gold, dan rekonsiliasi."""

    aturan = {
        "V01": validasi_v01(silver),
        "V02": validasi_v02(),
        "V03": validasi_v03(silver),
        "V04": validasi_v04(silver),
        "V05": validasi_v05(silver),
        "G01": validasi_g01(gold),
        "G02": validasi_g02(gold),
        "G03": validasi_g03(silver, gold),
        "R01": validasi_r01(gold),
    }

    aturan_validasi = 0
    aturan_lolos = 0

    print("\n=== HASIL VALIDASI ===")

    for kode, hasil in aturan.items():
        if hasil is None:
            print(f"[LEWATI] {kode}: data tidak tersedia")
            continue

        aturan_validasi += 1

        if not hasil:
            aturan_lolos += 1
            print(f"[LOLOS] {kode}")
        else:
            print(f"[GAGAL] {kode}")
            for pesan in hasil:
                print(f"  - {pesan}")

    print(
        f"\nRingkasan: {aturan_lolos}/{aturan_validasi} aturan lolos."
    )

    return {
        "aturan_validasi": aturan_validasi,
        "aturan_lolos": aturan_lolos,
    }



