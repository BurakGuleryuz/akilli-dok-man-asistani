from pydantic import BaseModel ,Field

class SoruIstegi(BaseModel):
    dokuman_id: int=Field(..., gt=0,description="Soru sorulacak dokümanın ID numarası (0'dan büyük olmalı)")
    soru: str = Field(min_length=5, max_length=500, description="Kullanıcının sorusu")
    detayli_cevap: bool =False # Kullanıcı göndermezse varsayılan olarak False kabul edilecek

class DokumanKayit(BaseModel):
    baslik: str = Field(...,min_length=3 )
    sayfa_sayisi : int =Field(..., gt=0, description="Dokümanın sayfa sayısı ")