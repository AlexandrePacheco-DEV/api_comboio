from pydantic import BaseModel
from typing import Optional

class ManobraRegistro(BaseModel):
    equipamento_id: int
    bu_id: int
    operacao: Optional[str] = None
    operador: Optional[str] = None
    grupo_equipamento: Optional[str] = None
    tipo_equipamento: Optional[str] = None
    unidade: Optional[str] = None
    data_hora_equipamento: Optional[str] = None
    velocidade: Optional[str] = None
    rpm_motor: Optional[str] = None
    rpm_extrator: Optional[str] = None
    nivel_combustivel: Optional[str] = None
    consumo_combustivel: Optional[str] = None
    tempo_combustivel: Optional[str] = None
    descTalhao: Optional[str] = None

class ManobrasResponse(BaseModel):
    sucesso: bool
    total: int
    equipamentos_consultados: int
    equipamentos_sem_dados: list[int]
    equipamentos_ignorados: list[int]
    dados: list[ManobraRegistro]
