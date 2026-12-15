import os
import urllib.parse
import asyncio
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from agents.ekip import sistemi_calistir, firma_ile_ajan_konustur, ai_asistana_sor

try:
    from agents.ekip import bolgesel_firmalari_getir
except ImportError:
    bolgesel_firmalari_getir = None

load_dotenv()

st.set_page_config(page_title="StokPulse — Perakende Karar Destek Sistemi", layout="wide")

CSV_YOLU = "data/satis_verileri.csv"
ILETISIM_CSV_YOLU = "data/firma_iletisim.csv"

def veriyi_oku() -> pd.DataFrame:
    df = pd.read_csv(CSV_YOLU)
    for col in ["alis_maliyeti", "satis_fiyati", "satilan_adet", "mevcut_stok", "yillik_talep_tahmini"]:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(" ", "").str.strip(), errors="coerce").fillna(0)
    
    df["urun_id"] = pd.to_numeric(df["urun_id"], errors="coerce").fillna(0).astype(int)
    df["satilan_adet"] = df["satilan_adet"].astype(int)
    df["mevcut_stok"] = df["mevcut_stok"].astype(int)
    df["yillik_talep_tahmini"] = df["yillik_talep_tahmini"].astype(int)

    df["Birim Kâr/Zarar (TL)"] = (df["satis_fiyati"] - df["alis_maliyeti"]).round(2)
    df["Toplam Maliyet (TL)"] = (df["alis_maliyeti"] * df["satilan_adet"]).round(2)
    df["Toplam Ciro (TL)"] = (df["satis_fiyati"] * df["satilan_adet"]).round(2)
    df["Net Kâr (TL)"] = (df["Toplam Ciro (TL)"] - df["Toplam Maliyet (TL)"]).round(2)
    return df

def csv_kaydet(ham_df: pd.DataFrame):
    kayit_sutunlari = [
        "urun_id", "urun_adi", "kategori", "alis_maliyeti",
        "satis_fiyati", "satilan_adet", "mevcut_stok", "yillik_talep_tahmini"
    ]
    ham_df[kayit_sutunlari].to_csv(CSV_YOLU, index=False)

def iletisim_verilerini_oku() -> pd.DataFrame:
    sutunlar = ["Tarih", "Firma Adı", "Yetkili Kişi", "Telefon", "E-posta", "Şehir / İlçe", "İlgilendiği Kategori", "Not / Talep"]
    if not os.path.exists(ILETISIM_CSV_YOLU):
        return pd.DataFrame(columns=sutunlar)
    return pd.read_csv(ILETISIM_CSV_YOLU)

def iletisim_kaydet(yeni_kayit_df: pd.DataFrame):
    mevcut = iletisim_verilerini_oku()
    guncel = pd.concat([mevcut, yeni_kayit_df], ignore_index=True)
    guncel.to_csv(ILETISIM_CSV_YOLU, index=False)

df = veriyi_oku()

# Sol Navigasyon Menüsü
st.sidebar.title("🧭 Sayfa Menüsü")
secilen_sayfa = st.sidebar.radio(
    "Görüntülemek istediğiniz bölümü seçin:",
    [
        "💰 Mağaza Genel Finansal Özet",
        "📊 Ürün Bazlı Net Kâr Durumu",
        "📋 Mağaza Satış ve Stok Tablosu",
        "➕ Ürün Ekle & Yönet",
        "🤖 Otonom Ajan Analizi ve Satış Politikası",
        "💬 AI Asistan (Canlı Sohbet)",
        "📍 Google Haritalar Satış Ağı",
        "📞 İletişim Bilgileri",
        "❓ Sıkça Sorulan Sorular",
        "ℹ️ Hakkımızda"
    ]
)

st.sidebar.divider()
if st.sidebar.button("🔄 Verileri Yenile"):
    st.rerun()

st.title("🛒 StokPulse — Perakende Karar Destek Sistemi", anchor=False)
st.markdown("Yöneylem Araştırması (OR), Düzeltici RAG (CRAG) ve AutoGen Çoklu Ajan Mimarisi")
st.divider()

# ==========================================
# SAYFA 1: MAĞAZA GENEL FİNANSAL ÖZET
# ==========================================
if secilen_sayfa == "💰 Mağaza Genel Finansal Özet":
    st.subheader("💰 Mağaza Genel Finansal Özet")

    genel_toplam_maliyet = df["Toplam Maliyet (TL)"].sum()
    genel_toplam_ciro = df["Toplam Ciro (TL)"].sum()
    genel_toplam_net_kar = df["Net Kâr (TL)"].sum()
    toplam_satilan_urun_adedi = int(df["satilan_adet"].sum())
    zarar_eden_sayisi = int((df["Net Kâr (TL)"] < 0).sum())
    toplam_zarar_tutari = df[df["Net Kâr (TL)"] < 0]["Net Kâr (TL)"].sum()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Toplam Net Kâr", f"{genel_toplam_net_kar:,.2f} TL")
    m2.metric("Toplam Ciro (Satış)", f"{genel_toplam_ciro:,.2f} TL")
    m3.metric("Toplam Ürün Maliyeti", f"{genel_toplam_maliyet:,.2f} TL")
    m4.metric("Zarar Eden Ürünler", f"{zarar_eden_sayisi} Ürün", delta=f"{toplam_zarar_tutari:,.2f} TL" if zarar_eden_sayisi > 0 else "0 TL", delta_color="inverse")

    st.write("")
    ozet_tablo_df = pd.DataFrame({
        "Finansal Gösterge": [
            "Toplam Satış Geliri (Ciro)",
            "Toplam Alış Maliyeti",
            "Toplam Net Kâr",
            "Zarar Eden Ürünlerin Toplam Zararı",
            "Ortalama Kâr Marjı (%)",
            "Toplam Satılan Ürün Miktarı",
            "Aktif Ürün Çeşidi Sayısı"
        ],
        "Değer": [
            f"{genel_toplam_ciro:,.2f} TL",
            f"{genel_toplam_maliyet:,.2f} TL",
            f"{genel_toplam_net_kar:,.2f} TL",
            f"{toplam_zarar_tutari:,.2f} TL ({zarar_eden_sayisi} ürün)",
            f"%{(genel_toplam_net_kar / genel_toplam_maliyet * 100):.1f}" if genel_toplam_maliyet > 0 else "%0",
            f"{toplam_satilan_urun_adedi:,} Adet",
            f"{len(df)} Ürün"
        ]
    })
    st.dataframe(ozet_tablo_df, use_container_width=True, hide_index=True)

# ==========================================
# SAYFA 2: ÜRÜN BAZLI NET KÂR DURUMU
# ==========================================
elif secilen_sayfa == "📊 Ürün Bazlı Net Kâr Durumu":
    st.subheader("📊 Ürün Bazlı Net Kâr / Zarar Durumu")

    f1, f2 = st.columns([2, 1])
    with f1:
        kategoriler = ["Tümü"] + sorted(df["kategori"].dropna().unique().tolist())
        secilen_kategori = st.selectbox("Kategoriye Göre Filtrele:", kategoriler)
    with f2:
        st.write("")
        st.write("")
        sadece_zarar = st.checkbox("🔻 Sadece Zarar Eden Ürünleri Göster")

    filtreli_df = df if secilen_kategori == "Tümü" else df[df["kategori"] == secilen_kategori]
    if sadece_zarar:
        filtreli_df = filtreli_df[filtreli_df["Net Kâr (TL)"] < 0]

    sirali_df = filtreli_df.sort_values(by="Net Kâr (TL)", ascending=False)

    if sirali_df.empty:
        st.info("Seçilen filtreye uygun ürün bulunamadı.")
    else:
        st.bar_chart(sirali_df.set_index("urun_adi")["Net Kâr (TL)"], height=450)
        
        st.markdown("#### 📋 Ürün Bazlı Kâr / Zarar Dökümü")
        kar_tablosu = sirali_df[["urun_id", "urun_adi", "kategori", "alis_maliyeti", "satis_fiyati", "Birim Kâr/Zarar (TL)", "satilan_adet", "Net Kâr (TL)"]].copy()
        kar_tablosu["Durum"] = kar_tablosu["Net Kâr (TL)"].apply(
            lambda x: "🔴 Zarar" if x < 0 else ("🟡 Başabaş / Satış Yok" if x == 0 else "🟢 Kârlı")
        )
        kar_tablosu = kar_tablosu.rename(columns={
            "urun_id": "Kod",
            "urun_adi": "Ürün Adı",
            "kategori": "Kategori",
            "alis_maliyeti": "Alış (TL)",
            "satis_fiyati": "Satış (TL)",
            "satilan_adet": "Satılan Adet"
        })
        st.dataframe(kar_tablosu, use_container_width=True, hide_index=True)

# ==========================================
# SAYFA 3: MAĞAZA SATIŞ VE STOK TABLOSU
# ==========================================
elif secilen_sayfa == "📋 Mağaza Satış ve Stok Tablosu":
    st.subheader("📋 Mağaza Satış ve Stok Tablosu")

    arama = st.text_input("Ürün Adı veya Kategori Ara:", placeholder="Örn: Süt, Temizlik, Peynir...")
    tablo_df = df.copy()
    if arama:
        tablo_df = tablo_df[
            tablo_df["urun_adi"].str.contains(arama, case=False, na=False) |
            tablo_df["kategori"].str.contains(arama, case=False, na=False)
        ]

    gosterilecek_df = tablo_df[["urun_id", "urun_adi", "kategori", "alis_maliyeti", "satis_fiyati", "satilan_adet", "mevcut_stok", "Net Kâr (TL)"]].rename(
        columns={
            "urun_id": "Kod",
            "urun_adi": "Ürün Adı",
            "kategori": "Kategori",
            "alis_maliyeti": "Alış (TL)",
            "satis_fiyati": "Satış (TL)",
            "satilan_adet": "Satılan Adet",
            "mevcut_stok": "Mevcut Stok"
        }
    )
    st.dataframe(gosterilecek_df, use_container_width=True, hide_index=True, height=600)

# ==========================================
# SAYFA 4: ÜRÜN EKLE & YÖNET
# ==========================================
elif secilen_sayfa == "➕ Ürün Ekle & Yönet":
    st.subheader("➕ Yeni Ürün Ekle")

    mevcut_kategoriler = sorted(df["kategori"].dropna().unique().tolist())

    c1, c2 = st.columns(2)
    with c1:
        urun_adi = st.text_input("Ürün Adı *", placeholder="Örn: Türk Kahvesi 100g")
        kategori_secim = st.selectbox("Kategori Seçin *", mevcut_kategoriler + ["+ Yeni Kategori Gir"])
        yeni_kategori = st.text_input("Yeni Kategori Adı (Yukarıda '+ Yeni Kategori Gir' seçtiyseniz)", placeholder="Örn: Kozmetik")
        mevcut_stok = st.number_input("Mevcut Stok Adedi *", min_value=0, value=25, step=1)
    with c2:
        alis_maliyeti = st.number_input("Alış Fiyatı (TL) *", min_value=0.01, value=20.00, step=0.50, format="%.2f")
        satis_fiyati = st.number_input("Satış Fiyatı (TL) *", min_value=0.01, value=26.00, step=0.50, format="%.2f")
        satilan_adet = st.number_input("Satılan Adet (Kâr/Zarar hesabı için) *", min_value=0, value=50, step=1)
        yillik_talep = st.number_input("Yıllık Talep Tahmini (EOQ için)", min_value=1, value=600, step=10)

    birim_fark = round(satis_fiyati - alis_maliyeti, 2)
    toplam_tahmini_kar = round(birim_fark * satilan_adet, 2)
    if toplam_tahmini_kar > 0:
        st.success(f"📈 **Canlı Hesaplama:** Birim Kâr: **+{birim_fark:,.2f} TL** | Toplam Net Kâr Etkisi: **+{toplam_tahmini_kar:,.2f} TL**")
    elif toplam_tahmini_kar < 0:
        st.error(f"📉 **Canlı Hesaplama (Zarar):** Birim Zarar: **{birim_fark:,.2f} TL** | Toplam Net Zarar Etkisi: **{toplam_tahmini_kar:,.2f} TL**")
    else:
        st.warning("⚖️ **Canlı Hesaplama:** Net Kâr/Zarar Etkisi: **0.00 TL** (Finansal özette kâr/zarar görünmesi için 'Satılan Adet' değerini 0'dan büyük girin.)")

    if st.button("💾 Ürünü Veritabanına Kaydet", type="primary"):
        son_kategori = yeni_kategori.strip() if kategori_secim == "+ Yeni Kategori Gir" else kategori_secim
        if not urun_adi.strip():
            st.error("Lütfen bir ürün adı girin.")
        elif not son_kategori:
            st.error("Lütfen kategori seçin veya yeni kategori adını yazın.")
        else:
            yeni_id = int(df["urun_id"].max()) + 1 if not df.empty else 101
            yeni_satir = pd.DataFrame([{
                "urun_id": yeni_id,
                "urun_adi": urun_adi.strip(),
                "kategori": son_kategori,
                "alis_maliyeti": round(alis_maliyeti, 2),
                "satis_fiyati": round(satis_fiyati, 2),
                "satilan_adet": int(satilan_adet),
                "mevcut_stok": int(mevcut_stok),
                "yillik_talep_tahmini": int(yillik_talep)
            }])
            guncel_df = pd.concat([df, yeni_satir], ignore_index=True)
            csv_kaydet(guncel_df)
            st.success(f"✅ '{urun_adi.strip()}' (Kod: {yeni_id}) kaydedildi!")
            st.rerun()

    st.divider()
    st.subheader("✏️ Mevcut Ürünleri Düzenle veya Sil")
    duzenlenebilir_sutunlar = [
        "urun_id", "urun_adi", "kategori", "alis_maliyeti",
        "satis_fiyati", "satilan_adet", "mevcut_stok", "yillik_talep_tahmini"
    ]
    duzenlenen_df = st.data_editor(
        df[duzenlenebilir_sutunlar],
        use_container_width=True,
        num_rows="dynamic",
        hide_index=True,
        column_config={
            "urun_id": st.column_config.NumberColumn("Kod", disabled=True),
            "urun_adi": st.column_config.TextColumn("Ürün Adı"),
            "kategori": st.column_config.TextColumn("Kategori"),
            "alis_maliyeti": st.column_config.NumberColumn("Alış (TL)", format="%.2f"),
            "satis_fiyati": st.column_config.NumberColumn("Satış (TL)", format="%.2f"),
            "satilan_adet": st.column_config.NumberColumn("Satılan Adet"),
            "mevcut_stok": st.column_config.NumberColumn("Mevcut Stok"),
            "yillik_talep_tahmini": st.column_config.NumberColumn("Yıllık Talep")
        }
    )

    if st.button("✅ Tablodaki Değişiklikleri Kaydet"):
        csv_kaydet(duzenlenen_df)
        st.success("Tüm değişiklikler kaydedildi!")
        st.rerun()

# ==========================================
# SAYFA 5: OTONOM AJAN ANALİZİ
# ==========================================
elif secilen_sayfa == "🤖 Otonom Ajan Analizi ve Satış Politikası":
    st.subheader("🤖 Otonom Ajan Analizi ve Satış Politikası Üretimi")
    varsayilan_gorev = "Mağazadaki ürünleri, stok durumlarını ve başvuran B2B firmaları analiz et; EOQ hesaplamalarını yap ve kârlılığı artıracak satış politikaları oluştur."
    kullanici_gorevi = st.text_input("Ajan Ekibine Görev Verin:", value=varsayilan_gorev)

    if st.button("Ajan Ekibini Çalıştır", type="primary"):
        with st.spinner("AutoGen ajanları verileri ve B2B firma başvurularını analiz ediyor..."):
            mesajlar = asyncio.run(sistemi_calistir(kullanici_gorevi))
            
            for msg in mesajlar:
                if msg.source == "user":
                    continue
                with st.expander(f"💬 {msg.source} Çıktısı", expanded=True):
                    st.markdown(msg.content)

# ==========================================
# SAYFA 6: AI ASİSTAN (CANLI SOHBET)
# ==========================================
elif secilen_sayfa == "💬 AI Asistan (Canlı Sohbet)":
    st.subheader("💬 StokPulse Yapay Zeka Asistanı")
    st.markdown("Mağazanın güncel stok, kâr/zarar, EOQ sipariş miktarları veya sistem mimarisi hakkında asistanımıza doğrudan soru sorabilirsiniz.")

    if "ai_asistan_gecmisi" not in st.session_state:
        st.session_state["ai_asistan_gecmisi"] = [
            {
                "role": "Asistan",
                "content": "Merhaba! Ben **StokPulse AI Asistan**. Mağazanızdaki tüm ürünlerin stok durumlarına, kâr/zarar verilerine ve EOQ hesaplamalarına hakimim. Size nasıl yardımcı olabilirim?"
            }
        ]

    st.caption("⚡ Hızlı Örnek Sorular:")
    q1, q2, q3 = st.columns(3)
    secilen_hizli_soru = None
    if q1.button("📉 Zarar eden ürünler hangileri?"):
        secilen_hizli_soru = "Mağazada şu an zarar eden ürünler hangileri ve toplam zararımız ne kadar?"
    if q2.button("📦 Kritik stok ve EOQ önerileri nedir?"):
        secilen_hizli_soru = "Stoğu kritik seviyeye düşen ürünler hangileri ve EOQ formülüne göre kaç adet sipariş vermeliyiz?"
    if q3.button("💰 En kârlı ürünler ve ölü stoklar?"):
        secilen_hizli_soru = "En çok net kâr getiren ürünler ile hiç satılmayan ölü stoklar hangileri?"

    if st.sidebar.button("🗑️ Sohbet Geçmişini Temizle"):
        st.session_state["ai_asistan_gecmisi"] = []
        st.rerun()

    for mesaj in st.session_state["ai_asistan_gecmisi"]:
        with st.chat_message("assistant" if mesaj["role"] == "Asistan" else "user"):
            st.markdown(mesaj["content"])

    kullanici_sorusu = st.chat_input("StokPulse AI Asistan'a sorunuzu yazın...")
    aktif_soru = secilen_hizli_soru or kullanici_sorusu

    if aktif_soru:
        st.session_state["ai_asistan_gecmisi"].append({"role": "Kullanıcı", "content": aktif_soru})
        with st.spinner("StokPulse AI Asistan veritabanını inceleyip yanıtlıyor..."):
            yanit = asyncio.run(ai_asistana_sor(aktif_soru, st.session_state["ai_asistan_gecmisi"]))
            st.session_state["ai_asistan_gecmisi"].append({"role": "Asistan", "content": yanit})
        st.rerun()

# ==========================================
# SAYFA 7: GOOGLE HARİTALAR SATIŞ AĞI
# ==========================================
elif secilen_sayfa == "📍 Google Haritalar Satış Ağı":
    st.subheader("📍 Google Haritalar Üzerinden Satış Yapılabilecek Firmalar")
    st.markdown("Mağazanızdaki ürünleri toptan veya perakende olarak satabileceğiniz yerel market, şarküteri, restoran ve tedarikçi firmaları haritada görüntüleyin ve aşağıdan iletişim bilgilerini çekin.")

    h1, h2, h3 = st.columns([2, 2, 1])
    with h1:
        sehir_ilce = st.text_input("Hedef Şehir / İlçe:", value="Keşan, Edirne", placeholder="Örn: Beşiktaş, İstanbul veya Edirne")
    with h2:
        kategoriler = ["Tümü"] + sorted(df["kategori"].dropna().unique().tolist())
        hedef_kategori = st.selectbox("Satış Yapılacak Ürün Kategorisi:", kategoriler)
    with h3:
        firma_tipi = st.selectbox("İşletme Türü:", ["Gıda Toptancısı", "Süpermarket", "Şarküteri", "Restoran & Kafe"])

    kategori_metni = "" if hedef_kategori == "Tümü" else hedef_kategori
    harita_sorgusu = f"{sehir_ilce} {kategori_metni} {firma_tipi}".strip()
    encoded_sorgu = urllib.parse.quote(harita_sorgusu)

    harita_embed_url = f"https://maps.google.com/maps?q={encoded_sorgu}&t=&z=13&ie=UTF8&iwloc=&output=embed"
    harita_dis_link = f"https://www.google.com/maps/search/?api=1&query={encoded_sorgu}"

    st.markdown(f"**🔍 Harita Sorgusu:** `{harita_sorgusu}` — [↗️ Google Haritalar'da Tam Ekran Aç]({harita_dis_link})")
    st.components.v1.iframe(harita_embed_url, height=450, scrolling=True)

    st.divider()
    st.subheader("📇 Haritadaki İşletmelerin İletişim Bilgilerini Çek ve Sırala")
    st.markdown("Harita üzerinde gördüğünüz belirli bir işletmenin adını yazarak veya bölgedeki tüm işletmeleri tarayarak **adres, e-posta, telefon ve web** bilgilerini aşağıda listeleyebilirsiniz.")

    c_ozel1, c_ozel2 = st.columns([3, 1])
    with c_ozel1:
        secilen_isletme_adi = st.text_input(
            "Haritadan Seçtiğiniz İşletme Adı (İsteğe Bağlı — Boş bırakırsanız bölgedeki tüm işletmeleri tarar):",
            placeholder="Örn: Bizim Toptan Satış Mağazaları veya Taysu Gıda"
        )
    with c_ozel2:
        st.write("")
        st.write("")
        cek_butonu = st.button("🔍 İletişim Bilgilerini Çek", type="primary", use_container_width=True)

    if cek_butonu:
        if bolgesel_firmalari_getir is None:
            st.error("`agents/ekip.py` dosyası güncel değil. Lütfen `agents/ekip.py` dosyasını güncelleyip kaydedin.")
        else:
            hedef_etiket = secilen_isletme_adi.strip() if secilen_isletme_adi.strip() else f"{sehir_ilce} ({firma_tipi})"
            with st.spinner(f"'{hedef_etiket}' için telefon, e-posta ve adres bilgileri çekiliyor..."):
                try:
                    sonuc = bolgesel_firmalari_getir(
                        sehir_ilce=sehir_ilce,
                        firma_tipi=firma_tipi,
                        kategori=hedef_kategori,
                        ozel_firma_adi=secilen_isletme_adi
                    )
                except TypeError:
                    sonuc = bolgesel_firmalari_getir(sehir_ilce, firma_tipi, hedef_kategori)

                if isinstance(sonuc, tuple):
                    bulunan_firmalar, hata_mesaji = sonuc
                else:
                    bulunan_firmalar = sonuc if isinstance(sonuc, list) else []
                    hata_mesaji = "Sonuç bulunamadı veya agents/ekip.py henüz GitHub'a gönderilmedi."
                if "harita_firma_listesi" not in st.session_state:
                    st.session_state["harita_firma_listesi"] = []

                if bulunan_firmalar:
                    mevcut_adlar = {x["İşletme / Firma Adı"].lower() for x in st.session_state["harita_firma_listesi"]}
                    eklenen = 0
                    for yeni_f in bulunan_firmalar:
                        if yeni_f["İşletme / Firma Adı"].lower() not in mevcut_adlar:
                            st.session_state["harita_firma_listesi"].append(yeni_f)
                            mevcut_adlar.add(yeni_f["İşletme / Firma Adı"].lower())
                            eklenen += 1
                    st.success(f"✅ **{hedef_etiket}** aramasından **{eklenen}** işletme iletişim listesine eklendi!")
                else:
                    st.error(f"⚠️ İşletme bilgisi çekilemedi: {hata_mesaji}")

    if st.session_state.get("harita_firma_listesi"):
        liste = st.session_state["harita_firma_listesi"]
        st.markdown(f"#### 📋 Çekilen İşletme İletişim Bilgileri ({len(liste)} İşletme)")
        firma_listesi_df = pd.DataFrame(liste)
        st.dataframe(firma_listesi_df, use_container_width=True, hide_index=True)

        col_dl, col_add, col_clr = st.columns([1.2, 2.3, 0.8])
        with col_dl:
            csv_export = firma_listesi_df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="📥 Listeyi Excel/CSV İndir",
                data=csv_export,
                file_name=f"{sehir_ilce.replace(' ', '_')}_isletme_iletisim.csv",
                mime="text/csv",
                use_container_width=True
            )
        with col_add:
            secilen_aktarim = st.selectbox(
                "B2B Ajan Görüşmesine Aktar:",
                firma_listesi_df["İşletme / Firma Adı"].tolist(),
                key="harita_aktarim_secim",
                label_visibility="collapsed"
            )
            if st.button("➕ Seçili İşletmeyi B2B İletişim Listesine Aktar", use_container_width=True):
                secili_satir = firma_listesi_df[firma_listesi_df["İşletme / Firma Adı"] == secilen_aktarim].iloc[0]
                yeni_b2b = pd.DataFrame([{
                    "Tarih": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
                    "Firma Adı": secili_satir["İşletme / Firma Adı"],
                    "Yetkili Kişi": "Satın Alma Yetkilisi",
                    "Telefon": secili_satir["Telefon"],
                    "E-posta": secili_satir["E-posta"],
                    "Şehir / İlçe": secili_satir["Açık Adres"],
                    "İlgilendiği Kategori": hedef_kategori if hedef_kategori != "Tümü" else "Genel",
                    "Not / Talep": f"Google Haritalar ({firma_tipi}) sayfasından aktarıldı."
                }])
                iletisim_kaydet(yeni_b2b)
                st.success(f"✅ **{secilen_aktarim}** B2B İletişim Listesine kaydedildi! Sol menüden **'📞 İletişim Bilgileri'** sayfasına geçip ajanla konuşturabilirsiniz.")
        with col_clr:
            if st.button("🗑️ Listeyi Temizle", use_container_width=True):
                st.session_state["harita_firma_listesi"] = []
                st.rerun()

# ==========================================
# SAYFA 8: İLETİŞİM BİLGİLERİ
# ==========================================
elif secilen_sayfa == "📞 İletişim Bilgileri":
    st.subheader("📞 Kurumsal İletişim & B2B İş Birliği Formu")
    st.markdown("Ürünlerimizi tedarik etmek veya mağazamızla toptan satış ortaklığı kurmak isteyen firmalar iletişim bilgilerini aşağıdan bırakabilir.")

    with st.container(border=True):
        c_info1, c_info2, c_info3 = st.columns(3)
        c_info1.markdown("**📍 Merkez Konum**\nKeşan / Edirne, Türkiye")
        c_info2.markdown("**📧 Kurumsal E-posta**\niletisim@stokpulse.com")
        c_info3.markdown("**☎️ B2B Satış Hattı**\n+90 (284) 000 00 00")

    st.write("")
    st.markdown("### 🤝 Bize Ulaşın (Firma Başvuru Formu)")

    f_col1, f_col2 = st.columns(2)
    with f_col1:
        firma_adi = st.text_input("Firma / İşletme Adı *", placeholder="Örn: Trakya Gıda Pazarlama Ltd. Şti.")
        yetkili_kisi = st.text_input("Yetkili Adı Soyadı *", placeholder="Örn: Ahmet Yılmaz")
        telefon = st.text_input("Telefon Numarası *", placeholder="Örn: 0532 000 00 00")
    with f_col2:
        eposta = st.text_input("Kurumsal E-posta *", placeholder="Örn: satin-alma@firma.com")
        firma_konum = st.text_input("Firma Şehir / İlçe *", placeholder="Örn: Edirne / Keşan")
        ilgi_kategori = st.multiselect(
            "Tedarik Etmek İstediğiniz Ürün Kategorileri",
            sorted(df["kategori"].dropna().unique().tolist()),
            default=[sorted(df["kategori"].dropna().unique().tolist())[0]] if not df.empty else []
        )

    talep_notu = st.text_area("Sipariş / İş Birliği Talebiniz", placeholder="Örn: Haftalık düzenli süt ürünleri ve temel gıda tedariki için fiyat teklifi almak istiyoruz.")

    if st.button("📩 İletişim Bilgilerini Gönder", type="primary"):
        if not firma_adi.strip() or not yetkili_kisi.strip() or not telefon.strip():
            st.error("Lütfen Firma Adı, Yetkili Kişi ve Telefon Numarası alanlarını eksiksiz doldurun.")
        else:
            yeni_iletisim = pd.DataFrame([{
                "Tarih": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
                "Firma Adı": firma_adi.strip(),
                "Yetkili Kişi": yetkili_kisi.strip(),
                "Telefon": telefon.strip(),
                "E-posta": eposta.strip(),
                "Şehir / İlçe": firma_konum.strip(),
                "İlgilendiği Kategori": ", ".join(ilgi_kategori) if ilgi_kategori else "Genel",
                "Not / Talep": talep_notu.strip()
            }])
            iletisim_kaydet(yeni_iletisim)
            st.success(f"✅ Teşekkürler **{firma_adi.strip()}**! İletişim bilgileriniz kaydedildi, B2B Satış Ajanımız ile aşağıdan hemen görüşebilirsiniz.")
            st.rerun()

    kayitli_talepler = iletisim_verilerini_oku()
    if not kayitli_talepler.empty:
        st.divider()
        st.subheader("📥 Bize Ulaşan Firmalar ve 🤖 B2B Satış Ajanı Görüşme Paneli")
        st.dataframe(kayitli_talepler, use_container_width=True, hide_index=True)

        csv_indir = kayitli_talepler.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="📥 Firma İletişim Listesini Excel/CSV Olarak İndir",
            data=csv_indir,
            file_name="firma_iletisim_listesi.csv",
            mime="text/csv"
        )

        st.write("")
        st.markdown("### 💬 Seçili Firma ile B2B Satış Ajanını Konuştur")
        st.caption("Ajan, firmanın talep ettiği kategorideki gerçek stok ve maliyet verilerimizi inceleyerek firmaya özel toptan teklif sunar ve pazarlık yapar.")

        firma_secenekleri = kayitli_talepler["Firma Adı"].tolist()
        secilen_firma_adi = st.selectbox("Görüşme Yapılacak Firmayı Seçin:", firma_secenekleri)
        secilen_firma_satiri = kayitli_talepler[kayitli_talepler["Firma Adı"] == secilen_firma_adi].iloc[-1].to_dict()

        sohbet_anahtari = f"b2b_sohbet_{secilen_firma_adi}"
        if sohbet_anahtari not in st.session_state:
            st.session_state[sohbet_anahtari] = []

        if st.button("🚀 Ajanın Firmaya İlk Toptan Satış Teklifini Hazırlamasını Sağla"):
            with st.spinner(f"B2B Satış Ajanı {secilen_firma_adi} için stokları kontrol edip teklif hazırlıyor..."):
                ilk_istek = (
                    f"Merhaba, ben {secilen_firma_satiri.get('Firma Adı')} firmasından {secilen_firma_satiri.get('Yetkili Kişi')}. "
                    f"{secilen_firma_satiri.get('İlgilendiği Kategori')} kategorisinde ürün tedarik etmek istiyoruz. "
                    f"Talebimiz: {secilen_firma_satiri.get('Not / Talep')}. Bize nasıl bir toptan teklif sunabilirsiniz?"
                )
                ajan_cevabi = asyncio.run(firma_ile_ajan_konustur(secilen_firma_satiri, ilk_istek, []))
                st.session_state[sohbet_anahtari].append({"role": "Firma Yetkilisi", "content": ilk_istek})
                st.session_state[sohbet_anahtari].append({"role": "B2B Satış Ajanı", "content": ajan_cevabi})

        for mesaj in st.session_state[sohbet_anahtari]:
            rol_ikon = "🏢" if mesaj["role"] == "Firma Yetkilisi" else "🤖"
            with st.chat_message("user" if mesaj["role"] == "Firma Yetkilisi" else "assistant"):
                st.markdown(f"**{rol_ikon} {mesaj['role']}:**\n\n{mesaj['content']}")

        yeni_soru = st.chat_input(f"{secilen_firma_adi} adına ajana yanıt yazın (Örn: 100 adet alırsak iskonto oranı ne olur?)...")
        if yeni_soru:
            st.session_state[sohbet_anahtari].append({"role": "Firma Yetkilisi", "content": yeni_soru})
            with st.spinner("B2B Satış Ajanı stok ve kâr marjını hesaplayarak yanıtlıyor..."):
                ajan_yaniti = asyncio.run(
                    firma_ile_ajan_konustur(secilen_firma_satiri, yeni_soru, st.session_state[sohbet_anahtari])
                )
                st.session_state[sohbet_anahtari].append({"role": "B2B Satış Ajanı", "content": ajan_yaniti})
            st.rerun()

# ==========================================
# SAYFA 9: SIKÇA SORULAN SORULAR (SSS)
# ==========================================
elif secilen_sayfa == "❓ Sıkça Sorulan Sorular":
    st.subheader("❓ Sıkça Sorulan Sorular (SSS)")
    st.markdown("Sistemin işleyişi, kullanılan matematiksel modeller, yapay zeka ajanları ve B2B iş ortaklığı süreçleri hakkında merak edilenler.")

    sss_verileri = [
        {
            "kategori": "Sistem & Yapay Zeka Mimarisi",
            "soru": "1. StokPulse diğer klasik stok takip programlarından nasıl ayrılır?",
            "cevap": (
                "Klasik stok yazılımları yalnızca mevcut stok miktarını ve geçmiş satışları listeler. "
                "**StokPulse** ise **Yöneylem Araştırması (EOQ)**, **Düzeltici RAG (CRAG)** ve **AutoGen Çoklu Ajan** "
                "mimarilerini birleştirerek stok risklerini otomatik tespit eder, zarar eden ürünleri yakalar ve "
                "mağaza sahibine literatür destekli somut satış ve fiyatlandırma eylem planları üretir."
            )
        },
        {
            "kategori": "Sistem & Yapay Zeka Mimarisi",
            "soru": "2. Yapay zeka ajanları sayısal hesaplamalarda hata veya halüsinasyon yapar mı?",
            "cevap": (
                "Hayır. Sistemde **Hibrit Deterministik Analiz Mimarisi** kullanılmaktadır. Kâr/zarar tabloları, "
                "kritik stok seviyeleri ve Ekonomik Sipariş Miktarı (EOQ) formülleri doğrudan Python ve Pandas/NumPy "
                "katmanında kesin matematiksel işlemlerle hesaplanır; yapay zeka ajanları bu doğrulanmış veriler "
                "üzerinden strateji ve yorum üretir."
            )
        },
        {
            "kategori": "Sistem & Yapay Zeka Mimarisi",
            "soru": "3. CRAG (Corrective RAG) modülü sistemde tam olarak ne işe yarar?",
            "cevap": (
                "CRAG modülü, Satış Stratejisti ajanının perakende kurallarını (örneğin *Loss Leader / Zarar Lideri*, "
                "*Çapraz Satış / Bundling* veya *Psikolojik Fiyatlandırma*) yerel vektör veritabanından (ChromaDB) "
                "sorgulamasını sağlar. Yerel bilgi tabanı yetersiz kalırsa Tavily API üzerinden gerçek zamanlı web "
                "doğrulaması yaparak güncel piyasa stratejilerini sisteme dahil eder."
            )
        },
        {
            "kategori": "Yöneylem Araştırması & Stok Yönetimi",
            "soru": "4. Optimal Sipariş Miktarı (EOQ) nasıl hesaplanmaktadır?",
            "cevap": (
                "EOQ (Ekonomik Sipariş Miktarı), yıllık talep tahmini ($D$), sabit sipariş maliyeti ($S$) ve birim "
                "elde tutma maliyetini ($H$) dengeleyen klasik yöneylem araştırması formülüyle hesaplanır:\n\n"
                "$$EOQ = \\sqrt{\\frac{2 \\cdot D \\cdot S}{H}}$$\n\n"
                "Bu sayede hem stoksuz kalma (yok satma) riski hem de depoda fazla ürün bekletme maliyeti en aza indirilir."
            )
        },
        {
            "kategori": "Yöneylem Araştırması & Stok Yönetimi",
            "soru": "5. Zarar eden veya hiç satılmayan (ölü stok) ürünler için sistem ne önerir?",
            "cevap": (
                "Alış maliyetinin altında satılan ürünler kırmızı uyarı ile işaretlenir; eğer ürün mağazaya müşteri "
                "çeken stratejik bir *Zarar Lideri (Loss Leader)* değilse fiyat revizyonu önerilir. Hiç satılmayan "
                "ölü stok ürünler için ise yüksek kârlı ürünlerle birlikte **paketleme (bundling)** veya promosyon kampanyaları oluşturulur."
            )
        },
        {
            "kategori": "Veri Yönetimi & Kullanım",
            "soru": "6. Yeni eklediğim veya güncellediğim ürünler grafiklere ve ajanlara anında yansır mı?",
            "cevap": (
                "Evet. **'➕ Ürün Ekle & Yönet'** sayfasından eklediğiniz her yeni ürün veya tabloda değiştirdiğiniz "
                "her fiyat/stok bilgisi anında `satis_verileri.csv` veritabanına kaydedilir. Genel Finansal Özet, "
                "Ürün Bazlı Net Kâr grafikleri ve AutoGen ajanları bir sonraki çalıştırmada doğrudan bu güncel verileri kullanır."
            )
        },
        {
            "kategori": "B2B İş Birliği & Satış Ağı",
            "soru": "7. Toptan alım yapmak isteyen firmalar sisteme nasıl ulaşabilir?",
            "cevap": (
                "Sol menüdeki **'📍 Google Haritalar Satış Ağı'** sayfasından bölgesel firmalar haritada görüntülenip "
                "iletişim bilgileri çekilebilir veya **'📞 İletişim Bilgileri'** sayfasındaki **Bize Ulaşın** formu "
                "doldurularak talep bırakılabilir. Kaydı alınan firmalar için **B2B Satış Temsilcisi Ajanı** özel toptan fiyat teklifi hazırlar."
            )
        }
    ]

    sss_kategorileri = ["Tümü"] + list(dict.fromkeys([item["kategori"] for item in sss_verileri]))
    secilen_sss_kat = st.selectbox("Konu Başlığına Göre Filtrele:", sss_kategorileri)

    arama_sss = st.text_input("Soru İçinde Ara:", placeholder="Örn: EOQ, CRAG, zarar, B2B, veri...")

    st.write("")
    bulunan_sayisi = 0
    for item in sss_verileri:
        if secilen_sss_kat != "Tümü" and item["kategori"] != secilen_sss_kat:
            continue
        if arama_sss and (arama_sss.lower() not in item["soru"].lower() and arama_sss.lower() not in item["cevap"].lower()):
            continue

        bulunan_sayisi += 1
        with st.expander(f"**{item['soru']}**  `[{item['kategori']}]`", expanded=(bulunan_sayisi == 1)):
            st.markdown(item["cevap"])

    if bulunan_sayisi == 0:
        st.info("Aramanızla eşleşen soru bulunamadı.")

    st.divider()
    st.info("💡 Listede yer almayan özel bir sorunuz veya B2B iş birliği talebiniz varsa **'📞 İletişim Bilgileri'** sekmesindeki formdan bize doğrudan ulaşabilirsiniz.")

# ==========================================
# SAYFA 10: HAKKIMIZDA
# ==========================================
elif secilen_sayfa == "ℹ️ Hakkımızda":
    st.subheader("ℹ️ Proje ve Geliştirici Ekip Hakkında")
    
    st.info(
        "**StokPulse — Agentic AI & CRAG Destekli Perakende Karar Destek Sistemi**, "
        "perakende işletmelerinin stok optimizasyonu, zarar eden ürün tespiti ve veriye dayalı "
        "satış politikası geliştirme süreçlerini otonom çoklu ajan (Multi-Agent) mimarisi ile otomatikleştirmek amacıyla geliştirilmiştir."
    )

    st.markdown("### 🛠️ Kullanılan Teknolojiler ve Yöntemler")
    t1, t2, t3 = st.columns(3)
    with t1:
        st.markdown("**🤖 Çoklu Ajan Mimarisi**\n* AutoGen Framework\n* Veri Analisti, Satış Stratejisti, B2B Temsilci & Orkestratör")
    with t2:
        st.markdown("**📐 Yöneylem Araştırması (OR)**\n* Ekonomik Sipariş Miktarı (EOQ)\n* Kritik Stok ve Zarar Lideri Analizi")
    with t3:
        st.markdown("**🧠 Düzeltici RAG (CRAG)**\n* ChromaDB Vektör Veritabanı\n* Tavily Gerçek Zamanlı Web Doğrulama")

    st.divider()
    st.markdown("### 👨‍💻 Projeyi Hazırlayanlar")

    ekip_uyeleri = [
        {
            "ad": "Doğukan Semiz",
            "rol": "Sistem Mimarisi & Agentic AI Geliştirici",
            "bolum": "Bilişim Sistemleri ve Teknolojileri"
        },
        {
            "ad": "Ekip Üyesi 2 (Ad Soyad)",
            "rol": "Veri Analizi & Yöneylem Araştırması (OR)",
            "bolum": "Bilişim Sistemleri ve Teknolojileri"
        },
        {
            "ad": "Ekip Üyesi 3 (Ad Soyad)",
            "rol": "CRAG Bilgi Tabanı & Literatür Entegrasyonu",
            "bolum": "Bilişim Sistemleri ve Teknolojileri"
        }
    ]

    sutunlar = st.columns(len(ekip_uyeleri))
    for idx, uye in enumerate(ekip_uyeleri):
        with sutunlar[idx]:
            with st.container(border=True):
                st.markdown(f"#### 👤 {uye['ad']}")
                st.caption(uye["bolum"])
                st.write(f"**Görev:** {uye['rol']}")