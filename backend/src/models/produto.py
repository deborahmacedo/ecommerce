from dataclasses import asdict, dataclass
from enum import Enum
from pydantic import BaseModel, StrictInt


class TipoProduto(str, Enum):
    """Tipos de produto suportados pelo sistema."""

    NORMAL = "NORMAL"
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
        return cls(
            codigo=int(data["codigo"]),
            preco=float(data["preco"]),
            estoque=int(data["estoque"]),
            tipo=tipo,
        )


class ProdutoCreateRequest(BaseModel):
    codigo: StrictInt
    preco: float
    tipo: str | None = None


class ProdutoResponse(BaseModel):
    codigo: int
    preco: float
    estoque: int
    tipo: str


class ReajustePrecoRequest(BaseModel):
    taxa: float


class MovimentacaoEstoqueRequest(BaseModel):
    quantidade: StrictInt


EntradaEstoqueRequest = MovimentacaoEstoqueRequest
SaidaEstoqueRequest = MovimentacaoEstoqueRequest


class EstoqueResponse(BaseModel):
    codigo: int
    estoque: int
