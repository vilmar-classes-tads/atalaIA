import pytest

from src.projeto import PermissaoProjetoError, ProjetoError, ProjetoService
from src.usuario import Usuario

def _criar_coordenador(cpf: str = "11122233344") -> Usuario:
    return Usuario(
        nome_completo="Coordenador Teste",
        cpf=cpf,
        email_institucional="coord@ifpe.edu.br",
        senha_hash="hash_coord",
        campus="Limoeiro",
        area_formacao="Computação",
        titulacao="Mestre",
        perfis=["ROLE_COORDENADOR", "ROLE_AVALIADOR"],
    )

def _criar_admin() -> Usuario:
    return Usuario(
        nome_completo="Admin Teste",
        cpf="99988877766",
        email_institucional="admin@ifpe.edu.br",
        senha_hash="hash_admin",
        campus="Limoeiro",
        area_formacao="Computação",
        titulacao="Doutor",
        perfis=["ROLE_ADMIN"],
    )

def _dados_projeto_validos() -> dict:
    return {
        "titulo": "Sistema Inteligente de Monitoramento Agrícola",
        "resumo": "Projeto de extensão voltado para pequenos produtores rurais.",
        "palavras_chave": ["IoT", "Agricultura", "Extensão"],
        "publico_alvo": "Agricultores familiares da região",
        "area_tematica": "Tecnologia e Produção",
        "campus": "Limoeiro",
        "ods": ["ODS 2 - Fome Zero", "ODS 9 - Inovação"],
        "edital_id": 1,
        "termo_compromisso": True,
    }

def test_criar_rascunho_projeto_com_sucesso():
    service = ProjetoService()
    coord = _criar_coordenador()

    resultado = service.criar_rascunho(_dados_projeto_validos(), coord)

    assert resultado["sucesso"] is True
    assert resultado["projeto"].id == 1
    assert resultado["projeto"].status == "RASCUNHO"
    assert "ODS 2 - Fome Zero" in resultado["projeto"].ods

def test_usuario_sem_perfil_coordenador_nao_cria_projeto():
    service = ProjetoService()
    admin = _criar_admin()

    with pytest.raises(PermissaoProjetoError):
        service.criar_rascunho(_dados_projeto_validos(), admin)

@pytest.mark.parametrize(
    "campo_faltante",
    [
        "titulo",
        "resumo",
        "palavras_chave",
        "publico_alvo",
        "area_tematica",
        "campus",
        "ods",
    ],
)
def test_falha_por_campo_obrigatorio_ausente(campo_faltante):
    service = ProjetoService()
    coord = _criar_coordenador()
    dados = _dados_projeto_validos()
    dados[campo_faltante] = ""

    with pytest.raises(ProjetoError) as exc:
        service.criar_rascunho(dados, coord)

    assert campo_faltante in exc.value.mensagem

def test_editar_rascunho_com_sucesso():
    service = ProjetoService()
    coord = _criar_coordenador()
    projeto = service.criar_rascunho(_dados_projeto_validos(), coord)["projeto"]

    novos_dados = _dados_projeto_validos()
    novos_dados["titulo"] = "Título Atualizado do Rascunho"

    resultado = service.editar_projeto(projeto.id, novos_dados, coord)

    assert resultado["sucesso"] is True
    assert resultado["projeto"].titulo == "Título Atualizado do Rascunho"

def test_submeter_projeto_exige_termo_compromisso():
    service = ProjetoService()
    coord = _criar_coordenador()
    dados = _dados_projeto_validos()
    dados["termo_compromisso"] = False
    projeto = service.criar_rascunho(dados, coord)["projeto"]

    with pytest.raises(ProjetoError) as exc:
        service.submeter_projeto(projeto.id, coord)

    assert "Termo de Compromisso" in exc.value.mensagem

def test_submeter_projeto_com_sucesso():
    service = ProjetoService()
    coord = _criar_coordenador()
    projeto = service.criar_rascunho(_dados_projeto_validos(), coord)["projeto"]

    resultado = service.submeter_projeto(projeto.id, coord)

    assert resultado["sucesso"] is True
    assert resultado["projeto"].status == "SUBMETIDO"

def test_bloquear_edicao_de_projeto_submetido():
    service = ProjetoService()
    coord = _criar_coordenador()
    projeto = service.criar_rascunho(_dados_projeto_validos(), coord)["projeto"]
    service.submeter_projeto(projeto.id, coord)

    novos_dados = _dados_projeto_validos()
    novos_dados["titulo"] = "Tentativa de Edição Após Submissão"

    with pytest.raises(ProjetoError) as exc:
        service.editar_projeto(projeto.id, novos_dados, coord)

    assert "Edição bloqueada" in exc.value.mensagem

def test_permitir_edicao_quando_status_em_correcao():
    service = ProjetoService()
    coord = _criar_coordenador()
    admin = _criar_admin()
    projeto = service.criar_rascunho(_dados_projeto_validos(), coord)["projeto"]
    service.submeter_projeto(projeto.id, coord)
    service.liberar_para_correcao(projeto.id, admin)

    novos_dados = _dados_projeto_validos()
    novos_dados["titulo"] = "Projeto Corrigido pelo Coordenador"

    resultado = service.editar_projeto(projeto.id, novos_dados, coord)

    assert resultado["sucesso"] is True
    assert resultado["projeto"].titulo == "Projeto Corrigido pelo Coordenador"
