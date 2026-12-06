import pytest

from src.models.exceptions import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    ProdutoNaoEncontradoError,
)
from src.models.produto import ProdutoDestaque
from src.repository.produto_repository import ProdutoRepository
from src.service.produto_service import ProdutoService
from src.service.venda_service import VendaService


class TestRealizarVenda:
    def test_realizar_venda_baixa_estoques_e_calcula_total(
        self,
        produto_service: ProdutoService,
        venda_service: VendaService,
    ) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        produto_service.cadastrar_produto(codigo=456, preco=69.90)
        produto_service.entrada_estoque(codigo=456, quantidade=8)

        resultado = venda_service.realizar_venda(
            itens=[
                {"codigo": 123, "quantidade": 2},
                {"codigo": 456, "quantidade": 1},
            ]
        )

        assert resultado == {
            "total": 189.70,
            "itens": [
                {"codigo": 123, "quantidade": 2, "subtotal": 119.80, "estoque": 13},
                {"codigo": 456, "quantidade": 1, "subtotal": 69.90, "estoque": 7},
            ],
        }
        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 13}
        assert produto_service.consultar_estoque(codigo=456) == {"codigo": 456, "estoque": 7}

    def test_realizar_venda_produto_inexistente_nao_altera_estoques(
        self,
        produto_service: ProdutoService,
        venda_service: VendaService,
    ) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        with pytest.raises(ProdutoNaoEncontradoError):
            venda_service.realizar_venda(
                itens=[
                    {"codigo": 123, "quantidade": 2},
                    {"codigo": 999, "quantidade": 1},
                ]
            )

        # Garante atomicidade: estoque do primeiro item permanece intacto
        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 15}

    def test_realizar_venda_estoque_insuficiente_nao_altera_estoques(
        self,
        produto_service: ProdutoService,
        venda_service: VendaService,
    ) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        produto_service.cadastrar_produto(codigo=456, preco=69.90)
        produto_service.entrada_estoque(codigo=456, quantidade=3)

        with pytest.raises(EstoqueInsuficienteError):
            venda_service.realizar_venda(
                itens=[
                    {"codigo": 123, "quantidade": 2},
                    {"codigo": 456, "quantidade": 10},
                ]
            )

        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 15}
        assert produto_service.consultar_estoque(codigo=456) == {"codigo": 456, "estoque": 3}

    def test_realizar_venda_lista_vazia_lanca_erro(self, venda_service: VendaService) -> None:
        with pytest.raises(DadosInvalidosError):
            venda_service.realizar_venda(itens=[])

    @pytest.mark.parametrize("quantidade_invalida", [0, -2])
    def test_realizar_venda_rejeita_quantidade_nao_positiva_e_nao_altera_estoques(
        self,
        produto_service: ProdutoService,
        venda_service: VendaService,
        quantidade_invalida: int,
    ) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        produto_service.cadastrar_produto(codigo=456, preco=69.90)
        produto_service.entrada_estoque(codigo=456, quantidade=8)

        with pytest.raises(DadosInvalidosError):
            venda_service.realizar_venda(
                itens=[
                    {"codigo": 123, "quantidade": 2},
                    {"codigo": 456, "quantidade": quantidade_invalida},
                ]
            )

        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 15}
        assert produto_service.consultar_estoque(codigo=456) == {"codigo": 456, "estoque": 8}
    def test_realizar_venda_produto_destaque_acumula_pontuacao(
        self,
        produto_service: ProdutoService,
        venda_service: VendaService,
        repository: ProdutoRepository,
    ) -> None:
        produto_service.cadastrar_produto(codigo=300, preco=25.0, tipo="DESTAQUE")
        produto_service.entrada_estoque(codigo=300, quantidade=100)

        venda_service.realizar_venda(itens=[{"codigo": 300, "quantidade": 54}])
        produto = repository.buscar_por_codigo(300)
        assert isinstance(produto, ProdutoDestaque)
        assert produto.pontuacao == 15

        venda_service.realizar_venda(itens=[{"codigo": 300, "quantidade": 9}])
        produto = repository.buscar_por_codigo(300)
        assert isinstance(produto, ProdutoDestaque)
        assert produto.pontuacao == 15

        venda_service.realizar_venda(itens=[{"codigo": 300, "quantidade": 10}])
        produto = repository.buscar_por_codigo(300)
        assert isinstance(produto, ProdutoDestaque)
        assert produto.pontuacao == 16

    def test_realizar_venda_produto_destaque_mesmo_codigo_repetido_na_venda(
        self,
        produto_service: ProdutoService,
        venda_service: VendaService,
        repository: ProdutoRepository,
    ) -> None:
        produto_service.cadastrar_produto(codigo=301, preco=15.0, tipo="DESTAQUE")
        produto_service.entrada_estoque(codigo=301, quantidade=20)

        venda_service.realizar_venda(
            itens=[
                {"codigo": 301, "quantidade": 6},
                {"codigo": 301, "quantidade": 6},
            ]
        )

        produto = repository.buscar_por_codigo(301)
        assert isinstance(produto, ProdutoDestaque)
        assert produto.pontuacao == 11

    def test_realizar_venda_com_falha_nao_altera_pontuacao_produto_destaque(
        self,
        produto_service: ProdutoService,
        venda_service: VendaService,
        repository: ProdutoRepository,
    ) -> None:
        produto_service.cadastrar_produto(codigo=302, preco=30.0, tipo="DESTAQUE")
        produto_service.entrada_estoque(codigo=302, quantidade=50)
        produto_service.cadastrar_produto(codigo=303, preco=10.0)
        produto_service.entrada_estoque(codigo=303, quantidade=1)

        with pytest.raises(EstoqueInsuficienteError):
            venda_service.realizar_venda(
                itens=[
                    {"codigo": 302, "quantidade": 20},
                    {"codigo": 303, "quantidade": 5},
                ]
            )

        produto = repository.buscar_por_codigo(302)
        assert isinstance(produto, ProdutoDestaque)
        assert produto.pontuacao == 10
        assert produto.estoque == 50
