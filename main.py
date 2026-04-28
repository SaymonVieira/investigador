"""
Investigador — Sistema de Cruzamento de Dados Públicos
Aplicação principal
"""
import os
import sys

# Adicionar o diretório ao path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from database import init_db
from api.routes import router

load_dotenv()

# Criar app
app = FastAPI(
    title="Investigador",
    description="Sistema de Cruzamento de Dados Públicos — Recalls, Contratos, Anomalias",
    version="0.1.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rotas da API
app.include_router(router)

# Arquivos estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.on_event("startup")
def startup():
    """Inicializa o banco de dados ao iniciar"""
    init_db()
    print("✓ Banco de dados inicializado")
    print("✓ Investigador pronto em http://localhost:8000")


@app.get("/")
def serve_index():
    """Serve a página principal"""
    return FileResponse("templates/index.html")


# Rodar diretamente
if __name__ == "__main__":
    import uvicorn

    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", "8000"))
    debug = os.getenv("DEBUG", "true").lower() == "true"

    print(f"\n🔍 Investigador — Iniciando em http://{host}:{port}\n")
    uvicorn.run("main:app", host=host, port=port, reload=debug)
