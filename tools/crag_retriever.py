import os
import chromadb
from tavily import TavilyClient
from dotenv import load_dotenv

load_dotenv()

chroma_client = chromadb.Client()
collection = chroma_client.get_or_create_collection(name="perakende_kurallari")

if collection.count() == 0:
    collection.add(
        documents=[
            "Zarar lideri (Loss Leader) stratejisi: Süt ve ekmek gibi temel ürünlerde maliyetine veya hafif zararına satış yapılarak müşterinin mağazaya çekilmesi, ancak yanında yüksek marjlı ürünlerle (peynir, zeytin, atıştırmalık) çapraz satış (bundling) yapılması önerilir.",
            "Psikolojik fiyatlandırma kuralı: Tüketiciler fiyat artışlarına indirimlerden daha sert tepki verir (Asimetrik Referans Fiyat). Zarar eden temizlik veya temel gıda ürünlerinde ani yüksek zam yerine gramaj/paketleme değişikliği veya 2'li alımda indirim uygulanmalıdır.",
            "EOQ (Ekonomik Sipariş Miktarı) kuralı: Stok devir hızı yüksek ancak birim kârı düşük ürünlerde sipariş maliyetini düşürmek için toplu alım iskontosu talep edilmelidir."
        ],
        ids=["kural_1", "kural_2", "kural_3"]
    )

def strateji_bilgisi_getir(sorgu: str = "perakende kârlılık ve çapraz satış stratejileri") -> str:
    """CRAG mekanizması: Önce yerel bilgi bankasını arar, yetersizse web araması yapar."""
    sonuclar = collection.query(query_texts=[sorgu], n_results=2)
    mesafeler = sonuclar["distances"][0]
    dokumanlar = sonuclar["documents"][0]

    if mesafeler and mesafeler[0] < 1.2:
        birlesik_metin = "\n- ".join(dokumanlar)
        return f"[CRAG DURUMU: DOĞRULANMIŞ YEREL BİLGİ]\n- {birlesik_metin}"

    tavily_key = os.getenv("TAVILY_API_KEY")
    if not tavily_key:
        return "[CRAG DURUMU: YEREL BİLGİ YETERSİZ, WEB ARAMASI İÇİN API ANAHTARI EKSİK]"

    tavily = TavilyClient(api_key=tavily_key)
    web_sonuc = tavily.search(query=f"perakende market fiyatlandırma ve kârlılık stratejisi: {sorgu}", max_results=2)
    ozetler = [r["content"] for r in web_sonuc.get("results", [])]
    return f"[CRAG DURUMU: WEB ARAMASI İLE DÜZELTİLDİ]\n" + "\n- ".join(ozetler)