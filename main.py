import os
import json
import time
import shutil
from typing import Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session
from pdf_islemleri import dokuman_oku_ve_parcala



import models
from database import engine, get_db
from auth import (
    sifre_hashle,
    sifre_dogrula,
    erisim_tokeni_olustur,
    mevcut_kullaniciyi_getir
)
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

# Veritabanı tablolarını (users) yoksa otomatik oluştur
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Akıllı Doküman Asistanı API",
    description="RAG tabanlı kaynak atıflı doküman soru-cevap ve yapılandırılmış risk analizi servisi.",
    version="2.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://akilli-dok-man-asistani.vercel.app",
        "*" # İstersen tüm adreslere açmak için sadece "*" da bırakabilirsin
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
YUKLEME_KLASORU = "yuklenen_dokumanlar"
os.makedirs(YUKLEME_KLASORU, exist_ok=True)


# --- OTOMATİK YENİDEN DENEME (RETRY) KALKANI ---

def otomatik_tekrarli_calistir(fonksiyon, *args, maksimum_deneme: int = 3, **kwargs):
    """Gemini API 503 (Yoğunluk) veya 429 (Hız Limiti) hatalarında otomatik bekleyip yeniden dener."""
    son_hata = None
    for deneme in range(1, maksimum_deneme + 1):
        try:
            return fonksiyon(*args, **kwargs)
        except Exception as e:
            son_hata = e
            hata_metni = str(e)
            gecici_yogunluk = any(kod in hata_metni for kod in ["503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "high demand"])
            if gecici_yogunluk and deneme < maksimum_deneme:
                bekleme = 2 * deneme  # 1. hatada 2 sn, 2. hatada 4 sn bekler
                time.sleep(bekleme)
                continue
            raise e
    raise son_hata


# --- KİMLİK DOĞRULAMA (AUTH) ŞEMALARI VE UÇ NOKTALARI ---

class KullaniciKayitIstegi(BaseModel):
    kullanici_adi: str
    email: str
    sifre: str


@app.post("/kayit-ol", tags=["Kimlik Doğrulama (Auth)"], status_code=status.HTTP_201_CREATED)
def kayit_ol(istek: KullaniciKayitIstegi, db: Session = Depends(get_db)):
    mevcut_kullanici = db.query(models.User).filter(
        (models.User.kullanici_adi == istek.kullanici_adi) | (models.User.email == istek.email)
    ).first()
    if mevcut_kullanici:
        raise HTTPException(
            status_code=400,
            detail="Bu kullanıcı adı veya e-posta adresi zaten kayıtlı."
        )

    yeni_kullanici = models.User(
        kullanici_adi=istek.kullanici_adi,
        email=istek.email,
        sifre_hash=sifre_hashle(istek.sifre)
    )
    db.add(yeni_kullanici)
    db.commit()
    db.refresh(yeni_kullanici)

    return {
        "durum": "Başarılı",
        "mesaj": f"'{yeni_kullanici.kullanici_adi}' kullanıcısı başarıyla oluşturuldu."
    }


@app.post("/giris-yap", tags=["Kimlik Doğrulama (Auth)"])
def giris_yap(
    form_verisi: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    kullanici = db.query(models.User).filter(
        models.User.kullanici_adi == form_verisi.username
    ).first()

    if not kullanici or not sifre_dogrula(form_verisi.password, kullanici.sifre_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı adı veya şifre hatalı.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = erisim_tokeni_olustur(data={"sub": kullanici.kullanici_adi})
    return {
        "access_token": token,
        "token_type": "bearer",
        "kullanici_adi": kullanici.kullanici_adi
    }


# --- SİSTEM VE KORUMALI UÇ NOKTALAR ---

@app.get("/", tags=["Sistem"])
def ana_sayfa():
    return {"mesaj": "Akıllı Doküman Asistanı aktif. Dokümantasyon için /docs adresine gidin."}


@app.get("/dokumanlar", tags=["Doküman Yönetimi"])
def dokumanlari_listele(mevcut_kullanici: models.User = Depends(mevcut_kullaniciyi_getir)):
    dokumanlar = yuklu_dokumanlari_listele(kullanici_id=mevcut_kullanici.id)
    return {
        "durum": "Başarılı",
        "kullanici": mevcut_kullanici.kullanici_adi,
        "toplam_dokuman": len(dokumanlar),
        "dokumanlar": dokumanlar
    }


DESTEKLENEN_UZANTILAR = (".pdf", ".docx", ".txt")


@app.post("/dokuman-yukle", tags=["Doküman Yönetimi"])
async def dokuman_yukle(
    dosya: UploadFile = File(...),
    mevcut_kullanici: models.User = Depends(mevcut_kullaniciyi_getir)
):
    if not dosya.filename or not dosya.filename.lower().endswith(DESTEKLENEN_UZANTILAR):
        raise HTTPException(
            status_code=400,
            detail="Yalnızca PDF (.pdf), Word (.docx) ve Metin (.txt) dosyaları desteklenmektedir."
        )

    kullanici_klasoru = os.path.join(YUKLEME_KLASORU, str(mevcut_kullanici.id))
    os.makedirs(kullanici_klasoru, exist_ok=True)
    kayit_yolu = os.path.join(kullanici_klasoru, dosya.filename)

    with open(kayit_yolu, "wb") as hedef:
        shutil.copyfileobj(dosya.file, hedef)

    try:
        parcalar = dokuman_oku_ve_parcala(kayit_yolu, dosya.filename)
        if not parcalar:
            raise ValueError("Doküman içerisinden okunabilir metin çıkarılamadı.")

        kaydedilen_sayi = parcalari_vektor_db_kaydet(parcalar, kullanici_id=mevcut_kullanici.id)
        return {
            "durum": "Başarılı",
            "yukleyen": mevcut_kullanici.kullanici_adi,
            "dosya_adi": dosya.filename,
            "toplam_parca": kaydedilen_sayi,
            "mesaj": "Doküman başarıyla işlendi ve vektör veritabanına indekslendi."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Doküman işleme hatası: {str(e)}")

@app.delete("/dokuman-sil/{dokuman_id}", tags=["Doküman Yönetimi"])
def dokuman_sil(
    dokuman_id: str,
    mevcut_kullanici: models.User = Depends(mevcut_kullaniciyi_getir)
):
    silinen_parca = dokuman_sil_vektor_db(dokuman_id, kullanici_id=mevcut_kullanici.id)
    dosya_yolu = os.path.join(YUKLEME_KLASORU, str(mevcut_kullanici.id), dokuman_id)
    fiziksel_silindi = False

    if os.path.exists(dosya_yolu):
        os.remove(dosya_yolu)
        fiziksel_silindi = True

    if silinen_parca == 0 and not fiziksel_silindi:
        raise HTTPException(status_code=404, detail=f"'{dokuman_id}' adlı doküman bulunamadı.")

    return {
        "durum": "Başarılı",
        "silen_kullanici": mevcut_kullanici.kullanici_adi,
        "silinen_dokuman": dokuman_id,
        "silinen_vektor_parcasi": silinen_parca,
        "fiziksel_dosya_silindi": fiziksel_silindi
    }


@app.post("/soru-sor", tags=["Soru-Cevap (RAG)"])
def soru_sor(
    istek: SoruIstegi,
    mevcut_kullanici: models.User = Depends(mevcut_kullaniciyi_getir),
    db: Session = Depends(get_db)
):
    bulunan_parcalar = benzer_parcalari_ara(
        soru=istek.soru,
        kullanici_id=mevcut_kullanici.id,
        dokuman_id=istek.dokuman_id
    )

    try:
        yanit = otomatik_tekrarli_calistir(
            cevap_uret,
            soru=istek.soru,
            baglam_parcalari=bulunan_parcalar,
            detayli_cevap=istek.detayli_cevap
        )

        # Kullanıcı mesajını ve AI yanıtını SQLite veritabanına kaydet
        kullanici_mesaji = models.ChatMessage(
            user_id=mevcut_kullanici.id,
            dokuman_id=istek.dokuman_id,
            role="user",
            content=istek.soru,
            sources_json=None
        )
        asistan_mesaji = models.ChatMessage(
            user_id=mevcut_kullanici.id,
            dokuman_id=istek.dokuman_id,
            role="assistant",
            content=yanit,
            sources_json=json.dumps(bulunan_parcalar, ensure_ascii=False)
        )
        db.add_all([kullanici_mesaji, asistan_mesaji])
        db.commit()

        return {
            "durum": "Başarılı",
            "hedef_dokuman": istek.dokuman_id or "Tüm dokümanlar",
            "mod": "Detaylı analiz" if istek.detayli_cevap else "Özet",
            "sorulan_soru": istek.soru,
            "yapay_zeka_cevabı": yanit,
            "bulunan_alakali_bolumler": bulunan_parcalar
        }
    except Exception as e:
        db.rollback()
        hata_metni = str(e)
        if "503" in hata_metni or "UNAVAILABLE" in hata_metni:
            raise HTTPException(
                status_code=503,
                detail="Yapay zeka sunucuları şu an aşırı yoğun. Lütfen birkaç saniye sonra tekrar deneyin."
            )
        raise HTTPException(status_code=500, detail=hata_metni)


@app.get("/sohbet-gecmisi", tags=["Soru-Cevap (RAG)"])
def sohbet_gecmisini_getir(
    dokuman_id: Optional[str] = None,
    mevcut_kullanici: models.User = Depends(mevcut_kullaniciyi_getir),
    db: Session = Depends(get_db)
):
    sorgu = db.query(models.ChatMessage).filter(models.ChatMessage.user_id == mevcut_kullanici.id)
    if dokuman_id:
        sorgu = sorgu.filter(models.ChatMessage.dokuman_id == dokuman_id)
    else:
        sorgu = sorgu.filter(models.ChatMessage.dokuman_id.is_(None))

    mesajlar = sorgu.order_by(models.ChatMessage.id.asc()).all()
    return {
        "mesajlar": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "sources": json.loads(m.sources_json) if m.sources_json else [],
                "tarih": m.olusturulma_tarihi.isoformat() if m.olusturulma_tarihi else None
            }
            for m in mesajlar
        ]
    }


@app.delete("/sohbet-gecmisi", tags=["Soru-Cevap (RAG)"])
def sohbet_gecmisini_temizle(
    dokuman_id: Optional[str] = None,
    mevcut_kullanici: models.User = Depends(mevcut_kullaniciyi_getir),
    db: Session = Depends(get_db)
):
    sorgu = db.query(models.ChatMessage).filter(models.ChatMessage.user_id == mevcut_kullanici.id)
    if dokuman_id:
        sorgu = sorgu.filter(models.ChatMessage.dokuman_id == dokuman_id)
    else:
        sorgu = sorgu.filter(models.ChatMessage.dokuman_id.is_(None))

    silinen_sayi = sorgu.delete(synchronize_session=False)
    db.commit()
    return {"durum": "Başarılı", "silinen_mesaj": silinen_sayi}

@app.post("/risk-analizi", tags=["Analiz ve Raporlama"])
def dokuman_risk_analizi(
    istek: RiskAnaliziIstegi,
    mevcut_kullanici: models.User = Depends(mevcut_kullaniciyi_getir)
):
    parcalar = dokuman_parcalarini_getir(istek.dokuman_id, kullanici_id=mevcut_kullanici.id)
    if not parcalar:
        raise HTTPException(
            status_code=404,
            detail=f"'{istek.dokuman_id}' adlı doküman sistemde bulunamadı. Lütfen önce PDF yükleyin."
        )

    try:
        rapor = otomatik_tekrarli_calistir(
                risk_analizi_uret,
                parcalar,
                istek.odak_alani or "Genel teknik, hukuki, operasyonel ve tutarlılık riskleri"
        )
        return {
            "durum": "Başarılı",
            "analiz_edilen_dokuman": istek.dokuman_id,
            "incelenen_parca_sayisi": len(parcalar),
            "odak_alani": istek.odak_alani,
            "risk_raporu": rapor
        }
    except Exception as e:
        hata_metni = str(e)
        if "503" in hata_metni or "UNAVAILABLE" in hata_metni:
            raise HTTPException(
                status_code=503,
                detail="Yapay zeka sunucuları şu an aşırı yoğun. Lütfen birkaç saniye sonra tekrar deneyin."
            )
        raise HTTPException(status_code=500, detail=hata_metni)