import streamlit as st
import requests

API_URL = "http://127.0.0.1:8001"

st.set_page_config(page_title="Akıllı Doküman Asistanı", page_icon="📄", layout="wide")
st.title("📄 Akıllı Doküman Asistanı (RAG & Risk Analizi)")

# Sol Menü: Doküman Yönetimi
with st.sidebar:
    st.header("📂 Doküman Yönetimi")
    yuklenen_pdf = st.file_uploader("Yeni PDF Yükle", type=["pdf"])
    if yuklenen_pdf and st.button("Sisteme İndeksle", use_container_width=True):
        with st.spinner("PDF parçalanıyor ve vektörleştiriliyor..."):
            res = requests.post(f"{API_URL}/dokuman-yukle", files={"dosya": (yuklenen_pdf.name, yuklenen_pdf.getvalue(), "application/pdf")})
            if res.status_code == 200:
                st.success(f"Yüklendi! ({res.json()['toplam_parca']} parça)")
            else:
                st.error(res.text)

    st.divider()
    st.subheader("Yüklü Dokümanlar")
    try:
        dok_res = requests.get(f"{API_URL}/dokumanlar").json()
        dokuman_listesi = [d["dokuman_id"] for d in dok_res.get("dokumanlar", [])]
    except Exception:
        dokuman_listesi = []
        st.warning("FastAPI sunucusuna (8001) ulaşılamıyor.")

    secili_dokuman = st.selectbox("Hedef Doküman Seçin", ["Tümü"] + dokuman_listesi)

# Ana Ekran: Sekmeler
tab1, tab2 = st.tabs(["💬 Kaynak Atıflı Soru-Cevap", "⚠️ Yapılandırılmış Risk Analizi"])

with tab1:
    soru = st.text_input("Dokümana ne sormak istersiniz?")
    detayli = st.checkbox("Detaylı ve maddeli analiz yap", value=True)
    if st.button("Soruyu Gönder") and soru:
        with st.spinner("Doküman taranıyor..."):
            payload = {
                "soru": soru,
                "dokuman_id": None if secili_dokuman == "Tümü" else secili_dokuman,
                "detayli_cevap": detayli
            }
            yanit = requests.post(f"{API_URL}/soru-sor", json=payload).json()
            st.markdown("### Yapay Zeka Yanıtı")
            st.write(yanit.get("yapay_zeka_cevabı", "Yanıt alınamadı."))

            with st.expander("🔍 Kullanılan Kaynak Parçaları ve Benzerlik Skorları"):
                for p in yanit.get("bulunan_alakali_bolumler", []):
                    st.info(f"**{p['kaynak']} — Sayfa {p['sayfa']}** (Mesafe: {p['benzerlik_mesafesi']})\n\n{p['metin']}")

with tab2:
    if secili_dokuman == "Tümü":
        st.info("Risk analizi başlatmak için sol menüden tek bir doküman seçin.")
    else:
        odak = st.text_input("Odaklanılacak Risk Alanı", value="Genel teknik, hukuki, operasyonel ve tutarlılık riskleri")
        if st.button("Risk Analizi Başlat"):
            with st.spinner(f"'{secili_dokuman}' baştan sona denetleniyor..."):
                r_res = requests.post(f"{API_URL}/risk-analizi", json={"dokuman_id": secili_dokuman, "odak_alani": odak}).json()
                rapor = r_res.get("risk_raporu", {})
                st.success(rapor.get("genel_degerlendirme", ""))

                for risk in rapor.get("tespit_edilen_riskler", []):
                    renk = "🔴" if risk["risk_seviyesi"] == "Yüksek" else ("🟠" if risk["risk_seviyesi"] == "Orta" else "🟢")
                    with st.container(border=True):
                        st.markdown(f"#### {renk} {risk['baslik']} (`{risk['risk_seviyesi']}` | {risk['kategori']} | {risk['kaynak_sayfa']})")
                        st.write(f"**Tespit:** {risk['aciklama']}")
                        st.write(f"**Öneri:** {risk['oneri']}")