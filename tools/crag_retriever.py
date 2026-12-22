import os
import re
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

# Kaynaklı Perakende, Stok Optimizasyonu, Fiyatlandırma ve Yapay Zekâ Bilgi Tabanı (30 Parça)
BILGI_TABANI = [
    {
        "id": "kural_01",
        "kategori": "fiyatlandirma",
        "kaynak": "Alawadh & Barnawi (2022) - Perakende Fiyatlandırma",
        "icerik": "Zarar lideri (Loss Leader) stratejisi: Süt ve ekmek gibi temel ürünlerde maliyetine veya hafif zararına satış yapılarak müşterinin mağazaya çekilmesi, ancak yanında yüksek marjlı ürünlerle çapraz satış (bundling) yapılması önerilir."
    },
    {
        "id": "kural_02",
        "kategori": "fiyatlandirma",
        "kaynak": "Diaz Cubas (2026) - KOBİ Kârlılık Analizi",
        "icerik": "Psikolojik fiyatlandırma ve asimetrik referans fiyat kuralı: Tüketiciler fiyat artışlarına indirimlerden daha sert tepki verir. Zarar eden temizlik veya temel gıda ürünlerinde ani yüksek zam yerine kademeli artış veya çoklu alım indirimi uygulanmalıdır."
    },
    {
        "id": "kural_03",
        "kategori": "fiyatlandirma",
        "kaynak": "Alawadh & Barnawi (2022) - Küsüratlı Fiyatlandırma",
        "icerik": "Charm Pricing (küsüratlı fiyatlandırma): Perakende ürünlerinde 50,00 TL yerine 49,90 TL gibi eşik altı fiyat kullanımı algılanan fiyatı düşürerek talep esnekliği yüksek ürünlerde satış adedini artırır."
    },
    {
        "id": "kural_04",
        "kategori": "fiyatlandirma",
        "kaynak": "Tang & Lopez Lira (2024) - Dinamik Fiyatlandırma",
        "icerik": "Alış maliyeti artan ürünlerde satış fiyatının sabit tutulması birim marjı hızla negatife düşürür. Haftalık maliyet-satış makası kontrolü yapılmalı ve negatif marjlı ürünler öncelikli fiyat revizyonuna alınmalıdır."
    },
    {
        "id": "kural_05",
        "kategori": "fiyatlandirma",
        "kaynak": "Syed vd. (2025) - Kâr Marjı Optimizasyonu",
        "icerik": "Maliyet artı (Cost-Plus) fiyatlandırma: Temel gıda dışı ürünlerde birim alış maliyetinin üzerine en az %15–%25 brüt kâr marjı eklenerek işletme genel giderleri ve fire payı güvence altına alınır."
    },
    {
        "id": "kural_06",
        "kategori": "fiyatlandirma",
        "kaynak": "Diaz Cubas (2026) - B2B Fiyat Sınırı",
        "icerik": "B2B toptan satışlarda iskonto oranı %5–%12 bandında tutulmalı ve hiçbir koşulda birim alış maliyetinin altına inilmemelidir; aksi halde yüksek hacimli satışlar doğrudan nakit zararına yol açar."
    },
    {
        "id": "kural_07",
        "kategori": "capraz_satis",
        "kaynak": "Alawadh & Barnawi (2022) - Ürün Birlikteliği",
        "icerik": "Çapraz satış (Cross-Selling) stratejisi: Düşük marjlı veya zarar eden temel ürünlerin hemen yanında yüksek kâr marjlı tamamlayıcı ürünlerin (ör. süt yanında kahve/peynir/mısır gevreği) sergilenmesi sepet kârlılığını yükseltir."
    },
    {
        "id": "kural_08",
        "kategori": "capraz_satis",
        "kaynak": "Baek vd. (2026) - Sepet Analizi",
        "icerik": "Paketleme (Bundling) stratejisi: Birlikte sık satın alınan bir hızlı tüketim ürünü ile yavaş hareket eden bir ürün tek paket fiyatıyla sunulduğunda hem sepet tutarı artar hem de hareketsiz stok eritilir."
    },
    {
        "id": "kural_09",
        "kategori": "capraz_satis",
        "kaynak": "Syed vd. (2025) - Raf ve Teşhir Yönetimi",
        "icerik": "Göz hizası raf kuralı: En yüksek net kâr marjına sahip ürünler göz hizasındaki raflara, düşük marjlı zorunlu ürünler ise alt veya arka raflara yerleştirilerek plansız yüksek marjlı alışveriş teşvik edilir."
    },
    {
        "id": "kural_10",
        "kategori": "capraz_satis",
        "kaynak": "Alawadh & Barnawi (2022) - Promosyon Yönetimi",
        "icerik": "Al-Götür / Kasa önü satışları: Küçük boyutlu ve yüksek marjlı atıştırmalıkların kasa önünde konumlandırılması, düşük marjlı ana alışveriş sepetlerinin toplam kârlılığını dengeler."
    },
    {
        "id": "kural_11",
        "kategori": "stok_eoq",
        "kaynak": "Li vd. (2024) - Envanter Optimizasyonu",
        "icerik": "EOQ (Ekonomik Sipariş Miktarı) kuralı: Stok devir hızı yüksek ancak birim kârı düşük ürünlerde sipariş maliyetini ve tedarik sıklığını düşürmek için optimum EOQ = sqrt((2 * D * S) / H) formülüyle sipariş verilmelidir."
    },
    {
        "id": "kural_12",
        "kategori": "stok_eoq",
        "kaynak": "Fu vd. (2026) - Stok Tükenme Riski",
        "icerik": "Kritik stok uyarısı: Mevcut stok adedi belirlenen güvenlik eşiğinin (15 adet ve altı) altına düştüğünde satış kaybını ve müşteri memnuniyetsizliğini önlemek için acil yeniden sipariş süreci başlatılmalıdır."
    },
    {
        "id": "kural_13",
        "kategori": "stok_eoq",
        "kaynak": "Li vd. (2024) - Elde Tutma Maliyeti",
        "icerik": "Yıllık elde tutma maliyeti (H) genellikle birim alış maliyetinin %15–%25'i arasında hesaplanır; bu oran depo kirası, sermaye maliyeti, sigorta ve bozulma/fire riskini kapsar."
    },
    {
        "id": "kural_14",
        "kategori": "stok_eoq",
        "kaynak": "Fu vd. (2026) - ABC Analizi",
        "icerik": "ABC (Pareto) stok sınıflandırması: Toplam kârın büyük bölümünü üreten A grubu ürünlerde stok kesintisine izin verilmemeli, C grubu düşük katkılı ürünlerde ise minimum sermaye bağlanmalıdır."
    },
    {
        "id": "kural_15",
        "kategori": "stok_eoq",
        "kaynak": "Diaz Cubas (2026) - Tedarikçi Pazarlığı",
        "icerik": "Toplu alım iskontosu: Yıllık talebi yüksek ürünlerde EOQ miktarına yakın toplu sipariş vererek tedarikçiden birim alış maliyetinde %3–%8 iskonto talep edilmesi birim marjı doğrudan iyileştirir."
    },
    {
        "id": "kural_16",
        "kategori": "olu_stok",
        "kaynak": "Syed vd. (2025) - Ölü Stok Yönetimi",
        "icerik": "Ölü stok (hareketsiz envanter) tespiti: Satış adedi düşük (20 adet ve altı) ancak mevcut stoğu yüksek olan ürünler işletme sermayesini kilitler; bu ürünlerin bağlı maliyet tutarı öncelikli olarak raporlanmalıdır."
    },
    {
        "id": "kural_17",
        "kategori": "olu_stok",
        "kaynak": "Baek vd. (2026) - Stok Eritme Stratejisi",
        "icerik": "Hareketsiz stokları nakde çevirme: Uzun süredir satılmayan ürünlerde depolama maliyeti birikmeden önce sınırlı süreli %10–%20 indirim, '2 Al 1 Öde' veya hediye/promosyon kampanyası düzenlenmelidir."
    },
    {
        "id": "kural_18",
        "kategori": "olu_stok",
        "kaynak": "Diaz Cubas (2026) - Nakit Akışı Koruma",
        "icerik": "B2B toplu eritme: Perakende rafında yavaş satan ancak raf ömrü uzun olan ürünler, yerel işletmelere veya toplu alım yapan B2B müşterilere alış maliyetinin üzerinde küçük bir marjla devredilebilir."
    },
    {
        "id": "kural_19",
        "kategori": "olu_stok",
        "kaynak": "Alawadh & Barnawi (2022) - Ürün Çeşitliliği",
        "icerik": "Menü/raf sadeleştirme: Üç dönem üst üste düşük devir hızı gösteren ve çapraz satış katkısı olmayan ürünler yeni tedarik listelerinden çıkarılarak yüksek devirli ürünlere raf alanı açılır."
    },
    {
        "id": "kural_20",
        "kategori": "crag_llm",
        "kaynak": "Yan vd. (2024) - Corrective RAG (CRAG)",
        "icerik": "Düzeltici RAG (CRAG) mimarisi: Yerel bilgi tabanından getirilen belgelerin alaka düzeyi yeterli olmadığında sistem otomatik olarak web aramasına yönelir ve bilgi eksikliğini güncel dış kaynaklarla tamamlar."
    },
    {
        "id": "kural_21",
        "kategori": "crag_llm",
        "kaynak": "Yan vd. (2024) - Halüsinasyon Önleme",
        "icerik": "Bilgi erişimi başarısız olduğunda veya yerel ve dış kaynaklarda yeterli kanıt bulunamadığında dil modellerinin kural, fiyat veya sayı uydurması sistem talimatlarıyla engellenmelidir."
    },
    {
        "id": "kural_22",
        "kategori": "coklu_ajan",
        "kaynak": "Wu vd. (2023) - AutoGen Çoklu Ajan",
        "icerik": "Uzmanlaşmış ajan ayrımı: Veri analizi, satış stratejisi ve yönetici özetleme görevlerinin ayrı rollere sahip ajanlara bölünmesi, karmaşık iş problemlerinde daha tutarlı ve okunabilir raporlar üretilmesini sağlar."
    },
    {
        "id": "kural_23",
        "kategori": "coklu_ajan",
        "kaynak": "Wang vd. (2024) - Hibrit Deterministik Mimari",
        "icerik": "Deterministik hesaplama ve LLM yorumu ayrımı: Aritmetik ve finansal hesaplamalar Python araçlarında kesin olarak yapılmalı, büyük dil modelleri yalnızca bu doğrulanmış çıktıların yorumlanmasında kullanılmalıdır."
    },
    {
        "id": "kural_24",
        "kategori": "insan_onayi",
        "kaynak": "Li vd. (2024) - Human-in-the-Loop",
        "icerik": "İnsan onayı ilkesi: Yapay zekâ ajanlarının ürettiği fiyat revizyonları, toplu sipariş (EOQ) miktarları ve B2B iskonto teklifleri mağaza yöneticisi onayı olmadan kalıcı veritabanına işlenmemelidir."
    },
    {
        "id": "kural_25",
        "kategori": "talep_tahmini",
        "kaynak": "Baek vd. (2026) - Talep Planlama",
        "icerik": "Mevsimsel talep dalgalanmaları: Temel gıda ve temizlik ürünlerinde dönemsel talep artışları önceden izlenerek yıllık talep tahmini (D) parametresi çeyreklik olarak güncellenmelidir."
    },
    {
        "id": "kural_26",
        "kategori": "talep_tahmini",
        "kaynak": "Fu vd. (2026) - Fire ve Bozulma Yönetimi",
        "icerik": "Çabuk bozulan ürünlerde (süt, ekmek, peynir) yüksek stok tutmak fire oranını artırır; bu kategorilerde daha sık ancak küçük partiler halinde sipariş vermek toplam maliyeti düşürür."
    },
    {
        "id": "kural_27",
        "kategori": "b2b_satis",
        "kaynak": "Syed vd. (2025) - Kurumsal Satış",
        "icerik": "B2B müşteri segmentasyonu: Yerel kafe, restoran ve büfeler düzenli yüksek hacimli alım yaptıkları için yüksek stoklu ürünlerde özel kademeli iskonto ile hedeflenmelidir."
    },
    {
        "id": "kural_28",
        "kategori": "b2b_satis",
        "kaynak": "Diaz Cubas (2026) - Nakit Tahsilat",
        "icerik": "Toptan satışlarda vade uzadıkça işletme sermayesi maliyeti artar; peşin veya kısa vadeli B2B ödemelerde küçük ek avantajlar sunulması nakit akışını güçlendirir."
    },
    {
        "id": "kural_29",
        "kategori": "veri_kalitesi",
        "kaynak": "Wang vd. (2024) - Veri Bütünlüğü",
        "icerik": "Analiz doğruluğu girdi verisinin kalitesine bağlıdır. Sıfır veya negatif maliyet, eksik fiyat ve negatif stok kayıtları analiz öncesinde filtrelenmeli ve kullanıcıya uyarı verilmelidir."
    },
    {
        "id": "kural_30",
        "kategori": "kvkk",
        "kaynak": "6698 Sayılı KVKK - Veri Minimizasyonu",
        "icerik": "Kişisel verilerin korunması kapsamında firma yetkililerine ait ad, telefon ve e-posta bilgileri yalnızca açık rıza ve aydınlatma metni ile toplanmalı; doğrulanmamış web verileri kayıt altına alınmamalıdır."
    }
]

# ChromaDB'yi güvenli başlat (Streamlit Cloud ONNX/tokenizer hatalarına karşı korumalı)
_CHROMA_AKTIF = False
collection = None
try:
    import chromadb
    chroma_client = chromadb.Client()
    collection = chroma_client.get_or_create_collection(name="perakende_kurallari")
    if collection.count() == 0:
        collection.add(
            documents=[k["icerik"] for k in BILGI_TABANI],
            metadatas=[{"kategori": k["kategori"], "kaynak": k["kaynak"]} for k in BILGI_TABANI],
            ids=[k["id"] for k in BILGI_TABANI]
        )
    _CHROMA_AKTIF = True
except Exception as e:
    print(f"[CRAG Uyarı] ChromaDB kullanılamıyor, yedek anahtar kelime aramasına geçiliyor: {e}")


def _yedek_arama(sorgu: str, n_results: int = 3) -> list[dict]:
    """ChromaDB çalışmadığında devreye giren deterministik anahtar kelime eşleştirme motoru."""
    sorgu_kelimeleri = set(re.findall(r"\w+", sorgu.lower()))
    skorlu = []
    for k in BILGI_TABANI:
        metin = (k["icerik"] + " " + k["kategori"] + " " + k["kaynak"]).lower()
        metin_kelimeleri = set(re.findall(r"\w+", metin))
        ortak = len(sorgu_kelimeleri & metin_kelimeleri)
        if ortak > 0:
            skorlu.append((ortak, k))
    skorlu.sort(key=lambda x: x[0], reverse=True)
    return [item[1] for item in skorlu[:n_results]]


def strateji_bilgisi_getir(sorgu: str = "perakende kârlılık ve çapraz satış stratejileri", n_results: int = 3) -> str:
    """
    CRAG mekanizması: Önce yerel kaynaklı bilgi bankasını (ChromaDB veya yedek motor) arar.
    Alaka düzeyi yetersizse Tavily web aramasını kaynak URL'leriyle birlikte devreye sokar.
    """
    # 1. ChromaDB Vektör Araması
    if _CHROMA_AKTIF and collection is not None:
        try:
            sonuclar = collection.query(query_texts=[sorgu], n_results=n_results)
            mesafeler = sonuclar["distances"][0]
            dokumanlar = sonuclar["documents"][0]
            metadatalar = sonuclar["metadatas"][0]

            if mesafeler and mesafeler[0] < 1.25:
                satirlar = []
                for doc, meta in zip(dokumanlar, metadatalar):
                    kaynak = meta.get("kaynak", "Yerel Bilgi Tabanı")
                    satirlar.append(f"- {doc} *(Kaynak: {kaynak})*")
                return "[CRAG DURUMU: DOĞRULANMIŞ YEREL BİLGİ]\n" + "\n".join(satirlar)
        except Exception as e:
            print(f"[CRAG Uyarı] ChromaDB sorgu hatası: {e}")

    # 2. Yedek Yerel Arama (Streamlit Cloud güvenli modu)
    yedek_sonuclar = _yedek_arama(sorgu, n_results=n_results)
    if yedek_sonuclar:
        satirlar = [f"- {k['icerik']} *(Kaynak: {k['kaynak']})*" for k in yedek_sonuclar]
        return "[CRAG DURUMU: DOĞRULANMIŞ YEREL BİLGİ (Yedek Motor)]\n" + "\n".join(satirlar)

    # 3. Düzeltici Web Araması (Tavily)
    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not tavily_key:
        return "[CRAG DURUMU: YEREL BİLGİ YETERSİZ, WEB ARAMASI İÇİN API ANAHTARI EKSİK]"

    try:
        tavily = TavilyClient(api_key=tavily_key)
        web_sonuc = tavily.search(query=f"perakende market fiyatlandırma ve stok stratejisi: {sorgu}", max_results=2)
        satirlar = []
        for r in web_sonuc.get("results", []):
            icerik = r.get("content", "").strip()
            url = r.get("url", "Kaynak URL belirtilmedi")
            if icerik:
                satirlar.append(f"- {icerik} *(Web Kaynağı: {url})*")
        if satirlar:
            return (
                "[CRAG DURUMU: WEB ARAMASI İLE DÜZELTİLDİ — Web sonuçları otomatik doğrulanmamıştır]\n"
                + "\n".join(satirlar)
            )
    except Exception as e:
        return f"[CRAG DURUMU: WEB ARAMASI HATASI - {e}]"

    return "[CRAG DURUMU: YEREL VE DIŞ KAYNAKLARDA İLGİLİ BİLGİ BULUNAMADI — Kural veya fiyat uydurma]"