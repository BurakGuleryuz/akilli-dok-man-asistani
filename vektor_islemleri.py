import chromadb
# Verileri proje klasörüne kalıcı olarak kaydeden istemciyi başlat 
istemci = chromadb.PersistentClient(path="./chroma_veritabani")
# Doküman parçalarımızı tutacağımız koleksiyonu (tabloyu) oluştur veya getir
koleksiyon = istemci.get_or_create_collection(name="dokuman_parcalari")
def parcalari_vektore_kaydet(dosya_adi: str, parcalar: list[str]):
    """Metin parçalarını benzersiz ID'ler ve kaynak dosya bilgisiyle ChromaDB'ye kaydeder."""
    if not parcalar:
        return
    ids = [f"{dosya_adi}_parca_{i}" for i in range(len(parcalar))]
    metadatalar = [{"kaynak_dosya": dosya_adi, "parca_no": i} for i in range(len(parcalar))]
    # upsert: Aynı ID varsa günceller, yoksa yeni ekler (tekrar yüklemelerde hatayı önler)
    koleksiyon.upsert(
        ids=ids,
        metadatas=metadatalar,
        documents=parcalar
    )
def benzer_parcalari_bul(soru: str, adet: int = 3) -> list[dict]:
    #Kullanıcının sorusuna anlamsal olarak en yakın doküman parçalarını getirir
    sonuclar = koleksiyon.query(
        query_texts=[soru],
        n_results=adet
    )
    bulunanlar = []
    if sonuclar["documents"] and sonuclar["documents"][0]:
        for i in range(len(sonuclar["documents"][0])):
            bulunanlar.append({
                "metin": sonuclar["documents"][0][i],
                "kaynak": sonuclar["metadatas"][0][i]["kaynak_dosya"],
                "parca_no": sonuclar["metadatas"][0][i]["parca_no"]
            })
            
    return bulunanlar
def dokuman_vektorlerini_sil(dosya_adi: str):
    koleksiyon.delete (where={"kaynak_dosya": dosya_adi})
    