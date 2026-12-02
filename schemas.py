from pydantic import BaseModel, Field
from typing import List, Literal


class SoruIstegi(BaseModel):
    soru: str = Field(..., min_length=3, description="Dokümana sorulacak soru")
    dokuman_id: str | None = Field(default=None, description="Belirli bir PDF dosya adı (opsiyonel)")
    detayli_cevap: bool = Field(default=False, description="Detaylı analiz modu")


class RiskAnaliziIstegi(BaseModel):
    dokuman_id: str = Field(..., description="Risk analizi yapılacak PDF dosyasının tam adı (örn: sozlesme.pdf)")
    odak_alani: str | None = Field(
        default="Genel teknik, hukuki, operasyonel ve tutarlılık riskleri",
        description="Analizin yoğunlaşacağı özel bir alan varsa belirtin"
    )


class RiskMaddesi(BaseModel):
    baslik: str = Field(..., description="Tespit edilen riskin kısa başlığı")
    risk_seviyesi: Literal["Yüksek", "Orta", "Düşük"] = Field(..., description="Riskin kritik derecesi")
    kategori: str = Field(..., description="Risk kategorisi (Örn: Belirsizlik, Çelişki, Eksik Bilgi, Teknik Risk, Süre/Maliyet)")
    kaynak_sayfa: str = Field(..., description="Riskin tespit edildiği sayfa bilgisi (Örn: Sayfa 4)")
    aciklama: str = Field(..., description="Dokümandaki ifadeye dayalı risk açıklaması")
    oneri: str = Field(..., description="Bu riski gidermek için somut iyileştirme önerisi")


class RiskAnaliziRaporu(BaseModel):
    genel_degerlendirme: str = Field(..., description="Dokümanın genel risk profiline dair 2-3 cümlelik yönetici özeti")
    tespit_edilen_riskler: List[RiskMaddesi] = Field(default_factory=list, description="Tespit edilen risklerin listesi")