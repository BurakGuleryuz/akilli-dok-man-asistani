import os #klasör yollarını birleştirmek
import shutil #dosyayı diske kopyalamak
from fastapi import FastAPI,UploadFile,File,HTTPException #düzenli hata fırlatmak için
from schemas import SoruIstegi, DokumanKayit
from pdf_islemleri import pdf_metin_cikar, metni_parcala
from vektor_islemleri import parcalari_vektore_kaydet, benzer_parcalari_bul
from llm_islemleri import cevap_uret

app=FastAPI(title="Akıllı Doküman Asistanı API")

@app.get("/")
def ana_sayfa():
    return {"mesaj":"Sistem Aktif! başarıyla tammalandı."}

@app.get("/saglik-kontrolu")
def health_check():
    return {"durum":"OK","version":"1.0.0"}
 
@app.get("/hakkinda")
def hakkinda():   
    return {"mesaj":"Bu bir akıllı doküman asistanıdır.","yazar":"Burak Güleryüz"}

@app.post("/soru-sor")
def soru_sor(istek: SoruIstegi):
    # Gelen veri Pydantic süzgecinden geçtiyse buraya ulaşır
    cevap_tipi="Detaylı analiz" if istek.detayli_cevap  else "Kısa Özet"
    eslesen_parcalar = benzer_parcalari_bul(istek.soru, adet=3)
    # LLM ile cevap üret
    yapay_zeka_cevabı = cevap_uret(istek.soru, eslesen_parcalar)
    bağlam_parçaları=eslesen_parcalar
    return{
            "yapay_zeka_cevabı": yapay_zeka_cevabı,
            "Durum":"Başarılı",
            "hedef_doküman": istek.dokuman_id,
            "soru": istek.soru,
            "mod":cevap_tipi,
            "sorulan_soru":istek.soru,
            "bulunan_alakali_bolumler": eslesen_parcalar
            }
@app.post("/dokuman-ekle")
def dokuman_ekle(istek: DokumanKayit):
    
    return{
        "Durum":"Başarılı",
        "doküman başlığı": istek.baslik,
        "sayfa sayısı": istek.sayfa_sayisi
    }
KLASOR_YOLU = "yuklenen_dokumanlar"
@app.post("/dokuman-yukle", status_code=201)
def dokuman_yukle(dosya: UploadFile = File(...)):
    # Klasör yoksa oluştur    
# 1. Güvenlik Kontrolü: Dosya uzantısı .pdf mi?
    if not dosya.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Sadece PDF dosyaları yüklenebilir."
        )
    # 2. Klasör yoksa oluştur (Garanti adım)
    os.makedirs(KLASOR_YOLU, exist_ok=True)
    # 2. Dosyanın kaydedileceği tam yolu oluştur (örn: yuklenen_dokumanlar/sozlesme.pdf)
    kayit_yolu=os.path.join(KLASOR_YOLU, dosya.filename)

    # 3. Gelen dosyayı diskteki klasöre kaydet
    with open(kayit_yolu,"wb" ) as hedef_dosya:
        shutil.copyfileobj(dosya.file,hedef_dosya)
    # 3. YENİ: PDF'ten metni çıkar ve parçalara (chunk) böl
    cikarilan_metin= pdf_metin_cikar(kayit_yolu)
    parcalar= metni_parcala(cikarilan_metin,parca_boyutu=500,cakisma=50)
    # YENİ: Parçaları vektör veritabanına kaydet
    parcalari_vektore_kaydet(dosya.filename, parcalar)
    return{
           "Durum":"Dosya başarıyla yüklendi",
           "dosya_adı": dosya.filename,
           "icerik_tipi": dosya.content_type,
           "kayit_yeri": kayit_yolu,
           "toplam_karakter_sayisi": len(cikarilan_metin),
           "olusturulan_parca_sayisi": len(parcalar),
           "ilk_parca_onizleme": parcalar[0] if parcalar else "Parça yok"   
    }

@app.delete("/dokuman-sil/{dosya_adi}")

def dokuman_sil(dosya_adi: str):
    dosya_yolu = os.path.join(KLASOR_YOLU, dosya_adi)
    
    # 1. Dosya gerçekten klasörde var mı kontrol et
    if not os.path.exists(dosya_yolu):
        raise HTTPException(
            status_code=404, 
            detail="Silinmek istenen dosya bulunamadı!"
        )
    
    # 2. Dosyayı diskten kalıcı olarak sil
    os.remove(dosya_yolu)
    import vektor_islemleri
    # 3. Vektör veritabanından ilgili doküman parçalarını sil
    vektor_islemleri.dokuman_vektorlerini_sil(dosya_adi)
    return {
        "durum": "Dosya başarıyla silindi",
        "silinen_dosya": dosya_adi
    }








