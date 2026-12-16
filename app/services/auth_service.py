import requests

from app.core import config
from app.utils.logger import log

def autenticar(session: requests.Session) -> str:
    if not config.USUARIO or not config.SENHA:
        raise RuntimeError(
            "Credenciais ausentes. Configure SOLINFTEC_USUARIO e SOLINFTEC_SENHA no arquivo .env."
        )

    payload = {
        "login": config.USUARIO,
        "password": config.SENHA,
        "owner": config.OWNER,
        "time": config.AUTH_TIME,
        "environment": config.AUTH_ENVIRONMENT,
    }

    response = session.post(
        f"{config.AUTH_API}/auth-sgpa/create",
        json=payload,
        timeout=config.TIMEOUT,
    )
    log("AUTENTICAÇÃO", f"Login - Status HTTP: {response.status_code}")
    response.raise_for_status()

    dados_auth = response.json()
    token = dados_auth.get("token")
    if not token:
        raise RuntimeError("A autenticação não retornou o token.")

    session.headers.update({"X-Auth-Token": token})

    response_check = session.get(
        f"{config.AUTH_API}/auth-sgpa/check",
        timeout=config.TIMEOUT,
    )
    log("AUTENTICAÇÃO", f"Validação do token - Status HTTP: {response_check.status_code}")
    response_check.raise_for_status()

    resultado_check = response_check.json()
    if resultado_check is not True:
        raise RuntimeError(f"Token inválido: {resultado_check}")

    return token
