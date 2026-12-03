"""PADRAO FACTORY: criacao dos produtos."""

from decimal import Decimal

import pytest

from doceria import (
    DoceDeReceita,
    DoceRevenda,
    Produto,
    ProdutoFactory,
    Receita,
)
from doceria.erros import DadosDoProdutoIncompletos, TipoDeProdutoDesconhecido


class TestCriacao:
    def test_cria_doce_de_receita(self, receita: Receita):
        produto = ProdutoFactory.criar("receita", "Cookie", "4.00", receita=receita)
        assert isinstance(produto, DoceDeReceita)
        assert produto.custo_unitario() == Decimal("1.2")

    def test_cria_doce_de_revenda(self):
        produto = ProdutoFactory.criar("revenda", "Refrigerante", "6.00", custo_compra="3.00")
        assert isinstance(produto, DoceRevenda)
        assert produto.custo_unitario() == Decimal("3.00")

    def test_ignora_maiusculas_e_espacos(self, receita: Receita):
        produto = ProdutoFactory.criar("  RECEITA ", "Cookie", "4.00", receita=receita)
        assert isinstance(produto, DoceDeReceita)

    def test_quem_chama_nao_precisa_conhecer_as_subclasses(self, receita: Receita):
        """O retorno e tratado como Produto, nao como a classe concreta."""
        produto: Produto = ProdutoFactory.criar("receita", "Cookie", "4.00", receita=receita)
        assert produto.margem_percentual() == Decimal("70.00")

    def test_tipos_disponiveis(self):
        assert ProdutoFactory.tipos_disponiveis() == ["receita", "revenda"]


class TestValidacao:
    def test_tipo_desconhecido_e_recusado(self):
        with pytest.raises(TipoDeProdutoDesconhecido):
            ProdutoFactory.criar("bolo", "Bolo", "50.00")

    def test_a_mensagem_de_erro_lista_os_tipos_validos(self):
        with pytest.raises(TipoDeProdutoDesconhecido, match="receita"):
            ProdutoFactory.criar("inexistente", "X", "1.00")

    def test_receita_sem_a_receita_e_recusada(self):
        """Sem a validacao, o erro viria como TypeError do construtor,
        com mensagem que nao ajuda quem esta cadastrando."""
        with pytest.raises(DadosDoProdutoIncompletos, match="receita"):
            ProdutoFactory.criar("receita", "Cookie", "4.00")

    def test_revenda_sem_custo_de_compra_e_recusada(self):
        with pytest.raises(DadosDoProdutoIncompletos, match="custo_compra"):
            ProdutoFactory.criar("revenda", "Refrigerante", "6.00")


class TestExtensibilidade:
    """Aberto para extensao, fechado para modificacao."""

    def test_tipo_novo_sem_alterar_nenhuma_classe_existente(self):
        class DoceDoado(Produto):
            """Doce dado de brinde: custo contabilizado, preco zero."""

            def __init__(self, nome, preco_venda, custo_producao):
                super().__init__(nome, preco_venda)
                self.custo_producao = Decimal(str(custo_producao))

            def custo_unitario(self) -> Decimal:
                return self.custo_producao

            def reservar_insumos(self, unidades):
                return None

            def devolver_insumos(self, unidades):
                return None

        ProdutoFactory.registrar_tipo("doacao", DoceDoado, "custo_producao")
        try:
            produto = ProdutoFactory.criar("doacao", "Cookie brinde", "0.00", custo_producao="1.20")
            assert isinstance(produto, DoceDoado)
            assert produto.margem_percentual() == Decimal(0)
            assert "doacao" in ProdutoFactory.tipos_disponiveis()
        finally:
            ProdutoFactory._tipos.pop("doacao", None)
            ProdutoFactory._obrigatorios.pop("doacao", None)

    def test_registrar_classe_que_nao_e_produto_e_recusado(self):
        class NaoEProduto:
            pass

        with pytest.raises(TipoDeProdutoDesconhecido):
            ProdutoFactory.registrar_tipo("invalido", NaoEProduto)  # type: ignore[arg-type]

    def test_todos_os_tipos_registrados_produzem_produtos(self, receita: Receita):
        extras = {"receita": {"receita": receita}, "revenda": {"custo_compra": "1.00"}}
        for chave in ProdutoFactory.tipos_disponiveis():
            produto = ProdutoFactory.criar(chave, "Teste", "5.00", **extras[chave])
            assert isinstance(produto, Produto)
