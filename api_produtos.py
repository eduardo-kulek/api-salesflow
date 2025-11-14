import os
from decimal import Decimal
from datetime import date, datetime
from typing import Any, Dict, List

import pymssql
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="SalesFlow Produtos API",
    version="1.0.0",
    description="API de leitura da view SP_SalesFlowProduto para integração com o SalesFlow."
)

# CORS: por enquanto liberado para todos.
# Depois você pode restringir para o domínio do SalesFlow.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Config DB via variáveis de ambiente ---
DB_SERVER = os.getenv("DB_SERVER")      # ex.: "meu-servidor.database.windows.net"
DB_PORT = int(os.getenv("DB_PORT", "1433"))
DB_DATABASE = os.getenv("DB_DATABASE")  # ex.: "MinhaBase"
DB_USERNAME = os.getenv("DB_USERNAME")  # ex.: "usuario_api"
DB_PASSWORD = os.getenv("DB_PASSWORD")  # ex.: "senha_super_secreta"


def get_connection():
    """Abre conexão com SQL Server usando pymssql."""
    if not all([DB_SERVER, DB_DATABASE, DB_USERNAME, DB_PASSWORD]):
        raise HTTPException(
            status_code=500,
            detail="Variáveis de ambiente de conexão (DB_SERVER, DB_DATABASE, DB_USERNAME, DB_PASSWORD) não configuradas."
        )

    try:
        conn = pymssql.connect(
            server=DB_SERVER,
            port=DB_PORT,
            user=DB_USERNAME,
            password=DB_PASSWORD,
            database=DB_DATABASE,
            charset="utf8",
            login_timeout=10,
            timeout=30,
        )
        return conn
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao conectar ao banco de dados: {e}"
        )


def serialize_value(v: Any) -> Any:
    """Converte tipos não-JSON (Decimal, date, datetime) para tipos serializáveis."""
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def serialize_row(columns: List[str], row: Any) -> Dict[str, Any]:
    """Monta dict {coluna: valor} a partir do resultado do cursor."""
    return {col: serialize_value(val) for col, val in zip(columns, row)}


@app.get("/")
def root():
    return {"message": "API Produtos SalesFlow - OK"}


@app.get("/ping")
def ping():
    return {"status": "ok"}


@app.get("/produtos")
def listar_produtos():
    """
    Retorna todos os registros da view SP_SalesFlowProduto.
    Estrutura de resposta:
    {
        "total": N,
        "produtos": [
            { "Codigo": "...", "Nome": "...", "Unidade": "...", "Preco": ... },
            ...
        ]
    }
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM SP_SalesFlowProduto")
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()

        data = [serialize_row(columns, row) for row in rows]
        return {"total": len(data), "produtos": data}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao executar SELECT na view SP_SalesFlowProduto: {e}"
        )
    finally:
        conn.close()
