import pytest
from fastapi.testclient import TestClient

from src.api import routes
from src.api.main import app
from src.service.produto_service import ProdutoService
from src.service.venda_service import VendaService


@pytest.fixture
def client(
    produto_service: ProdutoService,
    venda_service: VendaService,
    monkeypatch: pytest.MonkeyPatch,
) -> TestClient:
    """Fornece um cliente HTTP isolado usando repositório temporário em disco."""
    monkeypatch.setattr(routes, "service", produto_service)
    monkeypatch.setattr(routes, "venda_service", venda_service)
    return TestClient(app)


class TestCadastroProdutoEstoqueInicialAPI:
    def test_post_produto_com_estoque_inicial(self, client: TestClient) -> None:
        resposta = client.post(
            "/loja/produto",
            json={"codigo": 123, "preco": 59.90, "tipo": "NORMAL", "estoque": 20},
        )

        assert resposta.status_code == 201
        assert resposta.json() == {
            "codigo": 123,
            "preco": 59.90,
            "estoque": 20,
            "tipo": "NORMAL",
        }

        consulta = client.get("/loja/produto/123/estoque")
        assert consulta.status_code == 200
        assert consulta.json() == {"codigo": 123, "estoque": 20}

    def test_post_produto_sem_estoque_inicia_com_zero(self, client: TestClient) -> None:
        resposta = client.post(
            "/loja/produto",
            json={"codigo": 124, "preco": 39.90, "tipo": "NORMAL"},
        )

        assert resposta.status_code == 201
        assert resposta.json()["estoque"] == 0

    def test_post_produto_com_estoque_nulo_ou_zero(self, client: TestClient) -> None:
        resp_nulo = client.post(
            "/loja/produto",
            json={"codigo": 125, "preco": 45.00, "estoque": None},
        )
        resp_zero = client.post(
            "/loja/produto",
            json={"codigo": 126, "preco": 45.00, "estoque": 0},
        )

        assert resp_nulo.status_code == 201
        assert resp_nulo.json()["estoque"] == 0
        assert resp_zero.status_code == 201
        assert resp_zero.json()["estoque"] == 0

    @pytest.mark.parametrize("estoque_negativo", [-1, -20])
    def test_post_produto_rejeita_estoque_negativo_com_400(
        self, client: TestClient, estoque_negativo: int
    ) -> None:
        resposta = client.post(
            "/loja/produto",
            json={"codigo": 127, "preco": 59.90, "tipo": "NORMAL", "estoque": estoque_negativo},
        )

        assert resposta.status_code == 400
        assert "detail" in resposta.json()
        assert client.get("/loja/produto/127/estoque").status_code == 404

    @pytest.mark.parametrize("estoque_invalido", [True, 1.5, "20"])
    def test_post_produto_rejeita_estoque_tipo_invalido_com_400(
        self, client: TestClient, estoque_invalido: object
    ) -> None:
        resposta = client.post(
            "/loja/produto",
            json={"codigo": 128, "preco": 59.90, "tipo": "NORMAL", "estoque": estoque_invalido},
        )

        assert resposta.status_code == 400
        assert client.get("/loja/produto/128/estoque").status_code == 404
