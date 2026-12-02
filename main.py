import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from schemas import SoruIstegi, RiskAnaliziIstegi
from pdf_islemleri import pdf_oku_ve_parcala
from vektor_islemleri import (
    parcalari_vektor_db_kaydet,
    benzer_parcalari_ara,
    dokuman_parcalarini_getir,
    dokuman_sil_vektor_db,
    yuklu_dokumanlari_listele
)
from llm_islemleri import cevap_uret, risk_analizi_uret

app = FastAPI(
    title="Akıllı Doküman Asistanı API",
    description="RAG tabanlı kaynak atıflı doküman soru-cevap ve yapılandırılmış risk analizi servisi.",
    version="1.5.0"
)

YUKLEME_KLASORU = "yuklenen_dokumanlar"
os.makedirs(YUKLEME_KLASORU, exist_ok=True)


@app.get("/", tags=["Sistem"])
def ana_sayfa():
    return {"mesaj": "Akıllı Doküman Asistanı aktif. Dokümantasyon için /docs adresine gidin."}


@app.get("/dokumanlar", tags=["Doküman Yönetimi"])
def dokumanlari_listele():
    dokumanlar = yuklu_dokumanlari_listele()
    return {
        "durum": "Başarılı",
        "toplam_dokuman": len(dokumanlar),
        "dokumanlar": dokumanlar
    }


@app.post("/dokuman-yukle", tags=["Doküman Yönetimi"])
async def dokuman_yukle(dosya: UploadFile = File(...)):
    if not dosya.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Yalnızca PDF dosyaları desteklenmektedir.")

    kayit_yolu = os.path.join(YUKLEME_KLASORU, dosya.filename)
    with open(kayit_yolu, "wb") as hedef:
        shutil.copyfileobj(dosya.file, hedef)

    try:
        parcalar = pdf_oku_ve_parcala(kayit_yolu, dosya.filename)
        kaydedilen_sayi = parcalari_vektor_db_kaydet(parcalar)
        return {
            "durum": "Başarılı",
            "dosya_adi": dosya.filename,
            "toplam_parca": kaydedilen_sayi,
            "mesaj": "Doküman başarıyla işlendi ve vektör veritabanına indekslendi."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF işleme hatası: {str(e)}")


@app.delete("/dokuman-sil/{dokuman_id}", tags=["Doküman Yönetimi"])
def dokuman_sil(dokuman_id: str):
    silinen_parca = dokuman_sil_vektor_db(dokuman_id)
    dosya_yolu = os.path.join(YUKLEME_KLASORU, dokuman_id)
    fiziksel_silindi = False

    if os.path.exists(dosya_yolu):
        os.remove(dosya_yolu)
        fiziksel_silindi = True

    if silinen_parca == 0 and not fiziksel_silindi:
        raise HTTPException(status_code=404, detail=f"'{dokuman_id}' adlı doküman bulunamadı.")

    return {
        "durum": "Başarılı",
        "silinen_dokuman": dokuman_id,
        "silinen_vektor_parcasi": silinen_parca,
        "fiziksel_dosya_silindi": fiziksel_silindi
    }


@app.post("/soru-sor", tags=["Soru-Cevap (RAG)"])
def soru_sor(istek: SoruIstegi):
    bulunan_parcalar = benzer_parcalari_ara(
        soru=istek.soru,
        dokuman_id=istek.dokuman_id
    )

    try:
        yanit = cevap_uret(
            soru=istek.soru,
            baglam_parcalari=bulunan_parcalar,
            detayli_cevap=istek.detayli_cevap
        )
        return {
            "durum": "Başarılı",
            "hedef_dokuman": istek.dokuman_id or "Tüm dokümanlar",
            "mod": "Detaylı analiz" if istek.detayli_cevap else "Özet",
            "sorulan_soru": istek.soru,
            "yapay_zeka_cevabı": yanit,
            "bulunan_alakali_bolumler": bulunan_parcalar
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/risk-analizi", tags=["Analiz ve Raporlama"])
def dokuman_risk_analizi(istek: RiskAnaliziIstegi):
    parcalar = dokuman_parcalarini_getir(istek.dokuman_id)
    if not parcalar:
        raise HTTPException(
            status_code=404,
            detail=f"'{istek.dokuman_id}' adlı doküman sistemde bulunamadı. Lütfen önce PDF yükleyin."
        )

    try:
        rapor = risk_analizi_uret(parcalar, istek.odak_alani)
        return {
            "durum": "Başarılı",
            "analiz_edilen_dokuman": istek.dokuman_id,
            "incelenen_parca_sayisi": len(parcalar),
            "odak_alani": istek.odak_alani,
            "risk_raporu": rapor
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))