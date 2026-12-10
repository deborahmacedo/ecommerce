import math

from src.models.exceptions import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    ProdutoDuplicadoError,
    ProdutoNaoEncontradoError,
)
from src.models.produto import Produto, ProdutoDestaque, TipoProduto
from src.repository.produto_repository import ProdutoRepository


class ProdutoService:
    def __init__(self, repository: ProdutoRepository | None = None) -> None:
        self.repository = repository or ProdutoRepository()

    @staticmethod
    def _validar_tipo(tipo: str | None) -> str:
        if tipo is None:
            return TipoProduto.NORMAL.value

        if not isinstance(tipo, str):
            tipos = ", ".join(item.value for item in TipoProduto)
            raise DadosInvalidosError(f"Tipo de produto inválido. Valores aceitos: {tipos}.")

        tipo_normalizado = tipo.strip().upper()
        tipos_validos = {item.value for item in TipoProduto}
        if tipo_normalizado not in tipos_validos:
            tipos = ", ".join(item.value for item in TipoProduto)
            raise DadosInvalidosError(f"Tipo de produto inválido. Valores aceitos: {tipos}.")

        return tipo_normalizado

    def cadastrar_produto(
        self,
        codigo: int,
        preco: float,
        tipo: str | None = None,
        estoque: int | None = None,
    ) -> dict:
        if isinstance(codigo, bool) or not isinstance(codigo, int) or codigo <= 0:
            raise DadosInvalidosError("O código do produto deve ser um inteiro positivo.")

        if (
            isinstance(preco, bool)
            or not isinstance(preco, (int, float))
            or math.isnan(preco)
            or math.isinf(preco)
            or preco <= 0
        ):
            raise DadosInvalidosError("O preço do produto deve ser maior que zero.")

        if estoque is None:
            estoque_inicial = 0
        elif isinstance(estoque, bool) or not isinstance(estoque, int) or estoque < 0:
            raise DadosInvalidosError("O estoque inicial deve ser um número inteiro maior ou igual a zero.")
        else:
            estoque_inicial = estoque

        tipo_normalizado = self._validar_tipo(tipo)

        if self.repository.buscar_por_codigo(codigo) is not None:
            raise ProdutoDuplicadoError(f"Já existe um produto cadastrado com o código {codigo}.")

        preco_arredondado = round(float(preco), 2)
        if tipo_normalizado == TipoProduto.DESTAQUE.value:
            novo_produto: Produto = ProdutoDestaque(
                codigo=codigo,
                preco=preco_arredondado,
                estoque=estoque_inicial,
            )
        else:
            novo_produto = Produto(
                codigo=codigo,
                preco=preco_arredondado,
                estoque=estoque_inicial,
                tipo=tipo_normalizado,
            )
        self.repository.adicionar(novo_produto)
        return novo_produto.to_dict()

    def reajustar_importados(self, taxa: float) -> list[dict]:
        """Aplica reajuste percentual de preço apenas aos produtos do tipo IMPORTADO."""
        if (
            isinstance(taxa, bool)
            or not isinstance(taxa, (int, float))
            or math.isnan(taxa)
            or math.isinf(taxa)
            or taxa <= 0
        ):
            raise DadosInvalidosError("A taxa de reajuste deve ser maior que zero.")

        produtos = self.repository.listar_todos()
        importados_atualizados: list[dict] = []

        for produto in produtos:
            if produto.tipo == TipoProduto.IMPORTADO.value:
                produto.preco = round(produto.preco * (1 + float(taxa) / 100), 2)
                importados_atualizados.append(produto.to_dict())

        if importados_atualizados:
            self.repository.salvar_todos(produtos)

        return importados_atualizados

    def entrada_estoque(self, codigo: int, quantidade: int) -> dict:
        if isinstance(codigo, bool) or not isinstance(codigo, int) or codigo <= 0:
            raise DadosInvalidosError("O código do produto deve ser um inteiro positivo.")

        if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade <= 0:
            raise DadosInvalidosError("A quantidade de entrada deve ser um número inteiro maior que zero.")

        produto = self.repository.buscar_por_codigo(codigo)
        if produto is None:
            raise ProdutoNaoEncontradoError(codigo)

        produto.estoque += quantidade
        self.repository.atualizar(produto)
        return {"codigo": produto.codigo, "estoque": produto.estoque}

    def consultar_estoque(self, codigo: int) -> dict[str, int]:
        if isinstance(codigo, bool) or not isinstance(codigo, int) or codigo <= 0:
            raise DadosInvalidosError("O código do produto deve ser um um inteiro positivo.")

        produto = self.repository.buscar_por_codigo(codigo)
        if produto is None:
            raise ProdutoNaoEncontradoError(codigo)

        return {"codigo": produto.codigo, "estoque": produto.estoque}

    def saida_estoque(self, codigo: int, quantidade: int) -> dict:
        if isinstance(codigo, bool) or not isinstance(codigo, int) or codigo <= 0:
            raise DadosInvalidosError("O código do produto deve ser um inteiro positivo.")

        if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade <= 0:
            raise DadosInvalidosError("A quantidade de saída deve ser um número inteiro maior que zero.")

        produto = self.repository.buscar_por_codigo(codigo)
        if produto is None:
            raise ProdutoNaoEncontradoError(codigo)

        if quantidade > produto.estoque:
            raise EstoqueInsuficienteError(codigo)

        produto.estoque -= quantidade
        self.repository.atualizar(produto)
        return {"codigo": produto.codigo, "estoque": produto.estoque}
