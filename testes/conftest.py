"""Objetos reutilizados pelos testes.

Numeros escolhidos para dar resultados redondos, para que uma falha
aponte erro de regra e nao arredondamento:

    farinha       R$ 20,00 / 5000 g = R$ 0,004 por grama, estoque 5000 g
    chocolate     R$ 40,00 / 1000 g = R$ 0,040 por grama, estoque 1000 g
    receita       500 g de farinha (R$ 2,00) + 250 g de chocolate (R$ 10,00)
                  custo R$ 12,00, rende 10 -> R$ 1,20 por cookie
    cookie        vendido a R$ 4,00 -> margem de 70%
    refrigerante  comprado a R$ 3,00, vendido a R$ 6,00 -> margem de 50%
"""

import pytest

from doceria import (
    DoceDeReceita,
    DoceRevenda,
    Ingrediente,
    Receita,
)


@pytest.fixture
def farinha() -> Ingrediente:
    return Ingrediente.comprado_em_embalagem("Farinha", "g", "20.00", 5000)


@pytest.fixture
def chocolate() -> Ingrediente:
    return Ingrediente.comprado_em_embalagem("Chocolate", "g", "40.00", 1000)


@pytest.fixture
def receita(farinha: Ingrediente, chocolate: Ingrediente) -> Receita:
    return (
        Receita("Cookie", rendimento=10)
        .adicionar(farinha, 500, "g")
        .adicionar(chocolate, 250, "g")
    )


@pytest.fixture
def cookie(receita: Receita) -> DoceDeReceita:
    return DoceDeReceita("Cookie tradicional", "4.00", receita)


@pytest.fixture
def refrigerante() -> DoceRevenda:
    return DoceRevenda("Refrigerante lata", "6.00", custo_compra="3.00")
