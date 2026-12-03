"""Excecoes do dominio.

Todas descendem de ErroDeDominio, entao a camada de fora captura
qualquer violacao de regra de negocio de uma vez:

    try:
        pedido.confirmar()
    except ErroDeDominio as e:
        print(f"Nao foi possivel confirmar: {e}")

E o uso mais simples de heranca no projeto: as subclasses nao herdam
comportamento, herdam classificacao.
"""


class ErroDeDominio(Exception):
    """Regra de negocio violada. Base de todas as outras."""


class EstoqueInsuficiente(ErroDeDominio):
    """A quantidade pedida e maior que o estoque do ingrediente."""


class UnidadeIncompativel(ErroDeDominio):
    """A receita informou uma unidade diferente da que o ingrediente usa."""


class QuantidadeInvalida(ErroDeDominio):
    """Quantidade zero ou negativa onde so faz sentido valor positivo."""


class TipoDeProdutoDesconhecido(ErroDeDominio):
    """A fabrica nao sabe criar esse tipo de produto."""


class DadosDoProdutoIncompletos(ErroDeDominio):
    """Faltou informacao obrigatoria para o tipo de produto pedido."""


class PedidoVazio(ErroDeDominio):
    """Confirmar um pedido que nao tem nenhum item."""


class TransicaoInvalida(ErroDeDominio):
    """Operacao que o estado atual do pedido nao permite."""


class DescontoInvalido(ErroDeDominio):
    """Percentual ou valor de desconto fora do que faz sentido."""
