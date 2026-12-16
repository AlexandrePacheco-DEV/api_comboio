from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.core import config
from app.schemas.manobras import ManobrasResponse
from app.services.manobras_service import consultar_manobras
from app.utils.logger import log

app = FastAPI(
    title="Solinftec API",
    description=(
        "API intermediária para consultar dados de equipamentos na Solinftec. "
        "As consultas são realizadas em tempo real e não há armazenamento de histórico."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

def validar_api_key(x_api_key: Optional[str] = Header(default=None)):
    if config.API_KEY and x_api_key != config.API_KEY:
        raise HTTPException(status_code=401, detail="API Key inválida ou ausente.")

@app.get("/", tags=["Geral"])
def raiz():
    return {
        "nome": "Solinftec API",
        "status": "online",
        "documentacao": "/docs",
    }

@app.get("/api/health", tags=["Geral"])
def health():
    return {"status": "online"}

@app.get(
    "/api/manobras",
    response_model=ManobrasResponse,
    tags=["Solinftec"],
    dependencies=[Depends(validar_api_key)],
)

@app.get(
    "/api/manobras",
    response_model=ManobrasResponse,
    tags=["Solinftec"],
    dependencies=[Depends(validar_api_key)],
)
def obter_manobras(
    equipamentos: Optional[list[str]] = Query(
        default=None,
        description=(
            "IDs separados por vírgula ou por repetição do parâmetro. "
            "Exemplo: 4592,450052. "
            "Sem informar, utiliza a frota configurada."
        ),
    ),
):
    """
    Consulta a Solinftec em tempo real.
    Exemplo: /api/manobras?equipamentos=992408&equipamentos=992375
    """
    try:
        log("API", "Recebida solicitação de consulta de manobras.")
        return consultar_manobras(equipamentos)
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))
    except Exception as erro:
        log("ERRO", f"{type(erro).__name__}: {erro}")
        raise HTTPException(
            status_code=502,
            detail="Não foi possível concluir a consulta na Solinftec. Verifique os logs da API.",
        )


    """
    Consulta a Solinftec em tempo real.
    Exemplo: /api/manobras?equipamentos=992408&equipamentos=992375
    """
    try:
        log("API", "Recebida solicitação de consulta de manobras.")
        return consultar_manobras(equipamentos)
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))
    except Exception as erro:
        log("ERRO", f"{type(erro).__name__}: {erro}")
        raise HTTPException(
            status_code=502,
            detail="Não foi possível concluir a consulta na Solinftec. Verifique os logs da API.",
        )
