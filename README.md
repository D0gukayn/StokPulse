# StokPulse — Perakende Karar Destek ve Stok Analiz Sistemi

**StokPulse**, küçük ve orta ölçekli yerel işletmelerin envanter takibini, ürün bazlı kâr-zarar analizini, Ekonomik Sipariş Miktarı (EOQ) hesaplamalarını ve yapay zekâ destekli strateji önerilerini tek bir web arayüzünde sunan Python / Streamlit uygulamasıdır.

> **T.C. Trakya Üniversitesi — Yusuf Çapraz Uygulamalı Bilimler Yüksekokulu**  
> Bilişim Sistemleri ve Teknolojileri | BST-2 Final Projesi  
> **Hazırlayanlar:** Doğukan Semiz & Ali İlker Özdemir

---

## Temel Özellikler

* **Hibrit Deterministik Analiz:** Tüm kâr-zarar, birim marj, kritik stok (`<= 15 adet`), ölü stok ve EOQ hesaplamaları Python (`tools/or_analiz.py`) katmanında kesin formüllerle yapılır. LLM ajanları yalnızca bu doğrulanmış çıktıları yorumlar.
* **İnteraktif Web Arayüzü (Streamlit):** Genel finansal özet KPI kartları, ürün bazlı net kâr-zarar grafikleri, canlı arama/filtreleme ve `st.data_editor` ile satır içi düzenleme.
* **Çoklu Ajan ve Strateji Desteği:** Groq API üzerinde çalışan `Veri_Analisti`, `Satis_Stratejisti`, `B2B_Satis_Temsilcisi` ve `Orkestrator` ajanları.
* **Düzeltici RAG (CRAG):** ChromaDB vektör veritabanı ve gerektiğinde Tavily web araması ile desteklenen perakende strateji bilgi getirici.
* **B2B İletişim Modülü:** İskonto sınırları (%5–%12) ve alış maliyeti altı satış engeli ile çalışan kurumsal teklif arayüzü.

---

## Klasör Yapısı

```text
stokpulse/
├── app.py                     # Streamlit ana web arayüzü
├── agents/
│   └── ekip.py                # Ajan tanımları ve iş akışı servisleri
├── tools/
│   ├── or_analiz.py           # Deterministik kâr-zarar ve EOQ hesaplamaları
│   └── crag_retriever.py      # ChromaDB / Tavily CRAG modülü
├── data/
│   ├── satis_verileri.csv     # Ürün envanter, maliyet ve satış verileri
│   └── firma_iletisim.csv     # İlk B2B kaydında otomatik oluşur (depoda yer almaz)
├── tests/
│   └── test_stokpulse.py      # Pytest birim testleri
├── requirements.txt           # Proje bağımlılıkları (UTF-8)
└── README.md
