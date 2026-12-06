class LojaDomainError(Exception):
    """Exceção base para regras de negócio da loja."""


class ProdutoDuplicadoError(LojaDomainError):
    """Levantada ao tentar cadastrar produto com código já existente."""


class DadosInvalidosError(LojaDomainError):
    """Levantada quando dados violam regras de negócio (ex: preço <= 0)."""


class ProdutoNaoEncontradoError(LojaDomainError):
    def __init__(self, codigo: int | str):
        self.codigo = codigo
        msg = f"Produto com código {codigo} não encontrado." if isinstance(codigo, int) else str(codigo)
        super().__init__(msg)


class EstoqueInsuficienteError(LojaDomainError):
    def __init__(self, codigo: int) -> None:
        self.codigo = codigo
        super().__init__(f"Estoque insuficiente para o produto {codigo}")