import unicodedata
from typing import Optional

import requests

from app.core import config
from app.services.solinftec_client import SolinftecClient
from app.utils.logger import log

CAMPOS_REGISTRO = {
    "operacao": "DESC_OPERACAO",
    "operador": "DESC_OPERADOR",
    "grupo_equipamento": "DESC_GRUPO_EQUIPAMENTO",
    "tipo_equipamento": "DESC_TIPO_EQUIPAMENTO",
    "unidade": "DESC_UNIDADE",
    "data_hora_equipamento": "DT_HR_LOCAL",
    "velocidade": "VL_VELOCIDADE",
}

CAMPOS_POR_DESCRICAO = {
    "rpm motor": "rpm_motor",
    "rpm extrator": "rpm_extrator",
    "desctalhao": "descTalhao",
}

ABAS_VALIDAS = {"1-geral", "2-operacional", "3-sinais"}

def normalizar_descricao(texto) -> str:
    texto = str(texto or "").strip().casefold()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

def valor_string(valor) -> Optional[str]:
    return None if valor is None else str(valor)

def buscar_por_descricao(
    campos: list[dict],
    descricao: str,
    aba: Optional[str] = None,
) -> Optional[str]:
    descricao_alvo = normalizar_descricao(descricao)

    for campo in campos:
        descricao_atual = normalizar_descricao(campo.get("fieldDescription"))
        if descricao_atual != descricao_alvo:
            continue

        if aba and campo.get("fgPopupTab") != aba:
            continue

        valor = campo.get("fieldValue")
        if valor is None:
            continue

        valor = str(valor).strip()
        if valor in ("", "-1"):
            continue

        valor_formatado = normalizar_descricao(campo.get("fieldFormatedValue"))
        if valor_formatado == "indisponivel":
            continue

        return valor

    return None

def normalizar_equipamentos(equipamentos: Optional[list[str]]) -> list[int]:
    selecao = config.FROTA if equipamentos is None else equipamentos

    resultado = []
    encontrados = set()

    for item in selecao:
        if item is None:
            continue

        # Aceita IDs separados por vírgula
        partes = str(item).split(",")

        for parte in partes:
            parte = parte.strip()

            if not parte:
                continue

            try:
                convertido = int(parte)
            except (TypeError, ValueError):
                raise ValueError(
                    f"ID de equipamento inválido: {parte}"
                )

            if convertido <= 0:
                raise ValueError(
                    f"ID de equipamento deve ser positivo: {convertido}"
                )

            if convertido not in encontrados:
                encontrados.add(convertido)
                resultado.append(convertido)

    if not resultado:
        raise ValueError("Nenhum equipamento válido foi informado.")

    return resultado

def consultar_manobras(equipamentos: Optional[list[int]] = None) -> dict:
    equipamentos_ids = normalizar_equipamentos(equipamentos)
    registros = []
    equipamentos_sem_dados = []
    equipamentos_ignorados = []

    log("PROCESSAMENTO", f"Iniciando consulta de {len(equipamentos_ids)} equipamentos.")

    with SolinftecClient() as client:
        for equipamento_id in equipamentos_ids:
            log("EQUIPAMENTO", f"Consultando equipamento {equipamento_id}.")

            try:
                campos_popup = client.consultar_popup(equipamento_id)
            except requests.RequestException:
                # Erro HTTP/rede do popup deve interromper a execução:
                # não retornar um conjunto parcial como se fosse completo.
                log("ERRO", f"Falha na consulta do popup do equipamento {equipamento_id}.")
                raise

            if not campos_popup:
                equipamentos_sem_dados.append(equipamento_id)
                log("AVISO", f"Equipamento {equipamento_id} sem dados no popup.")
                continue

            dados = {}
            for campo in campos_popup:
                nome = campo.get("fieldName")
                if not nome:
                    continue

                valor = campo.get("fieldValue")
                if campo.get("fgPopupTab") in ABAS_VALIDAS:
                    dados[nome] = valor

                descricao = normalizar_descricao(campo.get("fieldDescription"))
                if descricao in CAMPOS_POR_DESCRICAO:
                    dados[CAMPOS_POR_DESCRICAO[descricao]] = valor

            operacao = next(
                (
                    str(campo.get("fieldValue", "")).strip()
                    for campo in campos_popup
                    if campo.get("fieldName") == "DESC_OPERACAO"
                    and campo.get("fgPopupTab") == "1-geral"
                ),
                "",
            )

            operacao_normalizada = normalizar_descricao(operacao)
            if not any(
                normalizar_descricao(op) in operacao_normalizada
                for op in config.OPERACOES_VALIDAS
            ):
                equipamentos_ignorados.append(equipamento_id)
                log(
                    "FILTRO",
                    f"Equipamento {equipamento_id} ignorado. Operação: {operacao or 'Não identificada'}",
                )
                continue

            nivel_combustivel = buscar_por_descricao(
                campos_popup, "Nível do Combustível", aba="5-buscan"
            )
            if nivel_combustivel is None:
                nivel_combustivel = buscar_por_descricao(
                    campos_popup, "Nível de Combustível", aba="5-buscan"
                )

            consumo_combustivel = buscar_por_descricao(
                campos_popup, "Consumo Combustível", aba="5-buscan"
            )
            tempo_combustivel = buscar_por_descricao(
                campos_popup, "Tempo de Combustível", aba="5-buscan"
            )

            desc_talhao = None
            try:
                info = client.consultar_equipment_info(equipamento_id)
                desc_talhao = info.get("descTalhao")
            except requests.RequestException as erro:
                # Mantém o comportamento original: falha de talhão não elimina
                # o registro principal do equipamento.
                log(
                    "AVISO",
                    f"Equipamento {equipamento_id} - falha ao obter descTalhao: {erro}",
                )

            registro = {
                "equipamento_id": int(equipamento_id),
                "bu_id": int(config.BU_ID),
                **{
                    coluna: valor_string(dados.get(campo))
                    for coluna, campo in CAMPOS_REGISTRO.items()
                },
                "rpm_motor": valor_string(dados.get("rpm_motor")),
                "rpm_extrator": valor_string(dados.get("rpm_extrator")),
                "nivel_combustivel": valor_string(nivel_combustivel),
                "consumo_combustivel": valor_string(consumo_combustivel),
                "tempo_combustivel": valor_string(tempo_combustivel),
                "descTalhao": valor_string(desc_talhao),
            }
            registros.append(registro)

    log("FINALIZADO", f"Consulta concluída. Registros retornados: {len(registros)}")

    return {
        "sucesso": True,
        "total": len(registros),
        "equipamentos_consultados": len(equipamentos_ids),
        "equipamentos_sem_dados": equipamentos_sem_dados,
        "equipamentos_ignorados": equipamentos_ignorados,
        "dados": registros,
    }
