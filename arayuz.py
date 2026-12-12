import time
import streamlit as st
import requests

API_URL = "http://127.0.0.1:8001"

st.set_page_config(
    page_title="DocuMind AI | Akıllı Doküman & Risk Analizi",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- ÖZEL CSS, GLASSMORPHISM VE ANİMASYON STİLLERİ ---
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif; }
.stApp {
    background: radial-gradient(circle at 15% 10%, rgba(59, 130, 246, 0.12) 0%, rgba(11, 15, 25, 1) 45%),
                radial-gradient(circle at 85% 85%, rgba(139, 92, 246, 0.10) 0%, rgba(11, 15, 25, 1) 50%);
}
.block-container { padding-top: 2rem; padding-bottom: 3rem; }
@keyframes floatLogo {
    0%, 100% { transform: translateY(0px); filter: drop-shadow(0 0 12px rgba(59, 130, 246, 0.45)); }
    50% { transform: translateY(-4px); filter: drop-shadow(0 0 20px rgba(139, 92, 246, 0.65)); }
}
.hero-wrapper {
    display: flex;
    align-items: center;
    gap: 18px;
    padding: 20px 26px;
    border-radius: 18px;
    background: linear-gradient(135deg, rgba(30, 41, 59, 0.65) 0%, rgba(15, 23, 42, 0.85) 100%);
    border: 1px solid rgba(99, 102, 241, 0.25);
    backdrop-filter: blur(12px);
    margin-bottom: 24px;
    box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.6);
}
.logo-box { animation: floatLogo 3.5s ease-in-out infinite; flex-shrink: 0; }
.hero-title {
    font-size: 1.85rem;
    font-weight: 800;
    margin: 0;
    background: linear-gradient(90deg, #FFFFFF 0%, #93C5FD 50%, #C4B5FD 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.02em;
}
.hero-subtitle { color: #94A3B8; font-size: 0.95rem; margin: 4px 0 0 0; }
.badge-pill {
    display: inline-block;
    padding: 3px 10px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: #60A5FA;
    background: rgba(59, 130, 246, 0.15);
    border: 1px solid rgba(59, 130, 246, 0.35);
    border-radius: 999px;
    margin-bottom: 6px;
}
.glass-card {
    background: rgba(17, 24, 39, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
    padding: 20px;
    backdrop-filter: blur(10px);
    transition: all 0.25s ease;
    margin-bottom: 14px;
}
.glass-card:hover {
    border-color: rgba(59, 130, 246, 0.45);
    transform: translateY(-2px);
    box-shadow: 0 12px 24px -8px rgba(59, 130, 246, 0.2);
}
.stButton > button {
    background: linear-gradient(135deg, #2563EB 0%, #4F46E5 100%);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    padding: 0.55rem 1.2rem;
    transition: all 0.25s ease;
    box-shadow: 0 4px 14px 0 rgba(37, 99, 235, 0.35);
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 20px rgba(79, 70, 229, 0.55);
    background: linear-gradient(135deg, #3B82F6 0%, #6366F1 100%);
}
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: rgba(15, 23, 42, 0.6);
    padding: 6px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.06);
}
.stTabs [data-baseweb="tab"] { border-radius: 8px; padding: 8px 18px; font-weight: 600; color: #94A3B8; }
.stTabs [aria-selected="true"] {
    background: rgba(59, 130, 246, 0.18) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(59, 130, 246, 0.4) !important;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F172A 0%, #090D16 100%);
    border-right: 1px solid rgba(255, 255, 255, 0.07);
}
</style>""", unsafe_allow_html=True)

# Girintisiz SVG Logo
SVG_LOGO = '<svg class="logo-box" width="54" height="54" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="docGrad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#3B82F6"/><stop offset="100%" stop-color="#8B5CF6"/></linearGradient></defs><rect x="4" y="4" width="56" height="56" rx="16" fill="url(#docGrad)" fill-opacity="0.18" stroke="url(#docGrad)" stroke-width="2.5"/><path d="M22 18H36L44 26V46C44 47.1046 43.1046 48 42 48H22C20.8954 48 20 47.1046 20 46V20C20 18.8954 20.8954 18 22 18Z" stroke="#93C5FD" stroke-width="2.2" stroke-linejoin="round"/><path d="M35 18V27H44" stroke="#93C5FD" stroke-width="2.2" stroke-linejoin="round"/><circle cx="32" cy="36" r="4" fill="#60A5FA"/><path d="M26 42H38" stroke="#C4B5FD" stroke-width="2.2" stroke-linecap="round"/></svg>'


def metin_akisi(metin: str):
    """Yanıtı ChatGPT tarzında kelime kelime akıcı şekilde ekrana yazar."""
    for kelime in metin.split(" "):
        yield kelime + " "
        time.sleep(0.025)


# Oturum (Session) değişkenlerini başlat
if "token" not in st.session_state:
    st.session_state["token"] = None
if "kullanici_adi" not in st.session_state:
    st.session_state["kullanici_adi"] = None


# --- 1. DURUM: GİRİŞ / KAYIT EKRANI ---
if st.session_state["token"] is None:
    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1.6, 1])

    with col2:
        st.markdown(f'<div class="hero-wrapper" style="justify-content: center; text-align: left;">{SVG_LOGO}<div><span class="badge-pill">Enterprise RAG Platform</span><h1 class="hero-title">DocuMind AI</h1><p class="hero-subtitle">Yapay Zeka Destekli Doküman İstihbaratı & Risk Analizi</p></div></div>', unsafe_allow_html=True)

        giris_sekmesi, kayit_sekmesi = st.tabs(["🔑 Oturum Aç", "✨ Yeni Hesap Oluştur"])

        with giris_sekmesi:
            with st.form("giris_formu"):
                k_adi = st.text_input("Kullanıcı Adı", placeholder="Kullanıcı adınızı girin")
                sifre = st.text_input("Şifre", type="password", placeholder="••••••••")
                giris_btn = st.form_submit_button("Platforma Giriş Yap →", use_container_width=True)

                if giris_btn:
                    if not k_adi or not sifre:
                        st.warning("Lütfen kullanıcı adı ve şifrenizi girin.")
                    else:
                        try:
                            res = requests.post(
                                f"{API_URL}/giris-yap",
                                data={"username": k_adi, "password": sifre}
                            )
                            if res.status_code == 200:
                                veri = res.json()
                                st.session_state["token"] = veri["access_token"]
                                st.session_state["kullanici_adi"] = veri["kullanici_adi"]
                                st.rerun()
                            else:
                                st.error(res.json().get("detail", "Giriş başarısız."))
                        except Exception as e:
                            st.error(f"Sunucuya bağlanılamadı: {e}")

        with kayit_sekmesi:
            with st.form("kayit_formu"):
                yeni_k_adi = st.text_input("Kullanıcı Adı Seçin", placeholder="Örn: burak_dev")
                yeni_email = st.text_input("Kurumsal veya Kişisel E-posta", placeholder="ornek@domain.com")
                yeni_sifre = st.text_input("Güçlü Bir Şifre Belirleyin", type="password", placeholder="••••••••")
                kayit_btn = st.form_submit_button("Hesabı Oluştur", use_container_width=True)

                if kayit_btn:
                    if not yeni_k_adi or not yeni_email or not yeni_sifre:
                        st.warning("Lütfen tüm alanları doldurun.")
                    else:
                        try:
                            res = requests.post(
                                f"{API_URL}/kayit-ol",
                                json={
                                    "kullanici_adi": yeni_k_adi,
                                    "email": yeni_email,
                                    "sifre": yeni_sifre
                                }
                            )
                            if res.status_code == 201:
                                st.success("Hesabınız hazır! 'Oturum Aç' sekmesinden giriş yapabilirsiniz.")
                            else:
                                st.error(res.json().get("detail", "Kayıt sırasında hata oluştu."))
                        except Exception as e:
                            st.error(f"Sunucuya bağlanılamadı: {e}")

    st.stop()


# --- 2. DURUM: ANA UYGULAMA PANELİ ---
headers = {"Authorization": f"Bearer {st.session_state['token']}"}

st.markdown(f'<div class="hero-wrapper">{SVG_LOGO}<div><span class="badge-pill">v2.1 • Multi-Tenant RAG Engine</span><h1 class="hero-title">DocuMind AI Çalışma Alanı</h1><p class="hero-subtitle">Sözleşmelerinizi ve teknik dokümanlarınızı saniyeler içinde sorgulayın, gizli riskleri tespit edin.</p></div></div>', unsafe_allow_html=True)

# Sol Menü (Sidebar)
with st.sidebar:
    st.markdown(f'<div class="glass-card" style="padding: 14px 16px; margin-bottom: 12px;"><div style="font-size: 0.78rem; color: #94A3B8;">AKTİF OTURUM</div><div style="font-size: 1.05rem; font-weight: 700; color: #F8FAFC; margin-top: 2px;">🟢 {st.session_state["kullanici_adi"]}</div></div>', unsafe_allow_html=True)

    if st.button("🚪 Güvenli Çıkış", use_container_width=True):
        st.session_state["token"] = None
        st.session_state["kullanici_adi"] = None
        st.rerun()

    st.divider()
    st.subheader("📂 Doküman Kasası")

    yuklenen_pdf = st.file_uploader("Yeni PDF Yükle", type=["pdf"], label_visibility="collapsed")
    if yuklenen_pdf and st.button("⚡ Yükle ve İndeksle", use_container_width=True):
        with st.status("Doküman işleniyor...", expanded=True) as durum:
            st.write("📄 PDF sayfaları ayrıştırılıyor...")
            res = requests.post(
                f"{API_URL}/dokuman-yukle",
                files={"dosya": (yuklenen_pdf.name, yuklenen_pdf.getvalue(), "application/pdf")},
                headers=headers
            )
            if res.status_code == 200:
                st.write("🧠 Vektör gömmeleri (Embeddings) oluşturuldu.")
                durum.update(label="İndeksleme tamamlandı!", state="complete", expanded=False)
                time.sleep(0.6)
                st.rerun()
            else:
                durum.update(label="Hata oluştu", state="error")
                st.error(res.json().get("detail", "Yükleme hatası."))

    # Kullanıcıya özel doküman listesini çek
    dokuman_listesi = []
    try:
        liste_res = requests.get(f"{API_URL}/dokumanlar", headers=headers)
        if liste_res.status_code == 200:
            ham_liste = liste_res.json().get("dokumanlar", [])
            dokuman_listesi = [
                d["dokuman_id"] if isinstance(d, dict) else d for d in ham_liste
            ]
        elif liste_res.status_code == 401:
            st.session_state["token"] = None
            st.rerun()
    except Exception:
        st.warning("Backend sunucusuna bağlanılamadı.")

    st.markdown("<br>", unsafe_allow_html=True)
    secili_dokuman = st.selectbox(
        "🎯 Hedef Doküman Seçimi",
        options=["Tüm Dokümanlar"] + dokuman_listesi
    )

    if secili_dokuman != "Tüm Dokümanlar":
        if st.button("🗑️ Seçili Dokümanı Sil", use_container_width=True):
            sil_res = requests.delete(f"{API_URL}/dokuman-sil/{secili_dokuman}", headers=headers)
            if sil_res.status_code == 200:
                st.success("Doküman silindi.")
                time.sleep(0.5)
                st.rerun()

# Üst Bilgi Kartları
m1, m2, m3 = st.columns(3)
with m1:
    st.metric(label="Kasadaki Doküman Sayısı", value=f"{len(dokuman_listesi)} PDF")
with m2:
    st.metric(label="Aktif Çalışma Kapsamı", value=secili_dokuman if len(secili_dokuman) < 22 else secili_dokuman[:19] + "...")
with m3:
    st.metric(label="Yapay Zeka Motoru", value="Gemini RAG • Aktif")

st.markdown("<br>", unsafe_allow_html=True)

# Ana Sekmeler
sekme1, sekme2 = st.tabs(["💬 Akıllı Soru & Cevap (RAG)", "🛡️ Otomatik Risk Analizi"])

with sekme1:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    soru = st.text_input(
        "Dokümanlarınıza soru sorun",
        placeholder="Örn: Sözleşmedeki fesih bildirim süresi ve cezai şartlar nelerdir?"
    )
    col_opt1, col_opt2 = st.columns([3, 1])
    with col_opt1:
        detayli = st.checkbox("🔍 Derinlemesine analiz modu (Daha kapsamlı açıklama üretir)")
    with col_opt2:
        sor_btn = st.button("Yanıt Üret ✨", use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if sor_btn:
        if not soru.strip():
            st.warning("Lütfen önce bir soru yazın.")
        else:
            with st.status("Vektör veritabanı taranıyor...", expanded=True) as status:
                st.write("🔎 Anlamsal olarak en yakın paragraflar bulunuyor...")
                hedef = None if secili_dokuman == "Tüm Dokümanlar" else secili_dokuman
                res = requests.post(
                    f"{API_URL}/soru-sor",
                    json={"soru": soru, "dokuman_id": hedef, "detayli_cevap": detayli},
                    headers=headers
                )
                if res.status_code == 200:
                    status.update(label="Yanıt hazırlandı!", state="complete", expanded=False)
                    veri = res.json()

                    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
                    st.markdown("#### 🤖 DocuMind AI Yanıtı")
                    st.write_stream(metin_akisi(veri["yapay_zeka_cevabı"]))
                    st.markdown('</div>', unsafe_allow_html=True)

                    with st.expander("📚 Doğrulanmış Kaynak Atıfları (Kanıt Parçaları)"):
                        for p in veri.get("bulunan_alakali_bolumler", []):
                            kaynak_adi = p.get("kaynak") or p.get("dokuman_id", "Doküman")
                            mesafe = p.get("benzerlik_mesafesi") or p.get("mesafe", "-")
                            st.info(f"**📄 {kaynak_adi} — Sayfa {p.get('sayfa')}** (Uzaklık Skoru: `{mesafe}`)\n\n{p.get('metin')}")
                else:
                    status.update(label="İşlem başarısız", state="error")
                    st.error(res.json().get("detail", "Bir hata oluştu."))

with sekme2:
    if secili_dokuman == "Tüm Dokümanlar":
        st.info("👈 Risk taraması başlatmak için sol menüdeki **Hedef Doküman Seçimi** kutusundan tek bir PDF seçin.")
    else:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        odak = st.text_input(
            "Özel Odak Alanı (Opsiyonel)",
            placeholder="Örn: Tek taraflı fesih, tazminat limitleri, gizlilik ihlali..."
        )
        risk_btn = st.button("🛡️ Kapsamlı Risk Taramasını Başlat")
        st.markdown('</div>', unsafe_allow_html=True)

        if risk_btn:
            with st.status(f"'{secili_dokuman}' taranıyor...", expanded=True) as status:
                st.write("📑 Tüm doküman bölümleri yapılandırılmış şema ile analiz ediliyor...")
                res = requests.post(
                    f"{API_URL}/risk-analizi",
                    json={"dokuman_id": secili_dokuman, "odak_alani": odak if odak.strip() else None},
                    headers=headers
                )
                if res.status_code == 200:
                    status.update(label="Risk raporu oluşturuldu!", state="complete", expanded=False)
                    rapor = res.json()["risk_raporu"]
                    riskler = rapor.get("riskler", [])

                    yuksek_sayi = sum(1 for r in riskler if "yüksek" in r.get("risk_seviyesi", "").lower())
                    orta_sayi = sum(1 for r in riskler if "orta" in r.get("risk_seviyesi", "").lower())
                    dusuk_sayi = len(riskler) - yuksek_sayi - orta_sayi

                    r1, r2, r3, r4 = st.columns(4)
                    r1.metric("Toplam Bulgu", len(riskler))
                    r2.metric("🔴 Yüksek Risk", yuksek_sayi)
                    r3.metric("🟠 Orta Risk", orta_sayi)
                    r4.metric("🟢 Düşük Risk", dusuk_sayi)

                    st.markdown(f'<div class="glass-card"><h4 style="margin-top:0; color:#93C5FD;">📋 Yönetici Özeti</h4><p style="color:#E2E8F0; line-height:1.6;">{rapor.get("genel_ozet", "")}</p></div>', unsafe_allow_html=True)

                    st.subheader("🚨 Tespit Edilen Risk Maddeleri")
                    for risk in riskler:
                        seviye = risk.get("risk_seviyesi", "").lower()
                        baslik = f"[{risk.get('risk_seviyesi')}] {risk.get('risk_basligi')} — Sayfa {risk.get('sayfa_numarasi')}"
                        if "yüksek" in seviye:
                            st.error(f"**{baslik}**\n\n{risk.get('aciklama')}\n\n💡 **Aksiyon Önerisi:** {risk.get('oneri')}")
                        elif "orta" in seviye:
                            st.warning(f"**{baslik}**\n\n{risk.get('aciklama')}\n\n💡 **Aksiyon Önerisi:** {risk.get('oneri')}")
                        else:
                            st.success(f"**{baslik}**\n\n{risk.get('aciklama')}\n\n💡 **Aksiyon Önerisi:** {risk.get('oneri')}")
                else:
                    status.update(label="Analiz başarısız", state="error")
                    st.error(res.json().get("detail", "Risk analizi başarısız."))