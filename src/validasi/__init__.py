"""Tahap 8 — Validasi Silver dan Gold."""

from pathlib import Path

import pandas as pd

from src.common.manifest import baca
from src.common.skema import periksa_silver


ROOT = Path(__file__).resolve().parents[2]
LAPORAN = ROOT / "reports" / "validasi.md"


def jalankan(silver, gold):
    """Validasi Silver dan tiga tabel Gold."""

    temuan = []

    def cek_kolom(df, kolom, nama):
        kurang = [k for k in kolom if k not in df.columns]
        if kurang:
            temuan.append(f"{nama}: kolom wajib tidak ada: {kurang}")
            return False
        return True

    def cek_tidak_kosong(df, nama):
        if df.empty:
            temuan.append(f"{nama}: tabel kosong")
            return False
        return True

    def cek_kunci(df, kunci, nama):
        if all(k in df.columns for k in kunci):
            jumlah = int(df.duplicated(kunci).sum())
            if jumlah:
                temuan.append(
                    f"{nama}: {jumlah} duplikasi pada kunci {kunci}"
                )

    # 1. Validasi Silver dengan pemeriksa skema starter.
    try:
        manifest = baca()
        hasil_skema = periksa_silver(silver, manifest)
    except Exception as e:
        hasil_skema = [f"Gagal menjalankan pemeriksa skema: {e}"]

    for masalah in hasil_skema:
        temuan.append(f"Silver: {masalah}")

    # 2. Validasi panel provinsi.
    panel = gold["panel_provinsi"]

    kolom_panel = [
        "seri_kode",
        "wilayah_kode",
        "periode",
        "nilai",
        "flag_outlier",
        "flag_patahan",
        "catatan_patahan",
    ]

    if cek_kolom(panel, kolom_panel, "Panel provinsi"):
        cek_tidak_kosong(panel, "Panel provinsi")
        cek_kunci(
            panel,
            ["seri_kode", "periode", "wilayah_kode"],
            "Panel provinsi",
        )

        if panel["flag_outlier"].isna().any():
            temuan.append("Panel provinsi: flag_outlier memiliki nilai kosong")

        if panel["flag_patahan"].isna().any():
            temuan.append("Panel provinsi: flag_patahan memiliki nilai kosong")

        jumlah_outlier = int(panel["flag_outlier"].sum())

        if jumlah_outlier != 3:
            temuan.append(
                "Panel provinsi: jumlah outlier yang ditandai "
                f"{jumlah_outlier}, seharusnya 3 berdasarkan catatan Sprint 1"
            )

    # 3. Validasi tabel nasional long.
    nasional = gold["rekonsiliasi_nasional"]

    kolom_nasional = [
        "sumber",
        "seri_kode",
        "periode",
        "nilai",
        "flag_outlier",
        "flag_patahan",
        "catatan_patahan",
    ]

    if cek_kolom(nasional, kolom_nasional, "Rekonsiliasi nasional"):
        cek_tidak_kosong(nasional, "Rekonsiliasi nasional")
        cek_kunci(
            nasional,
            ["sumber", "seri_kode", "periode"],
            "Rekonsiliasi nasional",
        )

        if nasional["flag_outlier"].isna().any():
            temuan.append(
                "Rekonsiliasi nasional: flag_outlier memiliki nilai kosong"
            )

        if nasional["flag_patahan"].isna().any():
            temuan.append(
                "Rekonsiliasi nasional: flag_patahan memiliki nilai kosong"
            )

    # 4. Validasi tabel nasional wide.
    wide = gold["nasional_periode_x_seri"]

    if cek_kolom(wide, ["periode"], "Nasional wide"):
        cek_tidak_kosong(wide, "Nasional wide")
        cek_kunci(wide, ["periode"], "Nasional wide")

    # 5. Tulis laporan validasi.
    # 5. Validasi khusus Gold dan rekonsiliasi.
    aturan = {}

    # G01: Kunci panel Gold harus unik.
    aturan["G01"] = (
        int(panel.duplicated(
            ["wilayah_kode", "periode", "seri_kode"]
        ).sum()) == 0
    )

    # G02: Satu indikator hanya memiliki satu satuan.
    if "satuan" in panel.columns:
        jumlah_satuan = panel.groupby("seri_kode")["satuan"].nunique(
            dropna=False
        )
        aturan["G02"] = bool((jumlah_satuan == 1).all())
    else:
        aturan["G02"] = False

    # G03: Setiap nilai panel Gold harus memiliki pasangan di Silver.
    try:
        kunci = ["wilayah_kode", "periode", "seri_kode"]
        teramati = panel[panel["nilai"].notna()].copy()

        sumber = silver[
            silver["sumber"].eq("BPS")
            & silver["seri_kode"].isin(
                ["var1373", "var1584", "var1541"]
            )
            & silver["wilayah_kode"].astype(str).ne("9999")
            & silver["_berkas_raw"].str.lower().str.endswith(
                ".json", na=False
            )
        ].copy()

        for kolom in kunci:
            teramati[kolom] = teramati[kolom].astype(str)
            sumber[kolom] = sumber[kolom].astype(str)

        cocok = teramati[kunci + ["nilai"]].merge(
            sumber[kunci + ["nilai"]],
            on=kunci,
            how="left",
            suffixes=("_gold", "_silver"),
            indicator=True,
            validate="one_to_one",
        )

        aturan["G03"] = bool(
            (
                cocok["_merge"].eq("both")
                & (
                    (cocok["nilai_gold"] - cocok["nilai_silver"]).abs()
                    <= 1e-9
                )
            ).all()
        )
    except Exception:
        aturan["G03"] = False

    # R01: Setiap rekonsiliasi berpasangan memiliki kategori resmi.
    kategori_resmi = {
        "definisi berbeda",
        "metode berbeda",
        "vintage berbeda",
        "cakupan berbeda",
        "belum terjelaskan",
    }

    try:
        rek = gold["rekonsiliasi"]
        berpasangan = rek[
            rek["status_pasangan"].eq("berpasangan")
        ]
        aturan["R01"] = bool(
            berpasangan["kategori_penjelasan"]
            .isin(kategori_resmi).all()
        )
    except Exception:
        aturan["R01"] = False

    for kode, lolos in aturan.items():
        if not lolos:
            temuan.append(f"{kode}: pemeriksaan tidak lolos")

    aturan_validasi = len(aturan)
    aturan_lolos = sum(aturan.values())

    LAPORAN.parent.mkdir(parents=True, exist_ok=True)

    if temuan:
        status = "GAGAL"
    else:
        status = "LOLOS"

    isi = [
        "# Laporan Validasi Silver dan Gold",
        "",
        f"**Status: {status}**",
        "",
        f"- Baris Silver: {len(silver)}",
        f"- Baris panel provinsi: {len(panel)}",
        f"- Baris rekonsiliasi nasional: {len(nasional)}",
        f"- Baris nasional wide: {len(wide)}",
        "",
        "## Pemeriksaan",
        "",
    ]

    if temuan:
        isi.extend(["Pemeriksaan menemukan masalah:", ""])
        isi.extend([f"- {t}" for t in temuan])
    else:
        isi.append("Semua pemeriksaan yang diterapkan berhasil.")

    LAPORAN.write_text(
        "\n".join(isi) + "\n",
        encoding="utf-8",
    )

    print(f"Validasi: {status}")
    print(f"Laporan disimpan: {LAPORAN}")

    if temuan:
        raise ValueError(
            "Validasi menemukan masalah. "
            f"Periksa laporan: {LAPORAN}"
        )

    return {
        "status": status,
        "jumlah_temuan": len(temuan),
        "aturan_validasi": aturan_validasi,
        "aturan_lolos": aturan_lolos,
    }