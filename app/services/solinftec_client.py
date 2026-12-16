import requests

from app.core import config
from app.services.auth_service import autenticar

class SolinftecClient:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "Origin": "https://sgpa.saas-solinftec.com",
            "Referer": "https://sgpa.saas-solinftec.com/",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "request-origin": "sgpa-front-guarani",
            "locale": "1",
        })

    def __enter__(self):
        autenticar(self.session)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.session.close()

    def consultar_popup(self, equipamento_id: int) -> list[dict]:
        response = self.session.get(
            config.ENDPOINT_POPUP,
            params={
                "equipamentoId": equipamento_id,
                "buId": config.BU_ID,
                "language": config.LANGUAGE,
            },
            timeout=config.TIMEOUT,
        )
        response.raise_for_status()
        corpo = response.json()

        campos = (
            corpo.get("popupMonitoramentoList")
            if isinstance(corpo, dict)
            else None
        )
        return campos if isinstance(campos, list) else []

    def consultar_equipment_info(self, equipamento_id: int) -> dict:
        response = self.session.get(
            f"{config.ENDPOINT_EQUIPMENT_INFO}/{config.CLIENT_ID}/{equipamento_id}",
            params={
                "telemetria": "F",
                "buId": config.BU_ID,
                "language": config.LANGUAGE,
            },
            timeout=config.TIMEOUT,
        )
        response.raise_for_status()
        dados = response.json()
        return dados if isinstance(dados, dict) else {}
