from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

CAMPOS_OBRIGATORIOS_PROJETO = (
    "titulo",
    "resumo",
    "palavras_chave",
    "publico_alvo",
    "area_tematica",
    "campus",
)

STATUS_PERMITIDOS_EDICAO = ("RASCUNHO", "EM_CORRECAO")

class ProjetoError(Exception):
    def __init__(self, mensagem: str, dados_retidos: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.dados_retidos = dados_retidos or {}

class PermissaoProjetoError(ProjetoError):
    pass

@dataclass
class Projeto:
    id: int
    titulo: str
    resumo: str
    palavras_chave: List[str]
    publico_alvo: str
    area_tematica: str
    campus: str
    ods: List[str]
    coordenador_cpf: str
    edital_id: Optional[int] = None
    termo_compromisso: bool = False
    status: str = "RASCUNHO"
    membros: List[Dict[str, Any]] = field(default_factory=list)

class ProjetoService:
    def __init__(self) -> None:
        self._projetos: List[Projeto] = []
        self._proximo_id: int = 1

    def _verificar_coordenador(self, usuario: Any) -> str:
        perfis = getattr(usuario, "perfis", []) if usuario is not None else []
        if "ROLE_COORDENADOR" not in perfis:
            raise PermissaoProjetoError("Acesso negado: apenas coordenadores podem gerenciar projetos.")
        return getattr(usuario, "cpf", "")

    def _normalizar_lista_texto(self, valor: Any, nome_campo: str, dados_retidos: Dict[str, Any]) -> List[str]:
        if isinstance(valor, str):
            itens = [item.strip() for item in valor.split(",") if item.strip()]
        elif isinstance(valor, list):
            itens = [str(item).strip() for item in valor if str(item).strip()]
        else:
            itens = []

        if not itens:
            raise ProjetoError(f"O campo obrigatório '{nome_campo}' deve conter ao menos um item.", dados_retidos)
        return itens

    def _validar_dados_basicos(self, dados: Dict[str, Any]) -> Dict[str, Any]:
        dados_retidos = dict(dados)

        for campo in CAMPOS_OBRIGATORIOS_PROJETO:
            if campo == "palavras_chave":
                continue
            valor = dados.get(campo)
            if valor is None or (isinstance(valor, str) and not valor.strip()):
                raise ProjetoError(f"O campo obrigatório '{campo}' deve ser preenchido.", dados_retidos)

        palavras_chave = self._normalizar_lista_texto(dados.get("palavras_chave"), "palavras_chave", dados_retidos)
        ods = self._normalizar_lista_texto(dados.get("ods"), "ods", dados_retidos)

        return {
            "titulo": str(dados["titulo"]).strip(),
            "resumo": str(dados["resumo"]).strip(),
            "palavras_chave": palavras_chave,
            "publico_alvo": str(dados["publico_alvo"]).strip(),
            "area_tematica": str(dados["area_tematica"]).strip(),
            "campus": str(dados["campus"]).strip(),
            "ods": ods,
            "edital_id": dados.get("edital_id"),
            "termo_compromisso": bool(dados.get("termo_compromisso", False)),
        }

    def criar_rascunho(self, dados: Dict[str, Any], usuario: Any) -> Dict[str, Any]:
        coordenador_cpf = self._verificar_coordenador(usuario)
        validados = self._validar_dados_basicos(dados)

        projeto = Projeto(
            id=self._proximo_id,
            coordenador_cpf=coordenador_cpf,
            status="RASCUNHO",
            **validados,
        )
        self._projetos.append(projeto)
        self._proximo_id += 1

        return {
            "sucesso": True,
            "mensagem": "Rascunho de projeto salvo com sucesso.",
            "projeto": projeto,
        }

    def editar_projeto(self, projeto_id: int, dados: Dict[str, Any], usuario: Any) -> Dict[str, Any]:
        coordenador_cpf = self._verificar_coordenador(usuario)
        projeto = self.buscar_por_id(projeto_id)
        if projeto is None:
            raise ProjetoError("Projeto não encontrado.")

        if projeto.coordenador_cpf != coordenador_cpf:
            raise PermissaoProjetoError("Acesso negado: apenas o coordenador responsável pode editar o projeto.")

        if projeto.status not in STATUS_PERMITIDOS_EDICAO:
            raise ProjetoError(
                f"Edição bloqueada: projetos com status '{projeto.status}' permitem apenas visualização."
            )

        validados = self._validar_dados_basicos(dados)
        projeto.titulo = validados["titulo"]
        projeto.resumo = validados["resumo"]
        projeto.palavras_chave = validados["palavras_chave"]
        projeto.publico_alvo = validados["publico_alvo"]
        projeto.area_tematica = validados["area_tematica"]
        projeto.campus = validados["campus"]
        projeto.ods = validados["ods"]
        projeto.edital_id = validados["edital_id"]
        projeto.termo_compromisso = validados["termo_compromisso"]

        return {
            "sucesso": True,
            "mensagem": "Projeto atualizado com sucesso.",
            "projeto": projeto,
        }

    def submeter_projeto(self, projeto_id: int, usuario: Any, termo_compromisso: Optional[bool] = None) -> Dict[str, Any]:
        coordenador_cpf = self._verificar_coordenador(usuario)
        projeto = self.buscar_por_id(projeto_id)
        if projeto is None:
            raise ProjetoError("Projeto não encontrado.")

        if projeto.coordenador_cpf != coordenador_cpf:
            raise PermissaoProjetoError("Acesso negado: apenas o coordenador responsável pode submeter o projeto.")

        if projeto.status == "SUBMETIDO":
            raise ProjetoError("Este projeto já foi submetido.")

        if termo_compromisso is not None:
            projeto.termo_compromisso = bool(termo_compromisso)

        if not projeto.termo_compromisso:
            raise ProjetoError("É obrigatório aceitar o Termo de Compromisso para submeter o projeto.")

        projeto.status = "SUBMETIDO"
        return {
            "sucesso": True,
            "mensagem": "Projeto submetido com sucesso.",
            "projeto": projeto,
        }

    def liberar_para_correcao(self, projeto_id: int, usuario_admin: Any) -> Projeto:
        perfis = getattr(usuario_admin, "perfis", []) if usuario_admin is not None else []
        if "ROLE_ADMIN" not in perfis:
            raise PermissaoProjetoError("Acesso negado: apenas administradores podem solicitar correção.")

        projeto = self.buscar_por_id(projeto_id)
        if projeto is None:
            raise ProjetoError("Projeto não encontrado.")

        projeto.status = "EM_CORRECAO"
        return projeto

    def buscar_por_id(self, projeto_id: int) -> Optional[Projeto]:
        for projeto in self._projetos:
            if projeto.id == projeto_id:
                return projeto
        return None

    def listar_todos(self) -> List[Projeto]:
        return list(self._projetos)
