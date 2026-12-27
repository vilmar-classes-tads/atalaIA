from dataclasses import dataclass, field
import hashlib
import re
from typing import Any, Dict, List, Optional


PERFIS_PADRAO = ("ROLE_COORDENADOR", "ROLE_AVALIADOR")
CAMPOS_OBRIGATORIOS = (
    "nome_completo",
    "cpf",
    "email_institucional",
    "senha",
    "campus",
    "area_formacao",
    "titulacao",
)
TAMANHO_MINIMO_SENHA = 6


class ValidacaoError(Exception):
    """Exceção lançada quando os dados de cadastro de usuário são inválidos."""

    def __init__(
        self,
        mensagem: str,
        dados_retidos: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.dados_retidos = dict(dados_retidos) if dados_retidos is not None else {}


@dataclass
class Usuario:
    """Entidade que representa um servidor cadastrado no sistema."""

    nome_completo: str
    cpf: str
    email_institucional: str
    senha_hash: str
    campus: str
    area_formacao: str
    titulacao: str
    nome_social: Optional[str] = None
    sexo: Optional[str] = None
    link_lattes: Optional[str] = None
    telefone: Optional[str] = None
    perfis: List[str] = field(default_factory=lambda: list(PERFIS_PADRAO))


class UsuarioService:
    """Serviço em memória para cadastro e validação de novos usuários."""

    def __init__(self) -> None:
        self._usuarios: List[Usuario] = []
        self._cpfs_cadastrados: set[str] = set()
        self._emails_cadastrados: set[str] = set()

    @staticmethod
    def _gerar_hash_senha(senha: str) -> str:
        return hashlib.sha256(senha.encode("utf-8")).hexdigest()

    @staticmethod
    def _normalizar_cpf(cpf: str) -> str:
        return re.sub(r"\D", "", cpf)

    @staticmethod
    def _normalizar_email(email: str) -> str:
        return email.strip().lower()

    @staticmethod
    def _reter_dados(dados: Dict[str, Any]) -> Dict[str, Any]:
        return {chave: valor for chave, valor in dados.items() if chave != "senha"}

    def _validar_campos_obrigatorios(
        self,
        dados: Dict[str, Any],
        dados_retidos: Dict[str, Any],
    ) -> None:
        faltantes = []
        for campo in CAMPOS_OBRIGATORIOS:
            valor = dados.get(campo)
            if valor is None or not str(valor).strip():
                faltantes.append(campo)

        if faltantes:
            campos_str = ", ".join(faltantes)
            raise ValidacaoError(
                f"Campos obrigatórios não preenchidos: {campos_str}.",
                dados_retidos,
            )

    def _validar_opcional(self, valor: Any) -> Optional[str]:
        if valor is None:
            return None
        texto = str(valor).strip()
        return texto if texto else None

    def cadastrar_usuario(self, dados: Dict[str, Any]) -> Dict[str, Any]:
        """Valida os dados recebidos, cria e armazena um novo usuário em memória."""
        dados_retidos = self._reter_dados(dados)
        self._validar_campos_obrigatorios(dados, dados_retidos)

        cpf_texto = str(dados["cpf"]).strip()
        cpf_normalizado = self._normalizar_cpf(cpf_texto)
        if not cpf_normalizado:
            raise ValidacaoError("CPF inválido.", dados_retidos)

        if cpf_normalizado in self._cpfs_cadastrados:
            raise ValidacaoError("CPF já cadastrado no sistema.", dados_retidos)

        email_normalizado = self._normalizar_email(str(dados["email_institucional"]))
        if email_normalizado in self._emails_cadastrados:
            raise ValidacaoError(
                "E-mail institucional já cadastrado no sistema.",
                dados_retidos,
            )

        senha = str(dados["senha"])
        if len(senha) < TAMANHO_MINIMO_SENHA:
            raise ValidacaoError(
                f"A senha deve ter no mínimo {TAMANHO_MINIMO_SENHA} caracteres.",
                dados_retidos,
            )

        usuario = Usuario(
            nome_completo=str(dados["nome_completo"]).strip(),
            cpf=cpf_texto,
            email_institucional=email_normalizado,
            senha_hash=self._gerar_hash_senha(senha),
            campus=str(dados["campus"]).strip(),
            area_formacao=str(dados["area_formacao"]).strip(),
            titulacao=str(dados["titulacao"]).strip(),
            nome_social=self._validar_opcional(dados.get("nome_social")),
            sexo=self._validar_opcional(dados.get("sexo")),
            link_lattes=self._validar_opcional(dados.get("link_lattes")),
            telefone=self._validar_opcional(dados.get("telefone")),
        )

        self._usuarios.append(usuario)
        self._cpfs_cadastrados.add(cpf_normalizado)
        self._emails_cadastrados.add(email_normalizado)

        return {
            "sucesso": True,
            "mensagem": "Cadastro realizado com sucesso. Redirecionando para login.",
            "usuario": usuario,
        }
