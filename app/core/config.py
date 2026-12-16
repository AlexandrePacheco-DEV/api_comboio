import os
from dotenv import load_dotenv

load_dotenv()

def _parse_fleet(value: str) -> tuple[int, ...]:
    ids = []
    for item in value.split(","):
        item = item.strip()
        if not item:
            continue
        try:
            ids.append(int(item))
        except ValueError:
            raise ValueError(f"ID de equipamento inválido no FROTA: {item}")
    # Remove duplicados preservando a ordem
    return tuple(dict.fromkeys(ids))

USUARIO = os.getenv("SOLINFTEC_USUARIO", "")
SENHA = os.getenv("SOLINFTEC_SENHA", "")

BU_ID = int(os.getenv("BU_ID", "8"))
CLIENT_ID = int(os.getenv("CLIENT_ID", "99"))
USER_GROUP_ID = int(os.getenv("USER_GROUP_ID", "860"))
LANGUAGE = os.getenv("LANGUAGE", "pt-br")
TIMEOUT = int(os.getenv("TIMEOUT", "60"))

FROTA = _parse_fleet(os.getenv(
    "FROTA",
    "992408,992375,4590,982387,982081,984965,984204,4592,450061,4600,4599"
))

AUTH_API = os.getenv(
    "AUTH_API",
    "https://auth-api.saas-solinftec.com/auth-api-04/v2"
)
ENDPOINT_POPUP = os.getenv(
    "ENDPOINT_POPUP",
    "https://sgpa-api-br.saas-solinftec.com/slf04/campoTipoEquipamento/equipamento/popup"
)
ENDPOINT_EQUIPMENT_INFO = os.getenv(
    "ENDPOINT_EQUIPMENT_INFO",
    "https://api-usa.saas-solinftec.com/monitoramento/v2/equipmentInfo"
)

# Proteção opcional da sua API. Recomendado configurar antes de publicar.
API_KEY = os.getenv("API_KEY", "")

# Origens autorizadas a chamar a API pelo navegador.
# Exemplo: https://meusite.com,https://www.meusite.com
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]

OWNER = os.getenv("SOLINFTEC_OWNER", "guarani")
AUTH_TIME = int(os.getenv("SOLINFTEC_AUTH_TIME", "604800"))
AUTH_ENVIRONMENT = os.getenv("SOLINFTEC_AUTH_ENVIRONMENT", "Browser")

OPERACOES_VALIDAS = [
    item.strip()
    for item in os.getenv(
        "OPERACOES_VALIDAS",
        "MANOBRA,280 - CORTE DE CANA"
    ).split(",")
    if item.strip()
]
