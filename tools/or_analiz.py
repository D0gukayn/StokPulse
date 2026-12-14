import pandas as pd
import numpy as np

def _veriyi_oku_ve_temizle(dosya_yolu: str) -> pd.DataFrame:
    df = pd.read_csv(dosya_yolu)
    for col in ["alis_maliyeti", "satis_fiyati", "satilan_adet", "mevcut_stok", "yillik_talep_tahmini"]:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(" ", "").str.strip(), errors="coerce")
    df["birim_kar"] = df["satis_fiyati"] - df["alis_maliyeti"]
    df["toplam_net_kar"] = (df["birim_kar"] * df["satilan_adet"]).round(2)
    return df

def zarar_eden_urunleri_bul(dosya_yolu: str = "data/satis_verileri.csv") -> str:
    """Satış verilerini analiz eder; zarar eden ürünleri, en çok kâr getirenleri ve stoğu kritik düşenleri raporlar."""
    df = _veriyi_oku_ve_temizle(dosya_yolu)
    rapor = []

    # 1. Zarar eden ürünler
    zarar_edenler = df[df["toplam_net_kar"] < 0]
    if zarar_edenler.empty:
        rapor.append("1) Zarar Eden Ürün Durumu: Mağazada zarar eden ürün yok (Tüm ürünler kârlı).")
    else:
        liste = [
            f"- {r['urun_adi']}: Alış {r['alis_maliyeti']} TL, Satış {r['satis_fiyati']} TL, Zarar {r['toplam_net_kar']} TL"
            for _, r in zarar_edenler.iterrows()
        ]
        rapor.append("1) Zarar Eden Ürünler:\n" + "\n".join(liste))

    # 2. En çok net kâr getiren ilk 5 ürün
    en_karlilar = df.sort_values(by="toplam_net_kar", ascending=False).head(5)
    kar_liste = [
        f"- {r['urun_adi']} ({r['kategori']}): Satılan {int(r['satilan_adet'])} adet, Net Kâr {r['toplam_net_kar']} TL, Mevcut Stok {int(r['mevcut_stok'])}"
        for _, r in en_karlilar.iterrows()
    ]
    rapor.append("2) En Çok Net Kâr Getiren İlk 5 Ürün:\n" + "\n".join(kar_liste))

    # 3. Stoğu kritik seviyede azalan ürünler (mevcut stok <= 15)
    kritik_stok = df[df["mevcut_stok"] <= 15].sort_values(by="mevcut_stok", ascending=True)
    if not kritik_stok.empty:
        stok_liste = [
            f"- {r['urun_adi']}: Mevcut Stok {int(r['mevcut_stok'])} adet (Aylık Satış: {int(r['satilan_adet'])} adet)"
            for _, r in kritik_stok.iterrows()
        ]
        rapor.append("3) Stoğu Kritik Seviyede Azalan Ürünler (Stok <= 15):\n" + "\n".join(stok_liste))

    return "\n\n".join(rapor)

def eoq_ve_stok_analizi(urun_adi: str, dosya_yolu: str = "data/satis_verileri.csv") -> str:
    """Belirtilen ürün için Ekonomik Sipariş Miktarı (EOQ) hesaplar."""
    df = _veriyi_oku_ve_temizle(dosya_yolu)
    urun = df[df["urun_adi"].str.contains(urun_adi, case=False, na=False)]
    
    if urun.empty:
        return f"'{urun_adi}' adlı ürün veri setinde bulunamadı."
    
    row = urun.iloc[0]
    yillik_talep = row["yillik_talep_tahmini"]
    siparis_maliyeti = 50.0
    elde_tutma_maliyeti = row["alis_maliyeti"] * 0.20
    
    eoq = np.sqrt((2 * yillik_talep * siparis_maliyeti) / elde_tutma_maliyeti)
    return (
        f"{row['urun_adi']} -> Yıllık Talep: {int(yillik_talep)} adet | "
        f"Mevcut Stok: {int(row['mevcut_stok'])} adet | Optimal Sipariş Miktarı (EOQ): {round(eoq)} adet."
    )