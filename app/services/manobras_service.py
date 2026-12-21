
import unicodedata
from typing import Optional

import requests

from app.core import config
from app.services.solinftec_client import SolinftecClient
from app.utils.logger import log


# ============================================================
# CONFIGURAÇÕES
# ============================================================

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

CAMPOS_COMBUSTIVEL = {
    "nivel_combustivel": [
        "Nível do Combustível",
        "Nível de Combustível",
    ],
    "consumo_combustivel": [
        "Consumo Combustível",
    ],
    "tempo_combustivel": [
        "Tempo de Combustível",
    ],
}

ABAS_VALIDAS = {
    "1-geral",
    "2-operacional",
    "3-sinais",
}

ABA_COMBUSTIVEL = "5-buscan"

TIPOS_VALIDOS = (
    "transbordo",
    "colhedora",
)


# ============================================================
# NORMALIZAÇÃO
# ============================================================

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


def valor_disponivel(campo: dict) -> Optional[str]:
    """
    Valida se o campo possui um valor utilizável.

    Considera inválidos:
    - None
    - String vazia
    - -1
    - Valor formatado como indisponível

    Valores numéricos iguais a zero são aceitos.
    """

    valor = campo.get("fieldValue")

    if valor is None:
        return None

    valor = str(valor).strip()

    if not valor or valor == "-1":
        return None

    valor_formatado = normalizar_descricao(
        campo.get("fieldFormatedValue")
    )

    if valor_formatado == "indisponivel":
        return None

    return valor


# ============================================================
# BUSCA POR DESCRIÇÃO
# ============================================================

def buscar_por_descricao(
    campos: list[dict],
    descricao: str,
    aba: Optional[str] = None,
) -> Optional[str]:

    descricao_alvo = normalizar_descricao(descricao)

    for campo in campos:

        descricao_atual = normalizar_descricao(
            campo.get("fieldDescription")
        )

        if descricao_atual != descricao_alvo:
            continue

        if aba and campo.get("fgPopupTab") != aba:
            continue

        valor = valor_disponivel(campo)

        if valor is None:
            continue

        return valor

    return None


# ============================================================
# EXTRAÇÃO E VALIDAÇÃO DOS CAMPOS DE COMBUSTÍVEL
# ============================================================

def extrair_dados_combustivel(
    campos_popup: list[dict],
) -> tuple[dict, list[str]]:
    """
    Extrai os três campos obrigatórios de combustível.

    Retorna:
        dados: campos encontrados.
        campos_ausentes: campos obrigatórios inválidos ou ausentes.
    """

    dados = {}

    campos_ausentes = []

    for nome_campo, descricoes in CAMPOS_COMBUSTIVEL.items():

        valor = None

        for descricao in descricoes:

            valor = buscar_por_descricao(
                campos_popup,
                descricao,
                aba=ABA_COMBUSTIVEL,
            )

            if valor is not None:
                break

        dados[nome_campo] = valor

        if valor is None:
            campos_ausentes.append(nome_campo)

    return dados, campos_ausentes


# ============================================================
# NORMALIZAÇÃO DOS EQUIPAMENTOS
# ============================================================

def normalizar_equipamentos(
    equipamentos: Optional[list[str]],
) -> list[int]:

    selecao = config.FROTA if equipamentos is None else equipamentos

    resultado = []

    encontrados = set()

    for item in selecao:

        if item is None:
            continue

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

        raise ValueError(
            "Nenhum equipamento válido foi informado."
        )

    return resultado


# ============================================================
# CONSULTA PRINCIPAL
# ============================================================

def consultar_manobras(
    equipamentos: Optional[list[int]] = None,
) -> dict:

    equipamentos_ids = normalizar_equipamentos(equipamentos)

    registros = []

    equipamentos_sem_dados = []

    equipamentos_ignorados = []

    equipamentos_sem_combustivel = []

    log(
        "PROCESSAMENTO",
        f"Iniciando consulta de {len(equipamentos_ids)} equipamentos."
    )

    with SolinftecClient() as client:

        for equipamento_id in equipamentos_ids:

            log(
                "EQUIPAMENTO",
                f"Consultando equipamento {equipamento_id}."
            )

            # ------------------------------------------------
            # 1. CONSULTA DO POPUP
            # ------------------------------------------------

            try:

                campos_popup = client.consultar_popup(
                    equipamento_id
                )

            except requests.RequestException:

                log(
                    "ERRO",
                    f"Falha na consulta do popup do equipamento {equipamento_id}."
                )

                raise

            if not campos_popup:

                equipamentos_sem_dados.append(equipamento_id)

                log(
                    "AVISO",
                    f"Equipamento {equipamento_id} sem dados no popup."
                )

                continue

            # ------------------------------------------------
            # 2. EXTRAÇÃO DOS CAMPOS DO POPUP
            # ------------------------------------------------

            dados = {}

            for campo in campos_popup:

                nome = campo.get("fieldName")

                if not nome:
                    continue

                valor = campo.get("fieldValue")

                if campo.get("fgPopupTab") in ABAS_VALIDAS:

                    dados[nome] = valor

                descricao = normalizar_descricao(
                    campo.get("fieldDescription")
                )

                if descricao in CAMPOS_POR_DESCRICAO:

                    dados[CAMPOS_POR_DESCRICAO[descricao]] = valor

            # ------------------------------------------------
            # 3. FILTRO POR TIPO DE EQUIPAMENTO
            # ------------------------------------------------

            tipo_equipamento = next(
                (
                    str(campo.get("fieldValue", "")).strip()

                    for campo in campos_popup

                    if campo.get("fieldName") == "DESC_TIPO_EQUIPAMENTO"

                    and campo.get("fgPopupTab") == "1-geral"
                ),
                "",
            )

            tipo_normalizado = normalizar_descricao(
                tipo_equipamento
            )

            tipo_valido = any(
                tipo in tipo_normalizado
                for tipo in TIPOS_VALIDOS
            )

            if not tipo_valido:

                equipamentos_ignorados.append(equipamento_id)

                log(
                    "FILTRO",
                    f"Equipamento {equipamento_id} ignorado. "
                    f"Tipo: {tipo_equipamento or 'Não identificado'}"
                )

                continue

            # ------------------------------------------------
            # 4. EXTRAÇÃO DOS DADOS OBRIGATÓRIOS DE COMBUSTÍVEL
            # ------------------------------------------------

            dados_combustivel, campos_ausentes = (
                extrair_dados_combustivel(campos_popup)
            )

            # REGRA OBRIGATÓRIA:
            # Se qualquer campo estiver ausente, o equipamento
            # não poderá entrar no fluxo.

            if campos_ausentes:

                equipamentos_sem_combustivel.append(
                    equipamento_id
                )

                log(
                    "FILTRO_COMBUSTIVEL",
                    f"Equipamento {equipamento_id} descartado. "
                    f"Campos ausentes ou inválidos: "
                    f"{', '.join(campos_ausentes)}"
                )

                continue

            log(
                "VALIDACAO_COMBUSTIVEL",
                f"Equipamento {equipamento_id} aprovado. "
                f"Todos os campos obrigatórios estão disponíveis."
            )

            # ------------------------------------------------
            # 5. CONSULTA DO EQUIPMENT INFO
            # ------------------------------------------------

            desc_talhao = None

            try:

                info = client.consultar_equipment_info(
                    equipamento_id
                )

                if info:

                    desc_talhao = info.get("descTalhao")

            except requests.RequestException as erro:

                log(
                    "AVISO",
                    f"Equipamento {equipamento_id} - "
                    f"falha ao obter descTalhao: {erro}"
                )

            # ------------------------------------------------
            # 6. MONTAGEM DO REGISTRO JSON
            # ------------------------------------------------

            registro = {

                "equipamento_id": int(equipamento_id),

                "bu_id": int(config.BU_ID),

                **{
                    coluna: valor_string(dados.get(campo))

                    for coluna, campo in CAMPOS_REGISTRO.items()
                },

                "rpm_motor": valor_string(
                    dados.get("rpm_motor")
                ),

                "rpm_extrator": valor_string(
                    dados.get("rpm_extrator")
                ),

                "nivel_combustivel": valor_string(
                    dados_combustivel.get("nivel_combustivel")
                ),

                "consumo_combustivel": valor_string(
                    dados_combustivel.get("consumo_combustivel")
                ),

                "tempo_combustivel": valor_string(
                    dados_combustivel.get("tempo_combustivel")
                ),

                "descTalhao": valor_string(
                    desc_talhao
                ),
            }

            registros.append(registro)

            log(
                "REGISTRO",
                f"Equipamento {equipamento_id} incluído no resultado."
            )


    # ========================================================
    # 7. FINALIZAÇÃO E CONTABILIZAÇÃO
    # ========================================================

    # Equipamentos descartados por filtros de processamento:
    # - Tipo de equipamento inválido
    # - Campos obrigatórios de combustível ausentes

    equipamentos_ignorados_total = (
        len(equipamentos_ignorados)
        + len(equipamentos_sem_combustivel)
    )

    # Lista consolidada de todos os equipamentos ignorados
    todos_ignorados = list(dict.fromkeys(
        equipamentos_ignorados + equipamentos_sem_combustivel
    ))

    equipamentos_nao_retornados_total = (
        len(equipamentos_sem_dados)
        + equipamentos_ignorados_total
    )

    log(
        "FINALIZADO",
        (
            f"Consulta concluída | "
            f"Consultados: {len(equipamentos_ids)} | "
            f"Retornados: {len(registros)} | "
            f"Sem dados: {len(equipamentos_sem_dados)} | "
            f"Ignorados por tipo: {len(equipamentos_ignorados)} | "
            f"Sem combustível: {len(equipamentos_sem_combustivel)} | "
            f"Total ignorados: {equipamentos_ignorados_total}"
        )
    )

    return {
        "sucesso": True,
        "total": len(registros),
        "equipamentos_consultados": len(equipamentos_ids),

        "equipamentos_ignorados_total": equipamentos_ignorados_total,
        "equipamentos_nao_retornados_total": equipamentos_nao_retornados_total,

        "equipamentos_ignorados": todos_ignorados,
        "equipamentos_ignorados_tipo": equipamentos_ignorados,
        "equipamentos_sem_combustivel": equipamentos_sem_combustivel,
        "equipamentos_sem_dados": equipamentos_sem_dados,

        "dados": registros,
    }

