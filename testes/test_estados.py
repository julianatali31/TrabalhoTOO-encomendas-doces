"""PADRAO STATE: ciclo de vida da encomenda.

Cada teste de recusa aqui corresponde a uma regra que, numa versao com
`if pedido.status == ...`, precisaria ser escrita a mao em cada caminho
que mexe no pedido. Aqui a recusa vem da classe base EstadoPedido, que
nega por padrao.
"""

from decimal import Decimal

import pytest

from doceria import (
    Cancelado,
    DescontoPercentual,
    DoceDeReceita,
    DoceRevenda,
    EmProducao,
    Entregue,
    Ingrediente,
    Novo,
    Pedido,
    Pronto,
    Receita,
)
from doceria.erros import (
    EstoqueInsuficiente,
    PedidoVazio,
    QuantidadeInvalida,
    TransicaoInvalida,
)


@pytest.fixture
def pedido(cookie: DoceDeReceita, refrigerante: DoceRevenda) -> Pedido:
    """Encomenda de 10 cookies (40,00) e 2 refrigerantes (12,00).

    subtotal 52,00 | custo 10x1,20 + 2x3,00 = 18,00
    """
    p = Pedido(42, "Bianca")
    p.adicionar_item(cookie, 10)
    p.adicionar_item(refrigerante, 2)
    return p


class TestNovo:
    def test_encomenda_nasce_nova(self):
        assert isinstance(Pedido(1, "Bia").estado, Novo)

    def test_nova_e_editavel(self, pedido: Pedido):
        assert pedido.estado.editavel() is True

    def test_nova_aceita_itens(self, pedido: Pedido):
        assert len(pedido.itens) == 2

    def test_nova_aceita_mudar_desconto(self, pedido: Pedido):
        pedido.aplicar_estrategia(DescontoPercentual("0.10"))
        assert pedido.desconto() == Decimal("5.20")

    def test_nova_nao_reservou_insumos(self, pedido: Pedido, farinha: Ingrediente):
        assert pedido.estado.insumos_estornaveis() is False
        assert farinha.estoque == Decimal(5000)

    def test_quantidade_zero_e_recusada(self, cookie: DoceDeReceita):
        with pytest.raises(QuantidadeInvalida):
            Pedido(1, "Bia").adicionar_item(cookie, 0)

    def test_nao_da_para_marcar_pronto_antes_de_confirmar(self, pedido: Pedido):
        with pytest.raises(TransicaoInvalida):
            pedido.marcar_pronto()

    def test_nao_da_para_entregar_antes_de_confirmar(self, pedido: Pedido):
        with pytest.raises(TransicaoInvalida):
            pedido.entregar()


class TestConfirmacao:
    def test_confirmar_muda_para_em_producao(self, pedido: Pedido):
        pedido.confirmar()
        assert isinstance(pedido.estado, EmProducao)

    def test_confirmar_reserva_os_insumos(self, pedido: Pedido, farinha: Ingrediente):
        pedido.confirmar()
        assert farinha.estoque == Decimal(4500)  # uma receita inteira

    def test_encomenda_vazia_nao_confirma(self):
        with pytest.raises(PedidoVazio):
            Pedido(1, "Bia").confirmar()

    def test_sem_estoque_nao_confirma(self, cookie: DoceDeReceita):
        pedido = Pedido(1, "Bia")
        pedido.adicionar_item(cookie, 500)
        with pytest.raises(EstoqueInsuficiente):
            pedido.confirmar()

    def test_confirmacao_recusada_deixa_a_encomenda_nova(self, cookie: DoceDeReceita):
        """Reserva primeiro, troca o estado depois: se a reserva falha, a
        encomenda nao fica num estado intermediario invalido."""
        pedido = Pedido(1, "Bia")
        pedido.adicionar_item(cookie, 500)
        with pytest.raises(EstoqueInsuficiente):
            pedido.confirmar()
        assert isinstance(pedido.estado, Novo)

    def test_confirmacao_recusada_nao_consome_estoque(
        self, cookie: DoceDeReceita, farinha: Ingrediente
    ):
        pedido = Pedido(1, "Bia")
        pedido.adicionar_item(cookie, 500)
        with pytest.raises(EstoqueInsuficiente):
            pedido.confirmar()
        assert farinha.estoque == Decimal(5000)


class TestEmProducao:
    @pytest.fixture
    def em_producao(self, pedido: Pedido) -> Pedido:
        pedido.confirmar()
        return pedido

    def test_recusa_item_novo(self, em_producao: Pedido, cookie: DoceDeReceita):
        """A massa ja esta na batedeira: nao da para somar itens."""
        with pytest.raises(TransicaoInvalida):
            em_producao.adicionar_item(cookie, 1)

    def test_recusa_mudar_desconto(self, em_producao: Pedido):
        with pytest.raises(TransicaoInvalida):
            em_producao.aplicar_estrategia(DescontoPercentual("0.50"))

    def test_recusa_segunda_confirmacao(self, em_producao: Pedido):
        with pytest.raises(TransicaoInvalida):
            em_producao.confirmar()

    def test_recusa_entrega_direta(self, em_producao: Pedido):
        """Nao da para entregar o que ainda nao esta pronto."""
        with pytest.raises(TransicaoInvalida):
            em_producao.entregar()

    def test_marcar_pronto_avanca(self, em_producao: Pedido):
        em_producao.marcar_pronto()
        assert isinstance(em_producao.estado, Pronto)

    def test_insumos_estao_reservados(self, em_producao: Pedido):
        assert em_producao.estado.insumos_estornaveis() is True

    def test_nao_e_mais_editavel(self, em_producao: Pedido):
        assert em_producao.estado.editavel() is False


class TestPronto:
    @pytest.fixture
    def pronto(self, pedido: Pedido) -> Pedido:
        pedido.confirmar()
        pedido.marcar_pronto()
        return pedido

    def test_entregar_avanca(self, pronto: Pedido):
        pronto.entregar()
        assert isinstance(pronto.estado, Entregue)

    def test_recusa_voltar_para_producao(self, pronto: Pedido):
        with pytest.raises(TransicaoInvalida):
            pronto.marcar_pronto()

    def test_aceita_cancelamento(self, pronto: Pedido, farinha: Ingrediente):
        pronto.cancelar()
        assert isinstance(pronto.estado, Cancelado)
        assert farinha.estoque == Decimal(5000)


class TestEntregue:
    @pytest.fixture
    def entregue(self, pedido: Pedido) -> Pedido:
        pedido.confirmar()
        pedido.marcar_pronto()
        pedido.entregar()
        return pedido

    def test_e_estado_final(self, entregue: Pedido):
        assert entregue.estado.final() is True

    def test_recusa_cancelamento(self, entregue: Pedido):
        """Os cookies foram comidos: nao existe devolver farinha ao estoque."""
        with pytest.raises(TransicaoInvalida):
            entregue.cancelar()

    def test_cancelamento_recusado_nao_infla_o_estoque(
        self, entregue: Pedido, farinha: Ingrediente
    ):
        with pytest.raises(TransicaoInvalida):
            entregue.cancelar()
        assert farinha.estoque == Decimal(4500)

    def test_recusa_todas_as_outras_operacoes(self, entregue: Pedido, cookie: DoceDeReceita):
        for chamada in (
            lambda: entregue.adicionar_item(cookie, 1),
            entregue.confirmar,
            entregue.marcar_pronto,
            entregue.entregar,
        ):
            with pytest.raises(TransicaoInvalida):
                chamada()


class TestCancelamento:
    def test_cancelar_nova_nao_estorna_nada(self, pedido: Pedido, farinha: Ingrediente):
        pedido.cancelar()
        assert farinha.estoque == Decimal(5000)

    def test_cancelar_em_producao_devolve_o_estoque(
        self, pedido: Pedido, farinha: Ingrediente, chocolate: Ingrediente
    ):
        pedido.confirmar()
        assert farinha.estoque == Decimal(4500)
        pedido.cancelar()
        assert farinha.estoque == Decimal(5000)
        assert chocolate.estoque == Decimal(1000)

    def test_cancelar_duas_vezes_e_recusado(self, pedido: Pedido):
        pedido.confirmar()
        pedido.cancelar()
        with pytest.raises(TransicaoInvalida):
            pedido.cancelar()

    def test_segundo_cancelamento_nao_estorna_de_novo(
        self, pedido: Pedido, farinha: Ingrediente
    ):
        """Sem a recusa, o estoque mostraria mais farinha do que existe."""
        pedido.confirmar()
        pedido.cancelar()
        with pytest.raises(TransicaoInvalida):
            pedido.cancelar()
        assert farinha.estoque == Decimal(5000)

    def test_cancelada_e_estado_final(self, pedido: Pedido):
        pedido.cancelar()
        assert pedido.estado.final() is True


class TestContas:
    def test_subtotal(self, pedido: Pedido):
        assert pedido.subtotal() == Decimal("52.00")

    def test_custo_total(self, pedido: Pedido):
        assert pedido.custo_total() == Decimal("18.00")

    def test_quantidade_total(self, pedido: Pedido):
        assert pedido.quantidade_total() == Decimal(12)

    def test_total_com_desconto(self, pedido: Pedido):
        pedido.aplicar_estrategia(DescontoPercentual("0.10"))
        assert pedido.total() == Decimal("46.80")

    def test_lucro_e_total_menos_custo(self, pedido: Pedido):
        pedido.aplicar_estrategia(DescontoPercentual("0.10"))
        assert pedido.lucro() == Decimal("28.80")

    def test_margem_percentual(self, pedido: Pedido):
        assert pedido.margem_percentual() == Decimal("65.38")  # 34 / 52

    def test_custo_congelado_no_momento_do_pedido(
        self, pedido: Pedido, chocolate: Ingrediente
    ):
        """Se o chocolate subir amanha, o lucro desta encomenda nao muda."""
        registrado = pedido.custo_total()
        chocolate.custo_por_unidade = Decimal("0.40")
        assert pedido.custo_total() == registrado

    def test_encomenda_pode_dar_prejuizo(self, receita: Receita):
        barato = DoceDeReceita("Cookie promocional", "1.00", receita)
        pedido = Pedido(1, "Bia")
        pedido.adicionar_item(barato, 10)
        assert pedido.no_prejuizo() is True

    def test_itens_devolvidos_como_tupla(self, pedido: Pedido):
        """Impede driblar o estado inserindo item direto na lista."""
        assert isinstance(pedido.itens, tuple)
