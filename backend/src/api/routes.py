from fastapi import APIRouter, status

from src.models.exceptions import DadosInvalidosError, ProdutoNaoEncontradoError
from src.models.produto import (
    EstoqueResponse,
    MovimentacaoEstoqueRequest,
    ProdutoCreateRequest,
    ProdutoResponse,
    ReajustePrecoRequest,
)
from src.models.venda import VendaCreateRequest, VendaResponse
from src.service.produto_service import ProdutoService
from src.service.venda_service import VendaService

router = APIRouter(prefix="/loja", tags=["Loja"])
service = ProdutoService()
venda_service = VendaService()


@router.post(
    "/produto",
    response_model=ProdutoResponse,
    response_model_exclude_none=True,
    status_code=status.HTTP_201_CREATED,
)
def cadastrar_produto(payload: ProdutoCreateRequest) -> dict:
    return service.cadastrar_produto(
        codigo=payload.codigo,
        preco=payload.preco,
        tipo=payload.tipo,
        estoque=payload.estoque,
    )


@router.put(
    "/produto/reajuste",
    response_model=list[ProdutoResponse],
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK,
)
def reajustar_produtos_importados(payload: ReajustePrecoRequest) -> list[dict]:
    return service.reajustar_importados(taxa=payload.taxa)


@router.get(
    "/produto/{codigo}/estoque",
    response_model=EstoqueResponse,
    status_code=status.HTTP_200_OK,
)
def consultar_estoque(codigo: int):
    return service.consultar_estoque(codigo)


@router.put("/produto/{codigo}/entrada", response_model=EstoqueResponse, status_code=status.HTTP_200_OK)
def entrada_estoque(codigo: int, payload: MovimentacaoEstoqueRequest) -> dict:
    return service.entrada_estoque(codigo=codigo, quantidade=payload.quantidade)


@router.put(
    "/produto/{codigo}/saida",
    response_model=EstoqueResponse,
    status_code=status.HTTP_200_OK,
)
def saida_estoque(codigo: int, payload: MovimentacaoEstoqueRequest) -> dict:
    return service.saida_estoque(codigo=codigo, quantidade=payload.quantidade)


@router.post("/venda", response_model=VendaResponse, status_code=status.HTTP_201_CREATED)
def realizar_venda(payload: VendaCreateRequest) -> dict:
    itens_dict = [item.model_dump() for item in payload.itens]
    return venda_service.realizar_venda(itens=itens_dict)
