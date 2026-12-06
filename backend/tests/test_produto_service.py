import json
import pytest

from src.models.exceptions import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    ProdutoDuplicadoError,
    ProdutoNaoEncontradoError,
)
from src.models.produto import ProdutoDestaque
from src.repository.produto_repository import ProdutoRepository
from src.service.produto_service import ProdutoService


class TestCadastrarProduto:
    def test_cadastrar_produto_cria_com_estoque_zero(self, produto_service: ProdutoService) -> None:
        resultado = produto_service.cadastrar_produto(codigo=123, preco=59.90)

        assert resultado == {
            "codigo": 123,
            "preco": 59.90,
            "estoque": 0,
            "tipo": "NORMAL",
        }

    def test_cadastrar_produto_tipo_normal_explicito(self, produto_service: ProdutoService) -> None:
        resultado = produto_service.cadastrar_produto(codigo=124, preco=39.90, tipo="NORMAL")

        assert resultado == {
            "codigo": 124,
            "preco": 39.90,
            "estoque": 0,
            "tipo": "NORMAL",
        }

    def test_cadastrar_produto_destaque_inicia_com_10_pontos(
        self, produto_service: ProdutoService
    ) -> None:
        resultado = produto_service.cadastrar_produto(codigo=125, preco=99.90, tipo="DESTAQUE")

        assert resultado == {
            "codigo": 125,
            "preco": 99.90,
            "estoque": 0,
            "tipo": "DESTAQUE",
            "pontuacao": 10,
        }

    def test_cadastrar_produto_rejeita_tipo_invalido(self, produto_service: ProdutoService) -> None:
        with pytest.raises(DadosInvalidosError):
            produto_service.cadastrar_produto(codigo=126, preco=20.0, tipo="PROMOCIONAL")

        with pytest.raises(DadosInvalidosError):
            produto_service.cadastrar_produto(codigo=127, preco=20.0, tipo="")

    def test_repositorio_carrega_produto_legado_sem_tipo_como_normal(
        self, repository: ProdutoRepository
    ) -> None:
        repository.filepath.write_text(
            json.dumps([{"codigo": 1, "preco": 10.0, "estoque": 5}]),
            encoding="utf-8",
        )

        produto = repository.buscar_por_codigo(1)

        assert produto is not None
        assert produto.tipo == "NORMAL"
        assert not isinstance(produto, ProdutoDestaque)

    def test_cadastrar_produto_rejeita_codigo_duplicado(self, produto_service: ProdutoService) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)

        with pytest.raises(ProdutoDuplicadoError):
            produto_service.cadastrar_produto(codigo=123, preco=75.00)

    def test_cadastrar_produto_rejeita_dados_invalidos(self, produto_service: ProdutoService) -> None:
        with pytest.raises(DadosInvalidosError):
            produto_service.cadastrar_produto(codigo=-1, preco=50.0)

        with pytest.raises(DadosInvalidosError):
            produto_service.cadastrar_produto(codigo=10, preco=0)


class TestConsultarEstoque:
    def test_consultar_estoque_retorna_saldo_correto(self, produto_service: ProdutoService) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        resultado = produto_service.consultar_estoque(codigo=123)

        assert resultado == {"codigo": 123, "estoque": 15}

    def test_consultar_estoque_produto_inexistente(self, produto_service: ProdutoService) -> None:
        with pytest.raises(ProdutoNaoEncontradoError):
            produto_service.consultar_estoque(codigo=999)


class TestEntradaEstoque:
    def test_entrada_estoque_soma_quantidade(self, produto_service: ProdutoService) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        resultado = produto_service.entrada_estoque(codigo=123, quantidade=10)

        assert resultado == {"codigo": 123, "estoque": 25}
        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 25}

    def test_entrada_estoque_produto_inexistente(self, produto_service: ProdutoService) -> None:
        with pytest.raises(ProdutoNaoEncontradoError):
            produto_service.entrada_estoque(codigo=999, quantidade=10)

    def test_entrada_estoque_preserva_pontuacao_produto_destaque(
        self,
        produto_service: ProdutoService,
        repository: ProdutoRepository,
    ) -> None:
        produto_service.cadastrar_produto(codigo=200, preco=80.0, tipo="DESTAQUE")

        produto_service.entrada_estoque(codigo=200, quantidade=25)
        produto = repository.buscar_por_codigo(200)

        assert isinstance(produto, ProdutoDestaque)
        assert produto.estoque == 25
        assert produto.pontuacao == 10


class TestSaidaEstoque:
    def test_saida_estoque_subtrai_quantidade(self, produto_service: ProdutoService) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        resultado = produto_service.saida_estoque(codigo=123, quantidade=10)

        assert resultado == {"codigo": 123, "estoque": 5}
        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 5}

    def test_saida_estoque_zera_saldo_quando_quantidade_igual_ao_estoque(
        self, produto_service: ProdutoService
    ) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=5)

        resultado = produto_service.saida_estoque(codigo=123, quantidade=5)

        assert resultado == {"codigo": 123, "estoque": 0}
        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 0}

    def test_saida_estoque_insuficiente_rejeita_e_nao_altera_saldo(
        self, produto_service: ProdutoService
    ) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=5)

        with pytest.raises(EstoqueInsuficienteError) as exc_info:
            produto_service.saida_estoque(codigo=123, quantidade=12)

        assert str(exc_info.value) == "Estoque insuficiente para o produto 123"
        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 5}

    def test_saida_estoque_produto_inexistente(self, produto_service: ProdutoService) -> None:
        with pytest.raises(ProdutoNaoEncontradoError):
            produto_service.saida_estoque(codigo=999, quantidade=5)