import chromadb

# Kalıcı ChromaDB istemcisi (ekstra paket gerektirmeyen varsayılan gömme modeli)
chroma_istemci = chromadb.PersistentClient(path="./chroma_veritabani")
koleksiyon = chroma_istemci.get_or_create_collection(name="akilli_dokumanlar")


def parcalari_vektor_db_kaydet(parcalar: list[dict], kullanici_id: int) -> int:
    """Parçalanmış metinleri metadata (kullanici_id, kaynak, sayfa, parca_no) ile ChromaDB'ye kaydeder."""
    if not parcalar:
        return 0

    ids = []
    documents = []
    metadatas = []

    for p in parcalar:
        benzersiz_id = f"u{kullanici_id}_{p['kaynak']}_s{p['sayfa']}_p{p['parca_no']}"
        ids.append(benzersiz_id)
        documents.append(p["metin"])
        metadatas.append({
            "kullanici_id": kullanici_id,
            "kaynak": p["kaynak"],
            "sayfa": p["sayfa"],
            "parca_no": p["parca_no"]
        })

    koleksiyon.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )
    return len(ids)


def benzer_parcalari_ara(
    soru: str,
    kullanici_id: int,
    dokuman_id: str | None = None,
    sonuc_sayisi: int = 5,
    max_mesafe: float = 1.35
) -> list[dict]:
    """Yalnızca ilgili kullanıcıya ait doküman parçaları içinde anlamsal arama yapar."""
    if dokuman_id:
        filtre = {
            "$and": [
                {"kullanici_id": kullanici_id},
                {"kaynak": dokuman_id}
            ]
        }
    else:
        filtre = {"kullanici_id": kullanici_id}

    sonuclar = koleksiyon.query(
        query_texts=[soru],
        n_results=sonuc_sayisi,
        where=filtre,
        include=["documents", "metadatas", "distances"]
    )

    if not sonuclar or not sonuclar.get("documents") or not sonuclar["documents"][0]:
        return []

    bulunanlar = []
    for metin, meta, mesafe in zip(
        sonuclar["documents"][0],
        sonuclar["metadatas"][0],
        sonuclar["distances"][0]
    ):
        if mesafe <= max_mesafe:
            bulunanlar.append({
                "metin": metin,
                "kaynak": meta.get("kaynak", "Bilinmiyor"),
                "sayfa": meta.get("sayfa", 1),
                "parca_no": meta.get("parca_no", 0),
                "benzerlik_mesafesi": round(float(mesafe), 4)
            })

    return bulunanlar


def dokuman_parcalarini_getir(dokuman_id: str, kullanici_id: int) -> list[dict]:
    """Belirtilen kullanıcıya ait dokümanın tüm parçalarını sayfa ve parça sırasına göre çeker."""
    sonuclar = koleksiyon.get(
        where={
            "$and": [
                {"kullanici_id": kullanici_id},
                {"kaynak": dokuman_id}
            ]
        },
        include=["documents", "metadatas"]
    )

    if not sonuclar or not sonuclar.get("documents"):
        return []

    parcalar = []
    for metin, meta in zip(sonuclar["documents"], sonuclar["metadatas"]):
        parcalar.append({
            "metin": metin,
            "kaynak": meta.get("kaynak", dokuman_id),
            "sayfa": meta.get("sayfa", 1),
            "parca_no": meta.get("parca_no", 0)
        })

    parcalar.sort(key=lambda x: (x["sayfa"], x["parca_no"]))
    return parcalar


def dokuman_sil_vektor_db(dokuman_id: str, kullanici_id: int) -> int:
    """Belirtilen kullanıcıya ait dokümanın vektör kayıtlarını ChromaDB'den siler."""
    mevcut = koleksiyon.get(
        where={
            "$and": [
                {"kullanici_id": kullanici_id},
                {"kaynak": dokuman_id}
            ]
        }
    )
    silinecek_idler = mevcut.get("ids", []) if mevcut else []

    if not silinecek_idler:
        return 0

    koleksiyon.delete(ids=silinecek_idler)
    return len(silinecek_idler)


def yuklu_dokumanlari_listele(kullanici_id: int) -> list[dict]:
    """Yalnızca ilgili kullanıcıya ait indekslenmiş benzersiz dokümanları ve parça sayılarını döndürür."""
    tum_kayitlar = koleksiyon.get(
        where={"kullanici_id": kullanici_id},
        include=["metadatas"]
    )
    if not tum_kayitlar or not tum_kayitlar.get("metadatas"):
        return []

    sayac = {}
    for meta in tum_kayitlar["metadatas"]:
        ad = meta.get("kaynak", "Bilinmiyor")
        sayac[ad] = sayac.get(ad, 0) + 1

    return [{"dokuman_id": k, "parca_sayisi": v} for k, v in sayac.items()]