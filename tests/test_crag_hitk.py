import pytest
from tools.crag_retriever import strateji_bilgisi_getir

# 15 soruluk değerlendirme seti: (sorgu, beklenen_anahtar_kelimeler)
DEGERLENDIRME_SETI = [
    ("zarar eden urunler zarar lideri loss leader stratejisi", ["zarar", "loss leader"]),
    ("psikolojik fiyatlandirma 9.90 29.90 algi", ["psikolojik", "fiyat"]),
    ("eoq ekonomik siparis miktari formulu stok", ["eoq", "sipariş"]),
    ("olu stok hareketsiz urun eritme kampanya", ["ölü stok", "hareketsiz"]),
    ("capraz satis bundling paketleme yuksek kar", ["çapraz", "bundl", "paket"]),
    ("kritik stok esigi emniyet stogu yok satma", ["kritik", "stok"]),
    ("b2b toptan iskonto orani alis maliyeti altinda satis", ["iskonto", "b2b", "maliyet"]),
    ("abc analizi pareto 80 20 karlilik", ["abc", "pareto"]),
    ("kar marji dusuk urun fiyat revizyonu", ["marj", "fiyat"]),
    ("mevsimsel talep tahmini stok planlama", ["talep", "stok"]),
    ("raf yerlesimi ve one cikarma promosyon", ["raf", "promosyon"]),
    ("tedarikci siparis maliyeti elde tutma maliyeti", ["sipariş", "elde tutma"]),
    ("nakit akisi bagli sermaye stok devir", ["sermaye", "nakit", "devir"]),
    ("perakende indirim kampanyasi sepet ortalamasi", ["indirim", "sepet"]),
    ("musteri sadakati ve temel gida fiyat algisi", ["müşteri", "fiyat"]),
]


def test_crag_hit_at_3():
    """CRAG bilgi tabanının sorulan sorgulara alakalı kural getirip getirmediğini (Hit@3) ölçer."""
    basarili_sayisi = 0

    for sorgu, beklenen_kelimeler in DEGERLENDIRME_SETI:
        sonuc = str(strateji_bilgisi_getir(sorgu)).lower()
        # Beklenen anahtar kelimelerden en az biri getirilen ilk 3 sonuç metninde geçmeli
        if any(k.lower() in sonuc for k in beklenen_kelimeler):
            basarili_sayisi += 1

    hit_orani = basarili_sayisi / len(DEGERLENDIRME_SETI)
    print(f"\nCRAG Hit@3 Sonucu: {basarili_sayisi}/{len(DEGERLENDIRME_SETI)} (%{hit_orani * 100:.1f})")

    # En az %80 başarı eşiği beklenir
    assert hit_orani >= 0.80, f"Hit@3 eşik altında kaldı: %{hit_orani * 100:.1f}"