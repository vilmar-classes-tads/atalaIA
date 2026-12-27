from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional


CAMPOS_OBRIGATORIOS_EDITAL = (
    "titulo",
    "numero",
    "ano",
    "inicio_submissao",
    "fim_submissao",
    "inicio_avaliacao",
    "fim_avaliacao",
)


class EditalError(Exception):
    def __init__(self, mensagem: str, dados_retidos: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.dados_retidos = dados_retidos or {}


class PermissaoNegadaError(EditalError):
    pass


@dataclass
class Edital:
    id: int
    titulo: str
    numero: str
    ano: int
    inicio_submissao: date
    fim_submissao: date
    inicio_avaliacao: date
    fim_avaliacao: date


class EditalService:
    def __init__(self) -> None:
        self._editais: List[Edital] = []
        self._proximo_id: int = 1

    def _verificar_permissao_admin(self, usuario: Any) -> None:
        perfis = getattr(usuario, "perfis", []) if usuario is not None else []
        if "ROLE_ADMIN" not in perfis:
            raise PermissaoNegadaError("Acesso negado: apenas administradores podem gerenciar editais.")

    def _converter_data(self, valor: Any, nome_campo: str) -> date:
        if isinstance(valor, date):
            return valor
        if isinstance(valor, str):
            try:
                return date.fromisoformat(valor.strip())
            except ValueError:
                pass
        raise EditalError(f"Data inválida no campo '{nome_campo}'. Use o formato AAAA-MM-DD.")

    def _validar_dados(self, dados: Dict[str, Any]) -> Dict[str, Any]:
        dados_retidos = dict(dados)

        for campo in CAMPOS_OBRIGATORIOS_EDITAL:
            valor = dados.get(campo)
            if valor is None or (isinstance(valor, str) and not valor.strip()):
                raise EditalError(f"O campo obrigatório '{campo}' deve ser preenchido.", dados_retidos)

        try:
            ano = int(dados["ano"])
        except (ValueError, TypeError):
            raise EditalError("O campo 'ano' deve ser um número inteiro válido.", dados_retidos)

        inicio_sub = self._converter_data(dados["inicio_submissao"], "inicio_submissao")
        fim_sub = self._converter_data(dados["fim_submissao"], "fim_submissao")
        inicio_aval = self._converter_data(dados["inicio_avaliacao"], "inicio_avaliacao")
        fim_aval = self._converter_data(dados["fim_avaliacao"], "fim_avaliacao")

        if inicio_sub > fim_sub:
            raise EditalError(
                "A data de início da submissão não pode ser maior que a data de fim.",
                dados_retidos,
            )

        if inicio_aval > fim_aval:
            raise EditalError(
                "A data de início da avaliação não pode ser maior que a data de fim.",
                dados_retidos,
            )

        return {
            "titulo": str(dados["titulo"]).strip(),
            "numero": str(dados["numero"]).strip(),
            "ano": ano,
            "inicio_submissao": inicio_sub,
            "fim_submissao": fim_sub,
            "inicio_avaliacao": inicio_aval,
            "fim_avaliacao": fim_aval,
        }

    def cadastrar_edital(self, dados: Dict[str, Any], usuario: Any) -> Dict[str, Any]:
        self._verificar_permissao_admin(usuario)
        validados = self._validar_dados(dados)

        edital = Edital(id=self._proximo_id, **validados)
        self._editais.append(edital)
        self._proximo_id += 1

        return {
            "sucesso": True,
            "mensagem": "Edital cadastrado com sucesso.",
            "edital": edital,
        }

    def editar_edital(self, edital_id: int, dados: Dict[str, Any], usuario: Any) -> Dict[str, Any]:
        self._verificar_permissao_admin(usuario)
        edital = self.buscar_por_id(edital_id)
        if edital is None:
            raise EditalError("Edital não encontrado.")

        validados = self._validar_dados(dados)
        edital.titulo = validados["titulo"]
        edital.numero = validados["numero"]
        edital.ano = validados["ano"]
        edital.inicio_submissao = validados["inicio_submissao"]
        edital.fim_submissao = validados["fim_submissao"]
        edital.inicio_avaliacao = validados["inicio_avaliacao"]
        edital.fim_avaliacao = validados["fim_avaliacao"]

        return {
            "sucesso": True,
            "mensagem": "Edital atualizado com sucesso.",
            "edital": edital,
        }

    def listar_editais(self, usuario: Any) -> List[Edital]:
        self._verificar_permissao_admin(usuario)
        return list(self._editais)

    def buscar_por_id(self, edital_id: int) -> Optional[Edital]:
        for edital in self._editais:
            if edital.id == edital_id:
                return edital
        return None
