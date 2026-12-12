import os
from datetime import datetime, timedelta, timezone
import jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from dotenv import load_dotenv

import models
from database import get_db

load_dotenv()

# Token imzalama anahtarı (.env dosyasından okunur, yoksa yedek anahtar kullanılır)
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "akilli-dokuman-asistani-gizli-anahtar-2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 saat geçerli bilet

# Şifre hashleme motoru
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# FastAPI'ye token'ın hangi uç noktadan alınacağını bildirir (Swagger UI'daki kilit ikonu için de gereklidir)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="giris-yap")

def sifre_hashle(sifre: str) -> str:
    """Düz metin şifreyi güvenli bcrypt hash'ine dönüştürür."""
    return pwd_context.hash(sifre)

def sifre_dogrula(duz_sifre: str, hashlenmis_sifre: str) -> bool:
    """Kullanıcının girdiği şifre ile veritabanındaki hash'i karşılaştırır."""
    return pwd_context.verify(duz_sifre, hashlenmis_sifre)

def erisim_tokeni_olustur(data: dict) -> str:
    """Kullanıcı bilgilerini içeren süreli bir JWT token üretir."""
    kopya_veri = data.copy()
    son_kullanma = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    kopya_veri.update({"exp": son_kullanma})
    return jwt.encode(kopya_veri, SECRET_KEY, algorithm=ALGORITHM)

def mevcut_kullaniciyi_getir(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> models.User:
    """İstekteki JWT token'ı çözer, geçerliyse veritabanından ilgili kullanıcıyı bulup döndürür."""
    kimlik_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Geçersiz veya süresi dolmuş oturum bileti.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        kullanici_adi: str = payload.get("sub")
        if kullanici_adi is None:
            raise kimlik_hatasi
    except jwt.PyJWTError:
        raise kimlik_hatasi

    kullanici = db.query(models.User).filter(models.User.kullanici_adi == kullanici_adi).first()
    if kullanici is None:
        raise kimlik_hatasi
    return kullanici