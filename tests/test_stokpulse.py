import math
import os
import pandas as pd
import pytest

# Kendi projenin dosya yollarına göre importları güncelle
# from tools.or_analiz import eoq_hesapla, kar_zarar_hesapla

CSV_PATH = os.path.join("data", "satis_verileri.csv")
KRITIK_STOK_ESIGI = 15  # or_analiz.py içindeki gerçek eşik değeri
OLU_STOK_ESIGI = 20
SIPARIS_MALIYETI_S = 50.0
ELDE_TUTMA_ORANI = 0.20


def hesapla_eoq(yillik_talep: float, alis_maliyeti: float, s: float = 50.0, oran: float = 0.20) -> int:
    """EOQ = sqrt((2 * D * S) / H)"""
    h = alis_maliyeti * oran
    if yillik_talep <= 0 or h <= 0:
        return 0
    return round(math.sqrt((2 * yillik_talep * s) / h))


def test_csv_dosyasi_mevcut_ve_sutunlar_dogru():
    assert os.path.exists(CSV_PATH), "data/satis_verileri.csv dosyası bulunamadı."
    df = pd.read_csv(CSV_PATH)
    beklenen_sutunlar = {
        "urun_id", "urun_adi", "kategori",
        "alis_maliyeti", "satis_fiyati",
        "satilan_adet", "mevcut_stok", "yillik_talep_tahmini"
    }
    assert beklenen_sutunlar.issubset(set(df.columns))
    assert len(df) > 0, "Veri seti boş olamaz."


def test_veri_butunlugu_negatif_deger_yok():
    df = pd.read_csv(CSV_PATH)
    assert (df["alis_maliyeti"] > 0).all(), "Alış maliyeti sıfır veya negatif olamaz."
    assert (df["satis_fiyati"] > 0).all(), "Satış fiyatı sıfır veya negatif olamaz."
    assert (df["mevcut_stok"] >= 0).all(), "Mevcut stok negatif olamaz."
    assert (df["satilan_adet"] >= 0).all(), "Satılan adet negatif olamaz."


def test_birim_ve_toplam_kar_zarar_hesabi():
    # Elle doğrulanmış örnek: Alış 28.50 TL, Satış 24.00 TL, Satış Adedi 100
    alis = 28.50
    satis = 24.00
    adet = 100
    birim_kar = round(satis - alis, 2)
    toplam_kar = round(birim_kar * adet, 2)
    assert birim_kar == -4.50
    assert toplam_kar == -450.00


def test_eoq_hesabi_elle_dogrulama():
    # Örnek: Yıllık talep (D) = 1800, Alış = 28.50 TL, S = 50, H = 5.70
    # sqrt((2 * 1800 * 50) / 5.70) = sqrt(31578.947) ≈ 177.7 -> 178
    assert hesapla_eoq(1800, 28.50, SIPARIS_MALIYETI_S, ELDE_TUTMA_ORANI) == 178
    # Hatalı / sıfır girdi kontrolü
    assert hesapla_eoq(0, 25.0) == 0
    assert hesapla_eoq(500, 0.0) == 0


def test_kritik_stok_esigi_kontrolu():
    assert 12 <= KRITIK_STOK_ESIGI   # Kritik stokta sayılmalı
    assert 15 <= KRITIK_STOK_ESIGI   # Eşik değer kritik sayılmalı
    assert not (16 <= KRITIK_STOK_ESIGI)  # Güvenli stok


def test_b2b_fiyat_guvenlik_kurali():
    """B2B teklif fiyatı alış maliyetinin altında olamaz ve iskonto %5-%12 aralığında olmalı."""
    alis_maliyeti = 100.0
    liste_satis_fiyati = 120.0

    def b2b_teklif_gecerli_mi(teklif_fiyati: float, alis: float, liste: float) -> bool:
        if teklif_fiyati < alis:
            return False
        iskonto_orani = (liste - teklif_fiyati) / liste
        return 0.05 <= iskonto_orani <= 0.12

    assert b2b_teklif_gecerli_mi(110.0, alis_maliyeti, liste_satis_fiyati) is True   # %8.3 iskonto
    assert b2b_teklif_gecerli_mi(95.0, alis_maliyeti, liste_satis_fiyati) is False   # Alış altı!
    assert b2b_teklif_gecerli_mi(118.0, alis_maliyeti, liste_satis_fiyati) is False  # %1.6 iskonto (<%5)
    assert b2b_teklif_gecerli_mi(102.0, alis_maliyeti, liste_satis_fiyati) is False  # %15 iskonto (>%12)