"""Os quatro pilares da POO.

ENCAPSULAMENTO -> TestEstoqueEncapsulado, TestItemReceitaImutavel
ABSTRACAO      -> TestCustoDaReceita, TestClasseAbstrata
HERANCA        -> TestMargemHerdada, TestHierarquiaDeErros
POLIMORFISMO   -> TestPolimorfismo
"""

from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from doceria import (
    DoceDeReceita,
    DoceRevenda,
    Ingrediente,
    Produto,
    Receita,
)
from doceria.erros import (
    ErroDeDominio,
    EstoqueInsuficiente,
    QuantidadeInvalida,
    UnidadeIncompativel,
)

# =====================================================================
# ENCAPSULAMENTO
# =====================================================================


class TestEstoqueEncapsulado:
    def test_estoque_nao_tem_setter(self, farinha: Ingrediente):
        """Ninguem escreve no estoque direto: so baixar() e repor()."""
        with pytest.raises(AttributeError):
            farinha.estoque = Decimal(999)  # type: ignore[misc]

    def test_baixar_reduz_o_estoque(self, farinha: Ingrediente):
        farinha.baixar(500)
        assert farinha.estoque == Decimal(4500)

    def test_repor_aumenta_o_estoque(self, farinha: Ingrediente):
        farinha.repor(1000)
        assert farinha.estoque == Decimal(6000)

    def test_baixar_mais_que_o_estoque_e_recusado(self, farinha: Ingrediente):
        """Estoque negativo de farinha nao existe no mundo real."""
        with pytest.raises(EstoqueInsuficiente):
            farinha.baixar(6000)

    def test_estoque_intacto_depois_de_uma_baixa_recusada(self, farinha: Ingrediente):
        with pytest.raises(EstoqueInsuficiente):
            farinha.baixar(6000)
        assert farinha.estoque == Decimal(5000)

    def test_baixar_zero_e_recusado(self, farinha: Ingrediente):
        with pytest.raises(QuantidadeInvalida):
            farinha.baixar(0)

    def test_baixar_negativo_e_recusado(self, farinha: Ingrediente):
        """Sem isto, baixar(-500) seria uma forma de repor sem registro."""
        with pytest.raises(QuantidadeInvalida):
            farinha.baixar(-500)

    def test_custo_calculado_a_partir_da_embalagem(self, farinha: Ingrediente):
        assert farinha.custo_por_unidade == Decimal("0.004")

    def test_custo_de_uma_quantidade(self, farinha: Ingrediente):
        assert farinha.custo_de(500) == Decimal("2.000")

    def test_embalagem_zerada_e_recusada(self):
        with pytest.raises(QuantidadeInvalida):
            Ingrediente.comprado_em_embalagem("Farinha", "g", "20.00", 0)


class TestItemReceitaImutavel:
    def test_item_nao_pode_ser_alterado(self, receita: Receita):
        item = receita.itens[0]
        with pytest.raises(FrozenInstanceError):
            item.quantidade = Decimal(999)  # type: ignore[misc]

    def test_itens_devolvidos_como_tupla(self, receita: Receita):
        assert isinstance(receita.itens, tuple)


# =====================================================================
# ABSTRACAO
# =====================================================================


class TestCustoDaReceita:
    def test_custo_total_soma_os_itens(self, receita: Receita):
        assert receita.custo_total() == Decimal("12.000")

    def test_custo_por_unidade_divide_pelo_rendimento(self, receita: Receita):
        assert receita.custo_por_unidade() == Decimal("1.2")

    def test_custo_acompanha_o_preco_do_ingrediente(
        self, receita: Receita, chocolate: Ingrediente
    ):
        """O custo e calculado na hora, nunca copiado.

        Nao existe campo guardado para ficar desatualizado, logo nao
        existe nada para sincronizar.
        """
        chocolate.custo_por_unidade = Decimal("0.08")
        assert receita.custo_por_unidade() == Decimal("2.2")

    def test_rendimento_zero_e_recusado(self):
        with pytest.raises(QuantidadeInvalida):
            Receita("Impossivel", rendimento=0)

    def test_unidade_diferente_da_do_ingrediente_e_recusada(self, farinha: Ingrediente):
        """Informar 2 "kg" quando o ingrediente esta em "g" daria custo
        mil vezes menor, e o erro nao apareceria em lugar nenhum."""
        with pytest.raises(UnidadeIncompativel):
            Receita("Teste", rendimento=1).adicionar(farinha, 2, "kg")

    def test_quantidade_zero_na_receita_e_recusada(self, farinha: Ingrediente):
        with pytest.raises(QuantidadeInvalida):
            Receita("Teste", rendimento=1).adicionar(farinha, 0, "g")


class TestComposicao:
    def test_ordenada_pelo_peso_no_custo(self, receita: Receita):
        assert [nome for nome, _, _ in receita.composicao()] == ["Chocolate", "Farinha"]

    def test_percentuais_somam_cem(self, receita: Receita):
        total = sum(p for _, _, p in receita.composicao())
        assert round(total, 2) == Decimal("100.00")

    def test_percentual_do_item_mais_caro(self, receita: Receita):
        _nome, _custo, percentual = receita.composicao()[0]
        assert round(percentual, 2) == Decimal("83.33")

    def test_receita_vazia_nao_divide_por_zero(self):
        assert Receita("Vazia", rendimento=1).composicao() == []


class TestConsumo:
    def test_consumir_um_lote_baixa_a_receita_inteira(
        self, receita: Receita, farinha: Ingrediente, chocolate: Ingrediente
    ):
        receita.consumir(1)
        assert farinha.estoque == Decimal(4500)
        assert chocolate.estoque == Decimal(750)

    def test_consumir_meio_lote_baixa_metade(self, receita: Receita, farinha: Ingrediente):
        receita.consumir("0.5")
        assert farinha.estoque == Decimal(4750)

    def test_devolver_estorna(self, receita: Receita, farinha: Ingrediente):
        receita.consumir(1)
        receita.devolver(1)
        assert farinha.estoque == Decimal(5000)

    def test_consumo_sem_estoque_e_recusado(self, receita: Receita):
        with pytest.raises(EstoqueInsuficiente):
            receita.consumir(100)

    def test_consumo_recusado_nao_baixa_nenhum_ingrediente(
        self, receita: Receita, farinha: Ingrediente, chocolate: Ingrediente
    ):
        """Valida tudo antes de alterar: o estoque nao fica meio consumido.

        Aqui a farinha daria conta (5000 g para 2500 g pedidos) mas o
        chocolate nao (1000 g para 1250 g). Sem a validacao previa, a
        farinha seria baixada e so depois a excecao apareceria.
        """
        with pytest.raises(EstoqueInsuficiente):
            receita.consumir(5)
        assert farinha.estoque == Decimal(5000)
        assert chocolate.estoque == Decimal(1000)


class TestClasseAbstrata:
    def test_produto_nao_pode_ser_instanciado(self):
        with pytest.raises(TypeError):
            Produto("Generico", "10.00")  # type: ignore[abstract]

    def test_subclasse_sem_custo_unitario_tambem_e_recusada(self):
        class Incompleto(Produto):
            def reservar_insumos(self, unidades):
                return None

            def devolver_insumos(self, unidades):
                return None

        with pytest.raises(TypeError):
            Incompleto("Incompleto", "10.00")  # type: ignore[abstract]


# =====================================================================
# HERANCA
# =====================================================================


class TestMargemHerdada:
    """margem_valor, margem_percentual e no_prejuizo sao escritas uma vez."""

    def test_margem_do_doce_de_receita(self, cookie: DoceDeReceita):
        assert cookie.custo_unitario() == Decimal("1.2")
        assert cookie.margem_valor() == Decimal("2.8")
        assert cookie.margem_percentual() == Decimal("70.00")

    def test_margem_do_doce_de_revenda(self, refrigerante: DoceRevenda):
        assert refrigerante.custo_unitario() == Decimal("3.00")
        assert refrigerante.margem_percentual() == Decimal("50.00")

    def test_preco_abaixo_do_custo_acusa_prejuizo(self, receita: Receita):
        barato = DoceDeReceita("Cookie promocional", "1.00", receita)
        assert barato.no_prejuizo() is True

    def test_preco_zero_nao_divide_por_zero(self, receita: Receita):
        brinde = DoceDeReceita("Cookie brinde", "0.00", receita)
        assert brinde.margem_percentual() == Decimal(0)


class TestHierarquiaDeErros:
    def test_toda_excecao_do_dominio_desce_de_erro_de_dominio(self):
        for erro in (EstoqueInsuficiente, UnidadeIncompativel, QuantidadeInvalida):
            assert issubclass(erro, ErroDeDominio)

    def test_capturar_a_base_pega_as_especificas(self, farinha: Ingrediente):
        """E o que permite a camada de fora tratar tudo de uma vez."""
        with pytest.raises(ErroDeDominio):
            farinha.baixar(99999)


# =====================================================================
# POLIMORFISMO
# =====================================================================


class TestPolimorfismo:
    def test_o_mesmo_laco_funciona_para_os_dois_tipos(
        self, cookie: DoceDeReceita, refrigerante: DoceRevenda
    ):
        """Sem isinstance, sem if: duas classes, a mesma interface."""
        catalogo: list[Produto] = [cookie, refrigerante]
        for produto in catalogo:
            assert produto.custo_unitario() > 0
            assert isinstance(produto.margem_percentual(), Decimal)
            assert isinstance(str(produto), str)

    def test_cada_tipo_calcula_o_custo_de_um_jeito(
        self, cookie: DoceDeReceita, refrigerante: DoceRevenda
    ):
        assert cookie.custo_unitario() == cookie.receita.custo_por_unidade()
        assert refrigerante.custo_unitario() == refrigerante.custo_compra

    def test_receita_reserva_insumos_proporcionalmente(
        self, cookie: DoceDeReceita, farinha: Ingrediente
    ):
        """5 cookies de uma receita que rende 10 = meia receita."""
        cookie.reservar_insumos(Decimal(5))
        assert farinha.estoque == Decimal(4750)

    def test_revenda_nao_mexe_em_insumo(self, refrigerante: DoceRevenda, farinha: Ingrediente):
        refrigerante.reservar_insumos(Decimal(10))
        assert farinha.estoque == Decimal(5000)
