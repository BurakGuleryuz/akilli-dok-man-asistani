from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Yerelde kurulum gerektirmeyen SQLite veritabanı dosyası (Deploy aşamasında tek satırla PostgreSQL'e geçebiliriz)
SQLALCHEMY_DATABASE_URL = "sqlite:///./akilli_asistan.db"

# SQLite'ın FastAPI'nin çoklu iş parçacığı (multi-thread) yapısıyla sorunsuz çalışması için check_same_thread=False veriyoruz
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# Her API isteğinde veritabanıyla konuşacak oturum (session) fabrikası
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Tablo modellerimizin miras alacağı temel sınıf
Base = declarative_base()

# FastAPI uç noktalarında (endpoints) veritabanı oturumu açıp iş bitince güvenli kapatan yardımcı fonksiyon (Dependency)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()