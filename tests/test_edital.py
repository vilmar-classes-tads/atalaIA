from datetime import date
import pytest

from src.edital import EditalError, EditalService, PermissaoNegadaError
from src.usuario import Usuario


def _criar_admin() -> Usuario:
    return Usuario(
        nome_completo="Administrador Sistema",
        cpf="11122233344",
        email_institucional="admin@ifpe.edu.br",
        senha_hash="hash_admin",
        campus="Limoeiro",
        area_formacao="Computação",
        titulacao="Mestre",
        perfis=["ROLE_ADMIN"],
    )


def _criar_usuario_comum() -> Usuario:
    return Usuario(
        nome_completo="Docente Comum",
        cpf="55566677788",
        email_institucional="docente@ifpe.edu.br",
        senha_hash="hash_docente",
        campus="Limoeiro",
        area_formacao="Engenharia",
        titulacao="Doutor",
    )


def _dados_edital_validos() -> dict:
    return {
        "titulo": "Edital PIBEX 2026",
        "numero": "01/2026",
        "ano": 2026,
        "inicio_submissao": "2026-03-01",
        "fim_submissao": "2026-03-31",
        "inicio_avaliacao": "2026-04-01",
        "fim_avaliacao": "2026-04-15",
    }


def test_cadastrar_edital_com_sucesso():
    service = EditalService()
    admin = _criar_admin()

    resultado = service.cadastrar_edital(_dados_edital_validos(), admin)

    assert resultado["sucesso"] is True
    assert resultado["edital"].id == 1
    assert resultado["edital"].titulo == "Edital PIBEX 2026"
    assert resultado["edital"].inicio_submissao == date(2026, 3, 1)


def test_usuario_sem_perfil_admin_nao_pode_cadastrar():
    service = EditalService()
    comum = _criar_usuario_comum()

    with pytest.raises(PermissaoNegadaError):
        service.cadastrar_edital(_dados_edital_validos(), comum)


@pytest.mark.parametrize(
    "campo_faltante",
    [
        "titulo",
        "numero",
        "ano",
        "inicio_submissao",
        "fim_submissao",
        "inicio_avaliacao",
        "fim_avaliacao",
    ],
)
def test_falha_por_campo_obrigatorio_ausente(campo_faltante):
    service = EditalService()
    admin = _criar_admin()
    dados = _dados_edital_validos()
    dados[campo_faltante] = ""

    with pytest.raises(EditalError) as exc:
        service.cadastrar_edital(dados, admin)

    assert campo_faltante in exc.value.mensagem


def test_falha_quando_inicio_submissao_maior_que_fim():
    service = EditalService()
    admin = _criar_admin()
    dados = _dados_edital_validos()
    dados["inicio_submissao"] = "2026-04-10"
    dados["fim_submissao"] = "2026-03-31"

    with pytest.raises(EditalError) as exc:
        service.cadastrar_edital(dados, admin)

    assert "submissão" in exc.value.mensagem


def test_falha_quando_inicio_avaliacao_maior_que_fim():
    service = EditalService()
    admin = _criar_admin()
    dados = _dados_edital_validos()
    dados["inicio_avaliacao"] = "2026-05-01"
    dados["fim_avaliacao"] = "2026-04-15"

    with pytest.raises(EditalError) as exc:
        service.cadastrar_edital(dados, admin)

    assert "avaliação" in exc.value.mensagem


def test_editar_edital_com_sucesso():
    service = EditalService()
    admin = _criar_admin()
    criado = service.cadastrar_edital(_dados_edital_validos(), admin)["edital"]

    novos_dados = _dados_edital_validos()
    novos_dados["titulo"] = "Edital PIBEX 2026 - Retificado"
    novos_dados["numero"] = "01/2026-R"

    resultado = service.editar_edital(criado.id, novos_dados, admin)

    assert resultado["sucesso"] is True
    assert resultado["edital"].titulo == "Edital PIBEX 2026 - Retificado"
    assert resultado["edital"].numero == "01/2026-R"


def test_editar_edital_inexistente_falha():
    service = EditalService()
    admin = _criar_admin()

    with pytest.raises(EditalError) as exc:
        service.editar_edital(999, _dados_edital_validos(), admin)

    assert "não encontrado" in exc.value.mensagem


def test_listar_editais_na_area_administrativa():
    service = EditalService()
    admin = _criar_admin()

    service.cadastrar_edital(_dados_edital_validos(), admin)
    segundo = _dados_edital_validos()
    segundo["titulo"] = "Edital Inovação 2026"
    segundo["numero"] = "02/2026"
    service.cadastrar_edital(segundo, admin)

    lista = service.listar_editais(admin)

    assert len(lista) == 2
    assert lista[0].titulo == "Edital PIBEX 2026"
    assert lista[1].titulo == "Edital Inovação 2026"
