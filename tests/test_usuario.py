import hashlib

import pytest

from src.usuario import CAMPOS_OBRIGATORIOS, Usuario, UsuarioService, ValidacaoError


def _dados_base() -> dict:
    return {
        "nome_completo": "Ana Clara Souza",
        "cpf": "123.456.789-00",
        "email_institucional": "ana.souza@ifpe.edu.br",
        "senha": "segredo123",
        "campus": "Recife",
        "area_formacao": "Ciência da Computação",
        "titulacao": "Mestrado",
    }


def test_cadastro_sucesso_sem_campos_opcionais():
    service = UsuarioService()
    dados = _dados_base()

    resultado = service.cadastrar_usuario(dados)

    assert resultado["sucesso"] is True
    assert resultado["mensagem"] == "Cadastro realizado com sucesso. Redirecionando para login."

    usuario = resultado["usuario"]
    assert isinstance(usuario, Usuario)
    assert usuario.nome_completo == "Ana Clara Souza"
    assert usuario.cpf == "123.456.789-00"
    assert usuario.email_institucional == "ana.souza@ifpe.edu.br"
    assert usuario.campus == "Recife"
    assert usuario.area_formacao == "Ciência da Computação"
    assert usuario.titulacao == "Mestrado"

    hash_esperado = hashlib.sha256("segredo123".encode("utf-8")).hexdigest()
    assert usuario.senha_hash == hash_esperado
    assert usuario.senha_hash != "segredo123"

    assert usuario.nome_social is None
    assert usuario.sexo is None
    assert usuario.link_lattes is None
    assert usuario.telefone is None
    assert usuario.perfis == ["ROLE_COORDENADOR", "ROLE_AVALIADOR"]


def test_cadastro_sucesso_com_campos_opcionais():
    service = UsuarioService()
    dados = _dados_base()
    dados.update(
        {
            "nome_social": "Ana Souza",
            "sexo": "Outro",
            "link_lattes": "http://lattes.cnpq.br/1234567890123456",
            "telefone": "(81) 99999-0000",
        }
    )

    resultado = service.cadastrar_usuario(dados)
    usuario = resultado["usuario"]

    assert resultado["sucesso"] is True
    assert usuario.nome_social == "Ana Souza"
    assert usuario.sexo == "Outro"
    assert usuario.link_lattes == "http://lattes.cnpq.br/1234567890123456"
    assert usuario.telefone == "(81) 99999-0000"
    assert usuario.perfis == ["ROLE_COORDENADOR", "ROLE_AVALIADOR"]


def test_perfis_padrao_nao_sao_compartilhados_entre_usuarios():
    service = UsuarioService()
    primeiro = service.cadastrar_usuario(_dados_base())["usuario"]

    dados_segundo = _dados_base()
    dados_segundo["cpf"] = "987.654.321-11"
    dados_segundo["email_institucional"] = "joao.silva@ifpe.edu.br"
    segundo = service.cadastrar_usuario(dados_segundo)["usuario"]

    primeiro.perfis.append("ROLE_ADMIN")
    assert segundo.perfis == ["ROLE_COORDENADOR", "ROLE_AVALIADOR"]


@pytest.mark.parametrize("campo", CAMPOS_OBRIGATORIOS)
def test_falha_ausencia_campo_obrigatorio(campo):
    service = UsuarioService()
    dados = _dados_base()
    del dados[campo]

    with pytest.raises(ValidacaoError) as exc_info:
        service.cadastrar_usuario(dados)

    erro = exc_info.value
    assert campo in erro.mensagem
    assert "senha" not in erro.dados_retidos
    if campo != "nome_completo":
        assert erro.dados_retidos["nome_completo"] == "Ana Clara Souza"


@pytest.mark.parametrize("valor_vazio", ["", "   ", None])
def test_falha_campo_obrigatorio_vazio(valor_vazio):
    service = UsuarioService()
    dados = _dados_base()
    dados["campus"] = valor_vazio

    with pytest.raises(ValidacaoError) as exc_info:
        service.cadastrar_usuario(dados)

    erro = exc_info.value
    assert "campus" in erro.mensagem
    assert "senha" not in erro.dados_retidos


def test_falha_cpf_duplicado_retendo_dados_sem_senha():
    service = UsuarioService()
    service.cadastrar_usuario(_dados_base())

    duplicado = _dados_base()
    duplicado["nome_completo"] = "Outro Servidor"
    duplicado["cpf"] = "12345678900"
    duplicado["email_institucional"] = "outro@ifpe.edu.br"
    duplicado["senha"] = "outrasenha123"

    with pytest.raises(ValidacaoError) as exc_info:
        service.cadastrar_usuario(duplicado)

    erro = exc_info.value
    assert "cpf" in erro.mensagem.lower()
    assert erro.dados_retidos["nome_completo"] == "Outro Servidor"
    assert erro.dados_retidos["email_institucional"] == "outro@ifpe.edu.br"
    assert "senha" not in erro.dados_retidos


def test_falha_email_duplicado():
    service = UsuarioService()
    service.cadastrar_usuario(_dados_base())

    duplicado = _dados_base()
    duplicado["nome_completo"] = "Carlos Lima"
    duplicado["cpf"] = "111.222.333-44"
    duplicado["email_institucional"] = "ANA.SOUZA@IFPE.EDU.BR"

    with pytest.raises(ValidacaoError) as exc_info:
        service.cadastrar_usuario(duplicado)

    erro = exc_info.value
    assert "e-mail" in erro.mensagem.lower()
    assert erro.dados_retidos["nome_completo"] == "Carlos Lima"
    assert "senha" not in erro.dados_retidos


@pytest.mark.parametrize("senha_curta", ["1", "123", "12345"])
def test_falha_senha_menor_que_seis_caracteres(senha_curta):
    service = UsuarioService()
    dados = _dados_base()
    dados["senha"] = senha_curta

    with pytest.raises(ValidacaoError) as exc_info:
        service.cadastrar_usuario(dados)

    erro = exc_info.value
    assert "6" in erro.mensagem
    assert erro.dados_retidos["nome_completo"] == "Ana Clara Souza"
    assert "senha" not in erro.dados_retidos
