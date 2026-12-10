import json
import pytest

from src.api import routes
from src.models.exceptions import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    ProdutoDuplicadoError,
    ProdutoNaoEncontradoError,
)
from src.models.produto import ProdutoCreateRequest, ProdutoDestaque, ReajustePrecoRequest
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

    def test_cadastrar_produto_com_estoque_inicial_informado(
        self, produto_service: ProdutoService
    ) -> None:
        resultado = produto_service.cadastrar_produto(
            codigo=123, preco=59.90, tipo="NORMAL", estoque=20
        )

        assert resultado == {
            "codigo": 123,
            "preco": 59.90,
            "estoque": 20,
            "tipo": "NORMAL",
        }
        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 20}

    def test_cadastrar_produto_com_estoque_inicial_zero_explicito(
        self, produto_service: ProdutoService
    ) -> None:
        resultado = produto_service.cadastrar_produto(codigo=130, preco=25.00, estoque=0)

        assert resultado == {
            "codigo": 130,
            "preco": 25.00,
            "estoque": 0,
            "tipo": "NORMAL",
        }

    def test_cadastrar_produto_destaque_e_importado_com_estoque_inicial(
        self, produto_service: ProdutoService
    ) -> None:
        destaque = produto_service.cadastrar_produto(
            codigo=131, preco=120.00, tipo="DESTAQUE", estoque=15
        )
        importado = produto_service.cadastrar_produto(
            codigo=132, preco=250.00, tipo="IMPORTADO", estoque=8
        )

        assert destaque == {
            "codigo": 131,
            "preco": 120.00,
            "estoque": 15,
            "tipo": "DESTAQUE",
            "pontuacao": 10,
        }
        assert importado == {
            "codigo": 132,
            "preco": 250.00,
            "estoque": 8,
            "tipo": "IMPORTADO",
        }

    @pytest.mark.parametrize("estoque_invalido", [-1, -20, True, 1.5, "10"])
    def test_cadastrar_produto_rejeita_estoque_inicial_invalido(
        self,
        produto_service: ProdutoService,
        repository: ProdutoRepository,
        estoque_invalido: object,
    ) -> None:
        with pytest.raises(DadosInvalidosError):
            produto_service.cadastrar_produto(
                codigo=133,
                preco=49.90,
                tipo="NORMAL",
                estoque=estoque_invalido,  # type: ignore[arg-type]
            )

        assert repository.buscar_por_codigo(133) is None

    def test_cadastrar_produto_tipo_normal_explicito(self, produto_service: ProdutoService) -> None:
        resultado = produto_service.cadastrar_produto(codigo=124, preco=39.90, tipo="NORMAL")

        assert resultado == {
            "codigo": 124,
            "preco": 39.90,
            "estoque": 0,
            "tipo": "NORMAL",
        }

    def test_cadastrar_produto_importado_mantem_atributos(
        self, produto_service: ProdutoService
    ) -> None:
        resultado = produto_service.cadastrar_produto(codigo=125, preco=200.00, tipo="IMPORTADO")

        assert resultado == {
            "codigo": 125,
            "preco": 200.00,
            "estoque": 0,
            "tipo": "IMPORTADO",
        }

    def test_cadastrar_produto_destaque_inicia_com_10_pontos(
        self, produto_service: ProdutoService
    ) -> None:
        resultado = produto_service.cadastrar_produto(codigo=128, preco=99.90, tipo="DESTAQUE")

        assert resultado == {
            "codigo": 128,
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

        with pytest.raises(DadosInvalidosError):
                    produto_service.cadastrar_produto(codigo=12, preco=-1)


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

    @pytest.mark.parametrize("quantidade_invalida", [0, -5])
    def test_entrada_estoque_rejeita_quantidade_nao_positiva_e_nao_altera_saldo(
        self, produto_service: ProdutoService, quantidade_invalida: int
    ) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        with pytest.raises(DadosInvalidosError):
            produto_service.entrada_estoque(codigo=123, quantidade=quantidade_invalida)

        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 15}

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

    @pytest.mark.parametrize("quantidade_invalida", [0, -3])
    def test_saida_estoque_rejeita_quantidade_nao_positiva_e_nao_altera_saldo(
        self, produto_service: ProdutoService, quantidade_invalida: int
    ) -> None:
        produto_service.cadastrar_produto(codigo=123, preco=59.90)
        produto_service.entrada_estoque(codigo=123, quantidade=15)

        with pytest.raises(DadosInvalidosError):
            produto_service.saida_estoque(codigo=123, quantidade=quantidade_invalida)

        assert produto_service.consultar_estoque(codigo=123) == {"codigo": 123, "estoque": 15}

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


class TestReajustarImportados:
    def test_reajustar_importados_aplica_taxa_apenas_nos_importados(
        self,
        produto_service: ProdutoService,
        repository: ProdutoRepository,
    ) -> None:
        repository.filepath.write_text(
            json.dumps(
                [
                    {"codigo": 1, "preco": 100.00, "estoque": 5, "tipo": "NORMAL"},
                    {"codigo": 2, "preco": 200.00, "estoque": 3, "tipo": "IMPORTADO"},
                    {"codigo": 3, "preco": 300.00, "estoque": 8, "tipo": "DESTAQUE"},
                    {"codigo": 4, "preco": 50.00, "estoque": 2, "tipo": "IMPORTADO"},
                ]
            ),
            encoding="utf-8",
        )

        resultado = produto_service.reajustar_importados(taxa=10.5)

        assert resultado == [
            {"codigo": 2, "preco": 221.00, "estoque": 3, "tipo": "IMPORTADO"},
            {"codigo": 4, "preco": 55.25, "estoque": 2, "tipo": "IMPORTADO"},
        ]
        assert repository.buscar_por_codigo(1).preco == 100.00
        assert repository.buscar_por_codigo(2).preco == 221.00
        assert repository.buscar_por_codigo(3).preco == 300.00
        assert repository.buscar_por_codigo(4).preco == 55.25

    def test_reajustar_importados_sem_produtos_importados_retorna_lista_vazia(
        self,
        produto_service: ProdutoService,
        repository: ProdutoRepository,
    ) -> None:
        produto_service.cadastrar_produto(codigo=10, preco=80.00, tipo="NORMAL")

        resultado = produto_service.reajustar_importados(taxa=15.0)

        assert resultado == []
        assert repository.buscar_por_codigo(10).preco == 80.00

    @pytest.mark.parametrize("taxa_invalida", [0, -10.0, True, float("nan"), float("inf")])
    def test_reajustar_importados_rejeita_taxa_invalida_sem_alterar_precos(
        self,
        produto_service: ProdutoService,
        repository: ProdutoRepository,
        taxa_invalida: float,
    ) -> None:
        produto_service.cadastrar_produto(codigo=20, preco=200.00, tipo="IMPORTADO")

        with pytest.raises(DadosInvalidosError):
            produto_service.reajustar_importados(taxa=taxa_invalida)

        assert repository.buscar_por_codigo(20).preco == 200.00


class TestRotasProdutoImportado:
    def test_rotas_cadastro_importado_e_reajuste(
        self,
        produto_service: ProdutoService,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(routes, "service", produto_service)

        criado_importado = routes.cadastrar_produto(
            ProdutoCreateRequest(codigo=101, preco=200.00, tipo="IMPORTADO")
        )
        routes.cadastrar_produto(ProdutoCreateRequest(codigo=102, preco=100.00))

        assert criado_importado == {
            "codigo": 101,
            "preco": 200.00,
            "estoque": 0,
            "tipo": "IMPORTADO",
        }

        reajustados = routes.reajustar_produtos_importados(ReajustePrecoRequest(taxa=10.5))

        assert reajustados == [
            {
                "codigo": 101,
                "preco": 221.00,
                "estoque": 0,
                "tipo": "IMPORTADO",
            }
        ]

        rota_reajuste = next(
            r for r in routes.router.routes if getattr(r, "path", None) == "/loja/produto/reajuste"
        )
        assert "PUT" in rota_reajuste.methods
        assert rota_reajuste.status_code == 200