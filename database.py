"""
Modelos do banco de dados — Investigador
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/investigador.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Recall(Base):
    __tablename__ = "recalls"

    id = Column(Integer, primary_key=True, index=True)
    produto = Column(String(500), nullable=False)
    motivo = Column(Text)
    empresa = Column(String(300))
    data_recall = Column(String(20))
    classificacao = Column(String(50))  # Class I, II, III
    pais_origem = Column(String(50))
    fonte = Column(String(50))  # FDA, ANVISA, EMA
    status = Column(String(50))
    latitude = Column(Float)
    longitude = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)


class Discrepancy(Base):
    __tablename__ = "discrepancies"

    id = Column(Integer, primary_key=True, index=True)
    tipo = Column(String(50))  # recall, contract, death, drug
    titulo = Column(String(500), nullable=False)
    descricao = Column(Text)
    produto_fda = Column(String(500))
    produto_local = Column(String(500))
    similaridade = Column(Float)
    motivo_recall = Column(Text)
    empresa = Column(String(300))
    gravidade = Column(Integer)  # 0-10
    pais = Column(String(100))
    latitude = Column(Float)
    longitude = Column(Float)
    fontes = Column(Text)  # JSON com URLs
    data_detectado = Column(DateTime, default=datetime.utcnow)
    verificado = Column(Boolean, default=False)


class DataSource(Base):
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(200))
    url = Column(String(500))
    tipo = Column(String(50))  # API, scraping, manual
    confiabilidade = Column(String(20))  # ALTA, MÉDIA, BAIXA
    ultima_coleta = Column(DateTime)
    total_registros = Column(Integer, default=0)


def init_db():
    """Cria as tabelas se não existirem"""
    os.makedirs("data", exist_ok=True)
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency injection para FastAPI"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
