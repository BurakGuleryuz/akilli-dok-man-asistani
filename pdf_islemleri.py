from pypdf import PdfReader


def pdf_oku_ve_parcala(dosya_yolu: str, dosya_adi: str, parca_boyutu: int = 1000, ortusme: int = 200) -> list[dict]:
    """PDF dosyasını sayfa numaralarını koruyarak okur ve örtüşen (overlapping) metin parçalarına böler."""
    okuyucu = PdfReader(dosya_yolu)
    tum_parcalar = []
    parca_sayaci = 1

    for sayfa_no, sayfa in enumerate(okuyucu.pages, start=1):
        sayfa_metni = sayfa.extract_text() or ""
        sayfa_metni = sayfa_metni.strip()
        if not sayfa_metni:
            continue

        baslangic = 0
        metin_uzunlugu = len(sayfa_metni)

        while baslangic < metin_uzunlugu:
            bitis = baslangic + parca_boyutu
            parca_metni = sayfa_metni[baslangic:bitis].strip()

            if parca_metni:
                tum_parcalar.append({
                    "metin": parca_metni,
                    "kaynak": dosya_adi,
                    "sayfa": sayfa_no,
                    "parca_no": parca_sayaci
                })
                parca_sayaci += 1

            baslangic += (parca_boyutu - ortusme)

    return tum_parcalar