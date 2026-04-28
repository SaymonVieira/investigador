"""
Rotas da API — Investigador
"""
from fastapi import APIRouter, Query, Depends
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from database import get_db, Recall, Discrepancy
from scrapers.fda_recalls import FDARecallScraper
from scrapers.geocoder import geocode_city
from scrapers.transparencia import TransparenciaScraper
from analysis.cross_checker import CrossChecker

router = APIRouter()
scraper = FDARecallScraper()
transparencia = TransparenciaScraper()
checker = CrossChecker()


@router.get("/api")
def root():
    return {
        "nome": "Investigador API",
        "descricao": "Sistema de Cruzamento de Dados Públicos",
        "versao": "0.1.0",
        "endpoints": [
            "/api/recalls",
            "/api/discrepancies",
            "/api/stats",
            "/api/collect",
        ],
    }


@router.get("/api/recalls")
def get_recalls(
    category: Optional[str] = Query(None, description="drug, food, device"),
    days: int = Query(30, description="Últimos X dias"),
    min_class: Optional[str] = Query(None, description="Class I, Class II, Class III"),
    db: Session = Depends(get_db),
):
    """Retorna recalls do banco de dados"""
    query = db.query(Recall)

    if category:
        query = query.filter(Recall.fonte == f"FDA-{category}")
    if min_class:
        query = query.filter(Recall.classificacao.contains(min_class))

    recalls = query.order_by(Recall.created_at.desc()).limit(500).all()

    return {
        "total": len(recalls),
        "data": [
            {
                "id": r.id,
                "produto": r.produto,
                "motivo": r.motivo,
                "empresa": r.empresa,
                "data_recall": r.data_recall,
                "classificacao": r.classificacao,
                "pais_origem": r.pais_origem,
                "fonte": r.fonte,
                "latitude": r.latitude,
                "longitude": r.longitude,
            }
            for r in recalls
        ],
    }


@router.get("/api/discrepancies")
def get_discrepancies(
    tipo: Optional[str] = Query(None, description="recall, contract, death, drug"),
    min_severity: int = Query(0, description="Gravidade mínima 0-10"),
    db: Session = Depends(get_db),
):
    """Retorna discrepâncias detectadas"""
    query = db.query(Discrepancy).filter(Discrepancy.gravidade >= min_severity)

    if tipo:
        query = query.filter(Discrepancy.tipo == tipo)

    discs = query.order_by(Discrepancy.gravidade.desc()).limit(500).all()

    return {
        "total": len(discs),
        "data": [
            {
                "id": d.id,
                "tipo": d.tipo,
                "titulo": d.titulo,
                "descricao": d.descricao,
                "produto_fda": d.produto_fda,
                "produto_local": d.produto_local,
                "similaridade": d.similaridade,
                "motivo_recall": d.motivo_recall,
                "empresa": d.empresa,
                "gravidade": d.gravidade,
                "pais": d.pais,
                "latitude": d.latitude,
                "longitude": d.longitude,
                "fontes": d.fontes,
                "verificado": d.verificado,
            }
            for d in discs
        ],
    }


@router.post("/api/collect")
def collect_data(
    category: str = Query("drug", description="drug, food, device"),
    days: int = Query(365, description="Últimos X dias (0 = todos)"),
    db: Session = Depends(get_db),
):
    """Coleta recalls da FDA e salva no banco"""
    # Buscar da API
    df = scraper.fetch_recalls(category=category, days=days)

    if df.empty:
        return {"message": "Nenhum recall encontrado", "coletados": 0}

    # Salvar no banco com geocodificação
    count = 0
    geocoded = 0
    for _, row in df.iterrows():
        # Geocodificar cidade/estado
        lat, lon = None, None
        city = row.get("cidade", "")
        state = row.get("estado", "")
        coords = geocode_city(city, state)
        if coords:
            lat, lon = coords
            geocoded += 1

        recall = Recall(
            produto=row["produto"],
            motivo=row["motivo"],
            empresa=row["empresa"],
            data_recall=row["data_recall"],
            classificacao=row["classificacao"],
            pais_origem=row["pais_origem"],
            fonte=f"FDA-{category}",
            status=row["status"],
            latitude=lat,
            longitude=lon,
        )
        db.add(recall)
        count += 1

    db.commit()

    return {
        "message": f"Coleta concluída",
        "fonte": f"FDA ({category})",
        "coletados": count,
        "geocodificados": geocoded,
        "periodo": f"últimos {days} dias",
    }


@router.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    """Estatísticas gerais do sistema"""
    total_recalls = db.query(Recall).count()
    total_discrepancies = db.query(Discrepancy).count()
    alta_gravidade = db.query(Discrepancy).filter(Discrepancy.gravidade >= 7).count()
    total_contratos = db.query(Recall).filter(Recall.fonte == "Transparencia").count()

    # Última coleta
    last_recall = db.query(Recall).order_by(Recall.created_at.desc()).first()
    ultima_coleta = last_recall.created_at if last_recall else None

    return {
        "total_recalls": total_recalls,
        "total_discrepancies": total_discrepancies,
        "alta_gravidade": alta_gravidade,
        "total_contratos": total_contratos,
        "ultima_coleta": ultima_coleta.isoformat() if ultima_coleta else None,
        "fontes_ativas": ["FDA", "Portal da Transparência"],
        "fontes_pendentes": ["ANVISA", "DataSUS", "EMA"],
    }


@router.post("/api/collect-contratos")
def collect_contratos(db: Session = Depends(get_db)):
    """Coleta contratos do Portal da Transparência"""
    df = transparencia.fetch_contratos(quantidade=100)

    if df.empty:
        return {"message": "Nenhum contrato encontrado", "coletados": 0}

    count = 0
    for _, row in df.iterrows():
        recall = Recall(
            produto=row.get("objeto", "N/A"),
            motivo=f"Contrato: {row.get('modalidade', '')} - {row.get('situacao', '')}",
            empresa=row.get("fornecedor", "N/A"),
            data_recall=row.get("data", ""),
            classificacao="Contrato",
            pais_origem="Brasil",
            fonte="Transparencia",
            status=row.get("situacao", ""),
            latitude=None,
            longitude=None,
        )
        db.add(recall)
        count += 1

    db.commit()

    return {
        "message": "Coleta de contratos concluída",
        "fonte": "Portal da Transparência",
        "coletados": count,
    }


@router.get("/api/contratos")
def get_contratos(db: Session = Depends(get_db)):
    """Retorna contratos do banco"""
    contratos = (
        db.query(Recall)
        .filter(Recall.fonte == "Transparencia")
        .order_by(Recall.created_at.desc())
        .limit(200)
        .all()
    )

    return {
        "total": len(contratos),
        "data": [
            {
                "id": c.id,
                "objeto": c.produto,
                "fornecedor": c.empresa,
                "motivo": c.motivo,
                "data": c.data_recall,
                "situacao": c.status,
            }
            for c in contratos
        ],
    }
def get_map_data(
    min_severity: int = Query(0),
    tipo: Optional[str] = Query(None, description="recall, discrepancy, all"),
    db: Session = Depends(get_db),
):
    """Dados formatados para o mapa Leaflet — recalls + discrepâncias"""
    features = []

    # Adicionar recalls geocodificados
    if tipo in [None, "all", "recall"]:
        recalls = (
            db.query(Recall)
            .filter(Recall.latitude.isnot(None))
            .limit(2000)
            .all()
        )
        for r in recalls:
            # Cor baseada na classificação
            cor = "blue"
            if "Class I" in str(r.classificacao):
                cor = "red"
            elif "Class II" in str(r.classificacao):
                cor = "orange"
            elif "Class III" in str(r.classificacao):
                cor = "green"

            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [r.longitude, r.latitude],
                    },
                    "properties": {
                        "id": r.id,
                        "tipo": "recall",
                        "titulo": r.produto[:100] if r.produto else "N/A",
                        "descricao": r.motivo[:200] if r.motivo else "",
                        "gravidade": 10 if "Class I" in str(r.classificacao) else 6 if "Class II" in str(r.classificacao) else 3,
                        "empresa": r.empresa or "N/A",
                        "pais": r.pais_origem or "USA",
                        "classificacao": r.classificacao or "N/A",
                        "data_recall": r.data_recall or "N/A",
                        "cor": cor,
                    },
                }
            )

    # Adicionar discrepâncias
    if tipo in [None, "all", "discrepancy"]:
        discs = (
            db.query(Discrepancy)
            .filter(Discrepancy.gravidade >= min_severity)
            .filter(Discrepancy.latitude.isnot(None))
            .all()
        )
        for d in discs:
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [d.longitude, d.latitude],
                    },
                    "properties": {
                        "id": d.id,
                        "tipo": "discrepancy",
                        "titulo": d.titulo,
                        "descricao": d.descricao or "",
                        "gravidade": d.gravidade,
                        "empresa": d.empresa or "N/A",
                        "pais": d.pais or "",
                    },
                }
            )

    return {"type": "FeatureCollection", "features": features}
