# 🛒 StokPulse — Perakende Karar Destek Sistemi

**StokPulse**, küçük ve orta ölçekli yerel işletmelerin stok takibi, kâr-zarar analizi, ABC/Pareto (80/20) kârlılık sınıflandırması, Ekonomik Sipariş Miktarı (EOQ) hesaplaması ve B2B satış süreçlerini **Yöneylem Araştırması (OR)**, **Düzeltici RAG (CRAG)** ve **AutoGen Çoklu Ajan** mimarisiyle tek bir web uygulamasında birleştiren karar destek sistemidir.

---

## 🚀 Öne Çıkan Özellikler

* **Hibrit Deterministik Mimari:** Tüm kâr/zarar, kritik stok (`Stok ≤ 15`), ABC/Pareto (80/20) ve EOQ hesaplamaları Python (`tools/or_analiz.py` ve `app.py`) katmanında kesin formüllerle yapılır; yapay zekâ ajanları bu doğrulanmış verileri yorumlar.
* **Çoklu Veri Seti Desteği:** Sol menüden **Ana Mağaza (78 Ürün)** (`data/satis_verileri.csv`) ve **Test Mağaza 2 (30 Ürün)** (`data/satis_verileri_2.csv`) arasında tek tıkla geçiş yapılabilir.
* **Otonom Çoklu Ajan Ekibi (AutoGen):** `Veri_Analisti`, `Satis_Stratejisti`, `Orkestrator` ve `B2B_Satis_Temsilcisi` ajanları canlı mağaza verisiyle çalışır; istemlerde sabit ürün adı bulunmaz.
* **Düzeltici RAG (CRAG):** 30 kaynaklı kuraldan oluşan ChromaDB vektör bilgi tabanı (ve yedek anahtar kelime arama motoru) ile perakende stratejilerini getirir; gerektiğinde Tavily web araması ile destekler ve kaynak URL'lerini gösterir.
* **B2B Fiyat Güvenlik Kontrolü:** Ajanın ürettiği toptan teklifler Python katmanında (`_b2b_fiyat_kontrolu`) denetlenir; alış maliyetinin altındaki fiyat önerileri engellenir.
* **KVKK Uyumlu İletişim & Harita Modülü:** B2B başvuru formunda aydınlatma metni, 6 aylık saklama süresi bilgisi ve zorunlu onay kutusu yer alır; web aramasından çıkarılan telefon/e-posta bilgileri kaynak metinde otomatik doğrulanır.

---

## 📂 Proje Klasör Yapısı

```text
StokPulse/
├── app.py                        # Streamlit web arayüzü (10 modül + ABC/Pareto)
├── agents/
│   └── ekip.py                   # AutoGen çoklu ajan akışı ve Python doğrulama katmanı
├── tools/
│   ├── or_analiz.py              # Kâr-zarar, EOQ ve kritik stok hesaplamaları
│   └── crag_retriever.py         # 30 kaynaklı CRAG bilgi tabanı ve yedek arama
├── data/
│   ├── satis_verileri.csv        # Ana mağaza veri seti (78 ürün)
│   ├── satis_verileri_2.csv      # İkinci test mağaza veri seti (30 ürün)
│   └── firma_iletisim.csv        # İlk B2B kaydında otomatik oluşur
├── tests/
│   ├── test_stokpulse.py         # OR, EOQ, CSV ve B2B fiyat birim testleri (pytest)
│   └── test_crag_hitk.py         # 15 soruluk CRAG Hit@3 değerlendirme testi
├── requirements.txt              # UTF-8 kodlamalı bağımlılıklar
└── README.md