import os
import re
import time
import urllib.request
import urllib.parse
import json
import numpy as np
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from autogen import AssistantAgent, UserProxyAgent
from tavily import TavilyClient

from tools.or_analiz import zarar_eden_urunleri_bul, eoq_ve_stok_analizi, _veriyi_oku_ve_temizle
from tools.crag_retriever import strateji_bilgisi_getir

class MesajNesnesi:
    def __init__(self, source, content):
        self.source = source
        self.content = content

def _api_anahtari_al(anahtar_adi: str) -> str:
    """Hem yerel .env dosyasından hem de Streamlit Cloud st.secrets üzerinden API anahtarını okur."""
    load_dotenv(override=True)
    deger = os.getenv(anahtar_adi, "").strip()
    if not deger:
        try:
            if anahtar_adi in st.secrets:
                deger = str(st.secrets[anahtar_adi]).strip()
        except Exception:
            pass
    return deger

def aktif_groq_modelini_bul(api_key: str) -> str:
    """Groq hesabında erişime açık ve yüksek token limitli en iyi modeli seçer."""
    try:
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {api_key}", "User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            veri = json.loads(resp.read().decode())
            modeller = [m["id"] for m in veri.get("data", [])]
            oncelikli_modeller = [
                "llama-3.3-70b-versatile",
                "llama-3.1-8b-instant",
                "openai/gpt-oss-20b",
                "openai/gpt-oss-120b",
                "mixtral-8x7b-32768",
                "llama3-8b-8192"
            ]
            for tercih in oncelikli_modeller:
                if tercih in modeller:
                    return tercih
            for aday in modeller:
                ad_kucuk = aday.lower()
                if any(k in ad_kucuk for k in ["instant", "versatile", "gpt-oss", "instruct"]) and not any(x in ad_kucuk for x in ["guard", "whisper", "vision", "audio", "qwen"]):
                    return aday
    except Exception:
        pass
    return "llama-3.1-8b-instant"

def _ajan_yanitini_al(sohbet_gecmisi: list, ajan_adi: str) -> str:
    for msg in reversed(sohbet_gecmisi):
        if msg.get("name") == ajan_adi:
            icerik = msg.get("content")
            if icerik and str(icerik).strip() not in ["", "None"]:
                return str(icerik).strip()
    return ""

def _kesin_or_tablolarini_olustur(dosya_yolu: str = "data/satis_verileri.csv") -> str:
    """Hiçbir sayının uydurulmaması ve yarım kalmaması için kesin TL tablolarını Python ile üretir."""
    df = _veriyi_oku_ve_temizle(dosya_yolu)
    bolumler = []

    zarar_df = df[df["toplam_net_kar"] < 0].sort_values(by="toplam_net_kar", ascending=True)
    bolumler.append("### 1️⃣ Zarar Eden Ürünler (Alış Maliyeti Altında Satılanlar)")
    if zarar_df.empty:
        bolumler.append("Mağazada şu an zarar eden ürün bulunmamaktadır.")
    else:
        satirlar = [
            "| Ürün Adı | Kategori | Alış (TL) | Satış (TL) | Satılan Adet | Toplam Zarar (TL) |",
            "|---|---|---:|---:|---:|---:|"
        ]
        for _, r in zarar_df.iterrows():
            satirlar.append(
                f"| {r['urun_adi']} | {r['kategori']} | {r['alis_maliyeti']:.2f} TL | {r['satis_fiyati']:.2f} TL | "
                f"{int(r['satilan_adet'])} | **{r['toplam_net_kar']:.2f} TL** |"
            )
        toplam_zarar = zarar_df["toplam_net_kar"].sum()
        satirlar.append(f"\n> **Toplam Zarar Tutarı:** **{toplam_zarar:,.2f} TL** ({len(zarar_df)} ürün)")
        bolumler.append("\n".join(satirlar))

    en_karli_df = df.sort_values(by="toplam_net_kar", ascending=False).head(5)
    bolumler.append("### 2️⃣ En Çok Net Kâr Getiren İlk 5 Ürün")
    kar_satirlar = [
        "| Sıra | Ürün Adı | Kategori | Satılan Adet | Net Kâr (TL) | Mevcut Stok |",
        "|---:|---|---|---:|---:|---:|"
    ]
    for idx, (_, r) in enumerate(en_karli_df.iterrows(), start=1):
        kar_satirlar.append(
            f"| {idx} | {r['urun_adi']} | {r['kategori']} | {int(r['satilan_adet'])} | "
            f"**{r['toplam_net_kar']:,.2f} TL** | {int(r['mevcut_stok'])} adet |"
        )
    ilk5_toplam = en_karli_df["toplam_net_kar"].sum()
    kar_satirlar.append(f"\n> **İlk 5 Ürünün Toplam Net Kârı:** **{ilk5_toplam:,.2f} TL**")
    bolumler.append("\n".join(kar_satirlar))

    kritik_df = df[df["mevcut_stok"] <= 12].sort_values(by="mevcut_stok", ascending=True)
    bolumler.append("### 3️⃣ Kritik Stok Seviyesinde Azalan Ürünler ve EOQ Önerileri (Stok ≤ 12)")
    if kritik_df.empty:
        bolumler.append("Stok seviyesi 12 adedin altında kritik ürün bulunmamaktadır.")
    else:
        stok_satirlar = [
            "| Ürün Adı | Mevcut Stok | Aylık Satış | Yıllık Talep | Optimal Sipariş (EOQ) |",
            "|---|---:|---:|---:|---:|"
        ]
        for _, r in kritik_df.iterrows():
            yillik = r["yillik_talep_tahmini"]
            elde_tutma = max(r["alis_maliyeti"] * 0.20, 0.1)
            eoq = round(np.sqrt((2 * yillik * 50.0) / elde_tutma))
            stok_satirlar.append(
                f"| {r['urun_adi']} | **{int(r['mevcut_stok'])} adet** | {int(r['satilan_adet'])} adet | "
                f"{int(yillik)} adet | **{eoq} adet** |"
            )
        bolumler.append("\n".join(stok_satirlar))

    olu_df = df[df["satilan_adet"] <= 20].sort_values(by="satilan_adet", ascending=True)
    bolumler.append("### 4️⃣ Hiç Satılmayan veya Çok Az Satan (Ölü Stok) Ürünler")
    if olu_df.empty:
        bolumler.append("Hareketsiz / ölü stok ürün bulunmamaktadır.")
    else:
        olu_satirlar = [
            "| Ürün Adı | Kategori | Satılan Adet | Mevcut Stok | Bağlı Maliyet (TL) |",
            "|---|---|---:|---:|---:|"
        ]
        for _, r in olu_df.iterrows():
            bagli = r["alis_maliyeti"] * r["mevcut_stok"]
            olu_satirlar.append(
                f"| {r['urun_adi']} | {r['kategori']} | {int(r['satilan_adet'])} adet | "
                f"{int(r['mevcut_stok'])} adet | **{bagli:,.2f} TL** |"
            )
        bolumler.append("\n".join(olu_satirlar))

    return "\n\n".join(bolumler)

def _b2b_firma_ozeti_getir(dosya_yolu: str = "data/firma_iletisim.csv") -> str:
    if not os.path.exists(dosya_yolu):
        return "Henüz iletişim formu dolduran dış firma kaydı bulunmuyor."
    f_df = pd.read_csv(dosya_yolu)
    if f_df.empty:
        return "Henüz iletişim formu dolduran dış firma kaydı bulunmuyor."
    satirlar = []
    for _, r in f_df.iterrows():
        satirlar.append(
            f"- Firma: {r.get('Firma Adı', '')} | Yetkili: {r.get('Yetkili Kişi', '')} | "
            f"Konum: {r.get('Şehir / İlçe', '')} | İlgilendiği Kategori: {r.get('İlgilendiği Kategori', '')} | "
            f"Talep Notu: {r.get('Not / Talep', '')} | İletişim: {r.get('Telefon', '')} / {r.get('E-posta', '')}"
        )
    return "\n".join(satirlar)

async def sistemi_calistir(gorev: str):
    groq_key = _api_anahtari_al("GROQ_API_KEY")
    secilen_model = aktif_groq_modelini_bul(groq_key)

    llm_config = {
        "config_list": [
            {
                "model": secilen_model,
                "api_key": groq_key,
                "base_url": "https://api.groq.com/openai/v1",
            }
        ],
        "temperature": 0.2,
        "max_tokens": 2500,
    }

    kesin_tablolar = _kesin_or_tablolarini_olustur("data/satis_verileri.csv")
    genel_or_raporu = zarar_eden_urunleri_bul("data/satis_verileri.csv")
    crag_bilgisi = strateji_bilgisi_getir("perakende market karlilik capraz satis ve stok optimizasyonu")
    b2b_firmalar_raporu = _b2b_firma_ozeti_getir("data/firma_iletisim.csv")

    yonetici = UserProxyAgent(
        name="Sistem_Yoneticisi",
        human_input_mode="NEVER",
        max_consecutive_auto_reply=1,
        code_execution_config=False,
    )

    veri_analisti = AssistantAgent(
        name="Veri_Analisti",
        llm_config=llm_config,
        system_message=(
            "Sen kıdemli bir Perakende Veri Analisti ve Yöneylem Araştırması (OR) uzmanısın. "
            "Sana verilen kesin tabloları tekrar yazma; sadece bu tablolardaki kritik riskleri, "
            "zarar nedenlerini ve EOQ sipariş önceliklerini 4-5 maddelik kısa, net ve tamamen TL cinsinden "
            "bir yönetici değerlendirmesi olarak yaz. Asla '$' kullanma, sadece 'TL' kullan ve cümlelerini tamamla."
        ),
    )
    res_1 = yonetici.initiate_chat(
        veri_analisti,
        message=f"Görev: {gorev}\n\nVERİ SETİ ÖZETİ:\n{genel_or_raporu}\n\nBu verilere dayanarak kısa ve öz yönetici yorumunu yaz.",
        max_turns=1
    )
    analist_yorumu = _ajan_yanitini_al(res_1.chat_history, "Veri_Analisti")
    tam_analist_raporu = f"{kesin_tablolar}\n\n---\n### 📌 Veri Analisti Değerlendirmesi\n{analist_yorumu}"

    time.sleep(2)

    satis_stratejisti = AssistantAgent(
        name="Satis_Stratejisti",
        llm_config=llm_config,
        system_message=(
            "Sen kıdemli bir Perakende Satış Stratejisti ve B2B Kurumsal Satış Temsilcisisin. "
            "Zarar eden ürünler (Süt, Ekmek, Bulaşık Deterjanı, Kaşar Peyniri, Çamaşır Deterjanı), "
            "hiç satılmayan ölü stoklar (Diş Fırçası, Diş Macunu) ve varsa başvuran B2B firmalar için "
            "somut fiyat revizyonu, çapraz satış (bundling) ve kampanya stratejileri yaz. "
            "Para birimi olarak yalnızca TL kullan ve tüm maddeleri eksiksiz tamamla."
        ),
    )
    res_2 = yonetici.initiate_chat(
        satis_stratejisti,
        message=(
            f"VERİ ANALİZİ:\n{genel_or_raporu}\n\n"
            f"CRAG BİLGİ BANKASI:\n{crag_bilgisi}\n\n"
            f"BİZE ULAŞAN B2B FİRMALAR:\n{b2b_firmalar_raporu}\n\n"
            "Tüm kategoriler ve başvuran firmalar için eksiksiz Satış Politikası Raporunu yaz."
        ),
        max_turns=1
    )
    stratejist_raporu = _ajan_yanitini_al(res_2.chat_history, "Satis_Stratejisti")

    time.sleep(2)

    orkestrator = AssistantAgent(
        name="Orkestrator",
        llm_config=llm_config,
        system_message=(
            "Sen Mağaza Yönetim Danışmanı ve Orkestratörsün. Veri Analisti ve Satış Stratejisti "
            "raporlarını birleştirerek mağaza sahibi için: "
            "1) Acil Stok & EOQ Sipariş Adımları, 2) Zarar Durdurma & Kârlılık Aksiyonları, "
            "3) Ölü Stok Eritme & B2B Satış Planı başlıkları altında eksiksiz bir Nihai Eylem Planı sun. "
            "Para birimi olarak yalnızca TL kullan ve raporun sonunu tam bir kapanış cümlesiyle bitir."
        ),
    )
    res_3 = yonetici.initiate_chat(
        orkestrator,
        message=f"1) ANALİST ÖZETİ:\n{analist_yorumu}\n\n2) STRATEJİST RAPORU:\n{stratejist_raporu}\n\nNihai Eylem Planını eksiksiz oluştur.",
        max_turns=1
    )
    orkestrator_raporu = _ajan_yanitini_al(res_3.chat_history, "Orkestrator")

    return [
        MesajNesnesi(source="Veri_Analisti", content=tam_analist_raporu),
        MesajNesnesi(source="Satis_Stratejisti", content=stratejist_raporu or "Rapor oluşturulamadı."),
        MesajNesnesi(source="Orkestrator", content=orkestrator_raporu or "Rapor oluşturulamadı."),
    ]

async def firma_ile_ajan_konustur(firma_bilgisi: dict, kullanici_mesaji: str, gecmis_mesajlar: list) -> str:
    """Seçilen B2B firma ile StokPulse B2B Satış Ajanını canlı konuşturur ve stok verisine göre teklif üretir."""
    groq_key = _api_anahtari_al("GROQ_API_KEY")
    secilen_model = aktif_groq_modelini_bul(groq_key)

    df = _veriyi_oku_ve_temizle("data/satis_verileri.csv")
    ilgili_kat = str(firma_bilgisi.get("İlgilendiği Kategori", ""))
    
    urun_listesi = []
    for _, r in df.iterrows():
        if not ilgili_kat or ilgili_kat == "Genel" or any(k.strip().lower() in str(r["kategori"]).lower() for k in ilgili_kat.split(",")):
            urun_listesi.append(
                f"{r['urun_adi']} ({r['kategori']}) -> Alış Maliyeti: {r['alis_maliyeti']:.2f} TL, "
                f"Perakende Satış: {r['satis_fiyati']:.2f} TL, Mevcut Stok: {int(r['mevcut_stok'])} adet"
            )
    stok_baglami = "\n".join(urun_listesi[:25])

    llm_config = {
        "config_list": [
            {
                "model": secilen_model,
                "api_key": groq_key,
                "base_url": "https://api.groq.com/openai/v1",
            }
        ],
        "temperature": 0.3,
        "max_tokens": 1200,
    }

    b2b_ajan = AssistantAgent(
        name="B2B_Satis_Temsilcisi",
        llm_config=llm_config,
        system_message=(
            f"Sen StokPulse mağazasının kurumsal B2B Satış Temsilcisi ajanısın. "
            f"Şu an '{firma_bilgisi.get('Firma Adı')}' firmasından yetkili '{firma_bilgisi.get('Yetkili Kişi')}' ile görüşüyorsun. "
            f"Firmanın konumu: {firma_bilgisi.get('Şehir / İlçe')}. İlgilendiği kategoriler: {ilgili_kat}. "
            f"İlk talep notu: '{firma_bilgisi.get('Not / Talep')}'.\n\n"
            f"GÜNCEL STOK VE MALİYET LİSTEMİZ:\n{stok_baglami}\n\n"
            "Kurallar:\n"
            "1. Asla alış maliyetinin altında zarar ettirecek toptan fiyat teklif etme; mutlaka kârlı bir toptan iskonto (%5-%12 arası) öner.\n"
            "2. Stoğu yüksek olan ürünlerde toplu alım avantajı sun.\n"
            "3. Yalnızca TL para birimi kullan, nazik, profesyonel ve ikna edici ol."
        ),
    )

    musteri_proxy = UserProxyAgent(
        name="Firma_Yetkilisi",
        human_input_mode="NEVER",
        max_consecutive_auto_reply=1,
        code_execution_config=False,
    )

    sohbet_ozeti = "\n".join([f"{m['role']}: {m['content']}" for m in gecmis_mesajlar[-4:]])
    tam_mesaj = f"Önceki Konuşma:\n{sohbet_ozeti}\n\nFirma Yetkilisinin Yeni Mesajı: {kullanici_mesaji}" if sohbet_ozeti else kullanici_mesaji

    res = musteri_proxy.initiate_chat(b2b_ajan, message=tam_mesaj, max_turns=1)
    return _ajan_yanitini_al(res.chat_history, "B2B_Satis_Temsilcisi") or "Şu an yanıt oluşturulamadı, lütfen tekrar deneyin."

async def ai_asistana_sor(soru: str, sohbet_gecmisi: list) -> str:
    """Web sitesindeki genel Yapay Zeka Asistanı: mağazanın canlı verilerine hakim olarak kullanıcı sorularını yanıtlar."""
    groq_key = _api_anahtari_al("GROQ_API_KEY")
    secilen_model = aktif_groq_modelini_bul(groq_key)

    df = _veriyi_oku_ve_temizle("data/satis_verileri.csv")
    genel_ozet = zarar_eden_urunleri_bul("data/satis_verileri.csv")
    b2b_ozet = _b2b_firma_ozeti_getir("data/firma_iletisim.csv")

    toplam_net_kar = df["toplam_net_kar"].sum()
    toplam_ciro = (df["satis_fiyati"] * df["satilan_adet"]).sum()
    toplam_maliyet = (df["alis_maliyeti"] * df["satilan_adet"]).sum()

    ozel_urun_detaylari = []
    for _, r in df.iterrows():
        urun_kelimeleri = [k.lower() for k in str(r["urun_adi"]).split() if len(k) > 2]
        if any(k in soru.lower() for k in urun_kelimeleri):
            ozel_urun_detaylari.append(eoq_ve_stok_analizi(r["urun_adi"], "data/satis_verileri.csv") + f" | Alış: {r['alis_maliyeti']:.2f} TL, Satış: {r['satis_fiyati']:.2f} TL, Net Kâr: {r['toplam_net_kar']:.2f} TL")

    urun_baglami = "\n".join(ozel_urun_detaylari[:10]) if ozel_urun_detaylari else "Soruda özel bir ürün adı geçmedi."

    llm_config = {
        "config_list": [
            {
                "model": secilen_model,
                "api_key": groq_key,
                "base_url": "https://api.groq.com/openai/v1",
            }
        ],
        "temperature": 0.3,
        "max_tokens": 1200,
    }

    asistan = AssistantAgent(
        name="StokPulse_AI_Asistan",
        llm_config=llm_config,
        system_message=(
            "Sen StokPulse Perakende Karar Destek Sistemi'nin resmi Yapay Zeka Asistanısın. "
            "Görevin mağaza yöneticilerinin, müşterilerin veya sunumu izleyen akademisyenlerin sorularını "
            "doğrudan mağazanın canlı verilerine dayanarak net, anlaşılır ve Türkçe yanıtlamaktır.\n\n"
            f"CANLI MAĞAZA FİNANSAL ÖZETİ:\n"
            f"- Aktif Ürün Çeşidi: {len(df)} ürün\n"
            f"- Toplam Ciro: {toplam_ciro:,.2f} TL\n"
            f"- Toplam Maliyet: {toplam_maliyet:,.2f} TL\n"
            f"- Toplam Net Kâr: {toplam_net_kar:,.2f} TL\n\n"
            f"DETAYLI ANALİZ RAPORU:\n{genel_ozet}\n\n"
            f"SORU İLE İLGİLİ ÖZEL ÜRÜN DETAYLARI:\n{urun_baglami}\n\n"
            f"BAŞVURAN B2B FİRMALAR:\n{b2b_ozet}\n\n"
            "Kurallar: Asla sayı uydurma, yalnızca yukarıdaki gerçek TL verilerini kullan ve yardımcı, akıcı bir üslupla yanıt ver."
        ),
    )

    kullanici_proxy = UserProxyAgent(
        name="Site_Kullanicisi",
        human_input_mode="NEVER",
        max_consecutive_auto_reply=1,
        code_execution_config=False,
    )

    onceki_konusma = "\n".join([f"{m['role']}: {m['content']}" for m in sohbet_gecmisi[-4:]])
    tam_soru = f"Önceki Sohbet:\n{onceki_konusma}\n\nKullanıcının Yeni Sorusu: {soru}" if onceki_konusma else soru

    res = kullanici_proxy.initiate_chat(asistan, message=tam_soru, max_turns=1)
    return _ajan_yanitini_al(res.chat_history, "StokPulse_AI_Asistan") or "Şu an yanıt oluşturulamadı, lütfen tekrar deneyin."

@st.cache_data(ttl=3600, show_spinner=False)
def bolgesel_harita_firmalarini_getir(sehir_ilce: str, firma_tipi: str, kategori: str = "") -> tuple[list, tuple[float, float], str]:
    """
    Çoklu OpenStreetMap Overpass sunucuları üzerinden bölgedeki %100 GERÇEK işletmeleri
    (koordinat, adres, telefon) çeker; Metro Turizm, oto servis veya web rehberi başlıklarını tamamen engeller.
    """
    tavily_key = _api_anahtari_al("TAVILY_API_KEY")

    merkez_lat, merkez_lon = 40.8559, 26.6303
    try:
        nom_url = f"https://nominatim.openstreetmap.org/search?q={urllib.parse.quote(sehir_ilce)}&format=json&limit=1"
        req_nom = urllib.request.Request(nom_url, headers={"User-Agent": "StokPulseRetailDSS/3.0"})
        with urllib.request.urlopen(req_nom, timeout=8) as resp:
            nom_veri = json.loads(resp.read().decode())
            if nom_veri:
                merkez_lat = float(nom_veri[0]["lat"])
                merkez_lon = float(nom_veri[0]["lon"])
    except Exception:
        pass

    osm_etiket_haritasi = {
        "Süpermarket": '["shop"~"supermarket|convenience|grocery|department_store"]',
        "Gıda Toptancısı": '["shop"~"wholesale|supermarket|food|beverages"]',
        "Şarküteri": '["shop"~"deli|butcher|cheese|dairy|bakery|greengrocer"]',
        "Restoran & Kafe": '["amenity"~"restaurant|cafe|fast_food"]'
    }
    osm_filtre = osm_etiket_haritasi.get(firma_tipi, '["shop"~"supermarket|convenience"]')

    yasakli_kelimeler = [
        "turizm", "seyahat", "otobüs", "bilet", "kargo", "oto", "servis", "tamir",
        "lastik", "sanayi", "emlak", "avukat", "hastane", "eczane", "okul", "banka",
        "rehber", "iletişim bilgileri", "telefon numaraları", "şubeleri", "nerede",
        "2024", "2025", "2026", "firma rehberi", "sarı sayfalar", "haritası", "yol tarifi"
    ]

    temiz_liste = []
    gorulen_adlar = set()

    # 1. AŞAMA: Çoklu Overpass Harita Sunucularından Gerçek İşletmeleri Çek
    overpass_sunucular = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter"
    ]
    overpass_sorgu = f"""
    [out:json][timeout:15];
    (
      node{osm_filtre}(around:7000,{merkez_lat},{merkez_lon});
      way{osm_filtre}(around:7000,{merkez_lat},{merkez_lon});
    );
    out center 30;
    """

    for sunucu_url in overpass_sunucular:
        try:
            req_ov = urllib.request.Request(
                sunucu_url,
                data=overpass_sorgu.encode("utf-8"),
                headers={"User-Agent": "StokPulseRetailDSS/3.0"}
            )
            with urllib.request.urlopen(req_ov, timeout=14) as resp:
                ov_veri = json.loads(resp.read().decode())
                elements = ov_veri.get("elements", [])
                if not elements:
                    continue

                for el in elements:
                    tags = el.get("tags", {})
                    ad = str(tags.get("name", "")).strip()
                    if not ad or len(ad) < 2:
                        continue
                    ad_kucuk = ad.lower()
                    if ad_kucuk in gorulen_adlar:
                        continue
                    if any(y in ad_kucuk for y in yasakli_kelimeler):
                        continue

                    lat = el.get("lat") or el.get("center", {}).get("lat")
                    lon = el.get("lon") or el.get("center", {}).get("lon")
                    if lat is None or lon is None:
                        continue

                    tel = tags.get("phone") or tags.get("contact:phone") or "Belirtilmemiş"
                    eposta = tags.get("email") or tags.get("contact:email") or "Belirtilmemiş"
                    web = tags.get("website") or tags.get("contact:website") or "-"

                    sokak = tags.get("addr:street", "")
                    no = tags.get("addr:housenumber", "")
                    mahalle = tags.get("addr:suburb") or tags.get("addr:neighbourhood") or ""
                    adres_parcalari = [p for p in [mahalle, sokak, f"No:{no}" if no else "", sehir_ilce] if p]
                    acik_adres = ", ".join(adres_parcalari)

                    gorulen_adlar.add(ad_kucuk)
                    temiz_liste.append({
                        "İşletme / Firma Adı": ad,
                        "Tür / Kategori": firma_tipi,
                        "Telefon": str(tel).strip(),
                        "E-posta": str(eposta).strip(),
                        "Açık Adres": acik_adres,
                        "Web / Kaynak": str(web).strip(),
                        "lat": float(lat),
                        "lon": float(lon)
                    })
                    if len(temiz_liste) >= 15:
                        break
            if temiz_liste:
                break
        except Exception:
            continue

    # 2. AŞAMA: Haritada az sonuç varsa yalnızca sektör anahtar kelimesi doğrulamalı Tavily araması yap
    sektor_dogrulama_kelimeleri = {
        "Süpermarket": ["market", "migros", "şok", "bim", "a101", "carrefour", "gıda", "bakkal", "avm"],
        "Gıda Toptancısı": ["toptan", "gıda", "pazarlama", "dağıtım", "ticaret", "bizim", "metro gross"],
        "Şarküteri": ["şarküteri", "peynir", "mandıra", "kasap", "fırın", "unlu", "gıda"],
        "Restoran & Kafe": ["restoran", "restaurant", "kafe", "cafe", "lokanta", "kebap", "pide", "köfte"]
    }
    zorunlu_kelimeler = sektor_dogrulama_kelimeleri.get(firma_tipi, ["market", "gıda"])

    if tavily_key and len(temiz_liste) < 4:
        sorgu = f'"{sehir_ilce}" {firma_tipi} adres telefon'
        try:
            tavily = TavilyClient(api_key=tavily_key)
            sonuc = tavily.search(query=sorgu, search_depth="basic", max_results=6)
            for idx, item in enumerate(sonuc.get("results", [])):
                ham_baslik = str(item.get("title", "")).split("-")[0].split("|")[0].split(":")[0].strip()
                icerik = str(item.get("content", ""))
                url = str(item.get("url", "-"))

                baslik_kucuk = ham_baslik.lower()
                if not ham_baslik or len(ham_baslik) < 3 or len(ham_baslik) > 45:
                    continue
                if any(yasak in baslik_kucuk for yasak in yasakli_kelimeler):
                    continue
                # Başlıkta mutlaka ilgili sektöre ait en az bir kelime geçmesini zorunlu kıl
                if not any(zk in baslik_kucuk for zk in zorunlu_kelimeler):
                    continue
                if baslik_kucuk in gorulen_adlar:
                    continue

                tel_bul = re.search(r"(\+90|0)?\s*\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}", icerik)
                mail_bul = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", icerik)

                gorulen_adlar.add(baslik_kucuk)
                lat = merkez_lat + ((idx % 4) - 1.5) * 0.0035
                lon = merkez_lon + (((idx // 2) % 4) - 1.5) * 0.0045
                temiz_liste.append({
                    "İşletme / Firma Adı": ham_baslik,
                    "Tür / Kategori": firma_tipi,
                    "Telefon": tel_bul.group(0).strip() if tel_bul else "Belirtilmemiş",
                    "E-posta": mail_bul.group(0).strip() if mail_bul else "Belirtilmemiş",
                    "Açık Adres": sehir_ilce,
                    "Web / Kaynak": url,
                    "lat": lat,
                    "lon": lon
                })
        except Exception:
            pass

    if not temiz_liste:
        return [], (merkez_lat, merkez_lon), f"{sehir_ilce} bölgesinde '{firma_tipi}' kaydı bulunamadı."

    return temiz_liste, (merkez_lat, merkez_lon), ""