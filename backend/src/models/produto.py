from dataclasses import asdict, dataclass
from enum import Enum
from pydantic import BaseModel, StrictInt


class TipoProduto(str, Enum):
    """Tipos de produto suportados pelo sistema."""

    NORMAL = "NORMAL"
    DESTAQUE = "DESTAQUE"
    IMPORTADO = "IMPORTADO"


@dataclass
class Produto:
    """Representa um produto padrão do estoque."""

    codigo: int
    preco: float
    estoque: int = 0
    tipo: str = TipoProduto.NORMAL.value

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Produto":
        tipo = str(data.get("tipo") or TipoProduto.NORMAL.value).upper()
        if tipo == TipoProduto.DESTAQUE.value:
            return ProdutoDestaque(
                codigo=int(data["codigo"]),
                preco=float(data["preco"]),
                estoque=int(data["estoque"]),
                tipo=TipoProduto.DESTAQUE.value,
                pontuacao=int(data.get("pontuacao", 10)),
            )
        return cls(
            codigo=int(data["codigo"]),
            preco=float(data["preco"]),
            estoque=int(data["estoque"]),
            tipo=tipo,
        )


@dataclass
class ProdutoDestaque(Produto):
    """Produto destaque com pontuação de popularidade."""

    tipo: str = TipoProduto.DESTAQUE.value
    pontuacao: int = 10

    def registrar_venda(self, quantidade: int) -> None:
        """Incrementa 1 ponto a cada 10 unidades vendidas na venda."""
        self.pontuacao += quantidade // 10


class ProdutoCreateRequest(BaseModel):
    codigo: StrictInt
    preco: float
    tipo: str | None = None
    estoque: StrictInt | None = None


class ProdutoResponse(BaseModel):
    codigo: int
    preco: float
    estoque: int
    tipo: str
    pontuacao: int | None = None


class ReajustePrecoRequest(BaseModel):
    taxa: float


class MovimentacaoEstoqueRequest(BaseModel):
    quantidade: StrictInt


EntradaEstoqueRequest = MovimentacaoEstoqueRequest
SaidaEstoqueRequest = MovimentacaoEstoqueRequest


class EstoqueResponse(BaseModel):
    codigo: int
    estoque: int
