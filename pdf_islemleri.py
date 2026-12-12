import os
from pypdf import PdfReader
from docx import Document


def _metni_parcala(metin: str, dosya_adi: str, sayfa_no: int, baslangic_sayaci: int, parca_boyutu: int, ortusme: int) -> tuple[list[dict], int]:
    """Verilen metni örtüşen (overlapping) parçalara böler ve güncel sayaçla birlikte döndürür."""
    parcalar = []
    parca_sayaci = baslangic_sayaci
    baslangic = 0
    metin_uzunlugu = len(metin)

    while baslangic < metin_uzunlugu:
        bitis = baslangic + parca_boyutu
        parca_metni = metin[baslangic:bitis].strip()

        if parca_metni:
            parcalar.append({
                "metin": parca_metni,
                "kaynak": dosya_adi,
                "sayfa": sayfa_no,
                "parca_no": parca_sayaci
            })
            parca_sayaci += 1

        baslangic += (parca_boyutu - ortusme)

    return parcalar, parca_sayaci


def pdf_oku_ve_parcala(dosya_yolu: str, dosya_adi: str, parca_boyutu: int = 1000, ortusme: int = 200) -> list[dict]:
    """PDF dosyasını sayfa numaralarını koruyarak okur ve örtüşen metin parçalarına böler."""
    okuyucu = PdfReader(dosya_yolu)
    tum_parcalar = []
    parca_sayaci = 1

    for sayfa_no, sayfa in enumerate(okuyucu.pages, start=1):
        sayfa_metni = (sayfa.extract_text() or "").strip()
        if not sayfa_metni:
            continue

        yeni_parcalar, parca_sayaci = _metni_parcala(
            sayfa_metni, dosya_adi, sayfa_no, parca_sayaci, parca_boyutu, ortusme
        )
        tum_parcalar.extend(yeni_parcalar)

    return tum_parcalar


def docx_oku_ve_parcala(dosya_yolu: str, dosya_adi: str, parca_boyutu: int = 1000, ortusme: int = 200) -> list[dict]:
    """Word (.docx) dosyasının paragraf ve tablolarını okur, sanal sayfa numaralarıyla parçalar."""
    doc = Document(dosya_yolu)
    satirlar = []

    for p in doc.paragraphs:
        if p.text.strip():
            satirlar.append(p.text.strip())

    for tablo in doc.tables:
        for satir in tablo.rows:
            hucreler = [h.text.strip() for h in satir.cells if h.text.strip()]
            if hucreler:
                satirlar.append(" | ".join(hucreler))

    tam_metin = "\n".join(satirlar).strip()
    if not tam_metin:
        return []

    tum_parcalar = []
    parca_sayaci = 1
    sanal_sayfa_boyutu = 3000

    for idx in range(0, len(tam_metin), sanal_sayfa_boyutu):
        sayfa_no = (idx // sanal_sayfa_boyutu) + 1
        bolum_metni = tam_metin[idx:idx + sanal_sayfa_boyutu].strip()
        yeni_parcalar, parca_sayaci = _metni_parcala(
            bolum_metni, dosya_adi, sayfa_no, parca_sayaci, parca_boyutu, ortusme
        )
        tum_parcalar.extend(yeni_parcalar)

    return tum_parcalar


def txt_oku_ve_parcala(dosya_yolu: str, dosya_adi: str, parca_boyutu: int = 1000, ortusme: int = 200) -> list[dict]:
    """Düz metin (.txt) dosyasını UTF-8 / Latin-1 uyumlu okuyup parçalar."""
    try:
        with open(dosya_yolu, "r", encoding="utf-8") as f:
            tam_metin = f.read().strip()
    except UnicodeDecodeError:
        with open(dosya_yolu, "r", encoding="latin-1") as f:
            tam_metin = f.read().strip()

    if not tam_metin:
        return []

    tum_parcalar = []
    parca_sayaci = 1
    sanal_sayfa_boyutu = 3000

    for idx in range(0, len(tam_metin), sanal_sayfa_boyutu):
        sayfa_no = (idx // sanal_sayfa_boyutu) + 1
        bolum_metni = tam_metin[idx:idx + sanal_sayfa_boyutu].strip()
        yeni_parcalar, parca_sayaci = _metni_parcala(
            bolum_metni, dosya_adi, sayfa_no, parca_sayaci, parca_boyutu, ortusme
        )
        tum_parcalar.extend(yeni_parcalar)

    return tum_parcalar


def dokuman_oku_ve_parcala(dosya_yolu: str, dosya_adi: str, parca_boyutu: int = 1000, ortusme: int = 200) -> list[dict]:
    """Dosya uzantısına (.pdf, .docx, .txt) göre uygun okuyucuyu seçip parçalar."""
    uzanti = os.path.splitext(dosya_adi)[1].lower()

    if uzanti == ".pdf":
        return pdf_oku_ve_parcala(dosya_yolu, dosya_adi, parca_boyutu, ortusme)
    elif uzanti == ".docx":
        return docx_oku_ve_parcala(dosya_yolu, dosya_adi, parca_boyutu, ortusme)
    elif uzanti == ".txt":
        return txt_oku_ve_parcala(dosya_yolu, dosya_adi, parca_boyutu, ortusme)
    else:
        raise ValueError(f"Desteklenmeyen dosya formatı: {uzanti}. Sadece .pdf, .docx ve .txt yüklenebilir.")