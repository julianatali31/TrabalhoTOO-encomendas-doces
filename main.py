"""Demonstracao do sistema de encomendas. Roda sem banco de dados.

    python main.py

Os ingredientes, precos de compra e a receita do Cookie Tradicional sao
reais, da confeitaria que originou o tema. Nenhum numero aqui e inventado.

Cada secao demonstra um pilar da POO ou um padrao de projeto, na mesma
ordem do README.
"""

from decimal import Decimal

from doceria import (
    CupomValorFixo,
    DescontoPercentual,
    DescontoPorQuantidade,
    ErroDeDominio,
    Ingrediente,
    Pedido,
    Produto,
    ProdutoFactory,
    Receita,
    SemDesconto,
)


def titulo(texto: str) -> None:
    print(f"\n{'=' * 70}\n{texto}\n{'=' * 70}")


def subtitulo(texto: str) -> None:
    print(f"\n--- {texto} ---")


def montar_estoque() -> dict[str, Ingrediente]:
    """Cadastra os ingredientes a partir de como foram comprados.

    Nenhuma linha informa custo por grama: todas informam o preco da
    embalagem. Converter e responsabilidade do ingrediente.
    """
    compras = [
        ("Manteiga", "g", "37.29", 1000),
        ("Ovos", "un", "20.00", 30),
        ("Acucar refinado", "g", "20.00", 5000),
        ("Acucar mascavo", "g", "10.98", 1000),
        ("Farinha de trigo", "g", "20.00", 5000),
        ("Amido de milho", "g", "9.00", 1000),
        ("Bicarbonato", "g", "5.50", 250),
        ("Fermento quimico", "g", "12.50", 250),
        ("Essencia de baunilha", "ml", "11.00", 30),
        ("Chocolate ao leite", "g", "39.49", 1000),
    ]
    return {
        nome: Ingrediente.comprado_em_embalagem(nome, unidade, preco, tamanho)
        for nome, unidade, preco, tamanho in compras
    }


def montar_receita(estoque: dict[str, Ingrediente]) -> Receita:
    """Cookie Tradicional: a receita real, rende 15 cookies."""
    receita = Receita("Cookie Tradicional", rendimento=15)
    composicao = [
        ("Manteiga", 240, "g"),
        ("Ovos", 2, "un"),
        ("Acucar refinado", 200, "g"),
        ("Acucar mascavo", 160, "g"),
        ("Farinha de trigo", 530, "g"),
        ("Amido de milho", 60, "g"),
        ("Bicarbonato", 6, "g"),
        ("Fermento quimico", 10, "g"),
        ("Essencia de baunilha", "0.6", "ml"),
        ("Chocolate ao leite", 300, "g"),
    ]
    for nome, quantidade, unidade in composicao:
        receita.adicionar(estoque[nome], quantidade, unidade)
    return receita


def demo_encapsulamento(estoque: dict[str, Ingrediente]) -> None:
    titulo("ENCAPSULAMENTO: o estoque so muda por um caminho")

    farinha = estoque["Farinha de trigo"]
    print("Comprei R$ 20,00 no pacote de 5000 g.")
    print(f"O ingrediente calculou sozinho: R$ {farinha.custo_por_unidade:.6f} por grama")
    print(f"Estoque inicial: {farinha.estoque:g} g")

    subtitulo("Tentando escrever no estoque direto")
    try:
        farinha.estoque = Decimal(99999)  # type: ignore[misc]
    except AttributeError as e:
        print(f"Recusado: {e}")

    subtitulo("O caminho correto: baixar() e repor()")
    farinha.baixar(530)
    print(f"Depois de baixar 530 g: {farinha.estoque:g} g")
    farinha.repor(2000)
    print(f"Depois de repor 2000 g:  {farinha.estoque:g} g")

    subtitulo("As validacoes que o metodo garante")
    for descricao, chamada in [
        ("baixar mais que o estoque", lambda: farinha.baixar(99999)),
        ("baixar quantidade negativa", lambda: farinha.baixar(-500)),
        ("baixar zero", lambda: farinha.baixar(0)),
    ]:
        try:
            chamada()
        except ErroDeDominio as e:
            print(f"  {descricao:<28} -> {e}")


def demo_abstracao(receita: Receita) -> None:
    titulo("ABSTRACAO: a receita sabe o proprio custo")

    print(receita)
    subtitulo("Ficha tecnica, ordenada pelo peso no custo")
    for nome, custo, percentual in receita.composicao():
        barra = "#" * int(percentual / 2)
        print(f"  {nome:<22} R$ {custo:>6.2f}  {percentual:>5.1f}%  {barra}")
    print(f"\n  {'TOTAL':<22} R$ {receita.custo_total():>6.2f}")
    print(f"  Custo por cookie: R$ {receita.custo_por_unidade():.4f}")
    print("\nQuem chama nao soma nada: so pergunta o custo e recebe o numero.")

    subtitulo("A validacao de unidade")
    print("Informar 2 (querendo dizer 2 kg) num ingrediente medido em g")
    print("daria custo mil vezes menor, e a margem sairia otima por engano.")
    try:
        Receita("Teste", rendimento=1).adicionar(receita.itens[0].ingrediente, 2, "kg")
    except ErroDeDominio as e:
        print(f"Recusado: {e}")


def demo_factory(receita: Receita) -> tuple[Produto, Produto]:
    titulo("PADRAO FACTORY: criacao dos produtos")

    print(f"Tipos registrados: {', '.join(ProdutoFactory.tipos_disponiveis())}\n")

    cookie = ProdutoFactory.criar("receita", "Cookie Tradicional", "5.00", receita=receita)
    refrigerante = ProdutoFactory.criar(
        "revenda", "Refrigerante lata", "6.00", custo_compra="3.20"
    )

    print("Quem chama passa o tipo como texto e recebe um Produto pronto,")
    print("sem conhecer DoceDeReceita nem DoceRevenda:\n")
    print(f"  ProdutoFactory.criar('receita', ...) -> {type(cookie).__name__}")
    print(f"  ProdutoFactory.criar('revenda', ...) -> {type(refrigerante).__name__}")

    subtitulo("As validacoes da fabrica")
    for descricao, chamada in [
        ("tipo que nao existe", lambda: ProdutoFactory.criar("bolo", "Bolo", "50.00")),
        ("receita sem a receita", lambda: ProdutoFactory.criar("receita", "Cookie", "5.00")),
        ("revenda sem o custo", lambda: ProdutoFactory.criar("revenda", "Refri", "6.00")),
    ]:
        try:
            chamada()
        except ErroDeDominio as e:
            print(f"  {descricao:<24} -> {e}")

    return cookie, refrigerante


def demo_heranca_polimorfismo(cookie: Produto, refrigerante: Produto) -> None:
    titulo("HERANCA E POLIMORFISMO: dois tipos, uma chamada")

    catalogo: list[Produto] = [cookie, refrigerante]
    print("O mesmo laco percorre as duas classes:\n")
    for produto in catalogo:
        print(f"  {produto}")

    print("\nAs duas respondem custo_unitario() de jeitos diferentes:")
    print("  DoceDeReceita -> divide o custo da receita pelo rendimento")
    print("  DoceRevenda   -> devolve o preco de compra")
    print("\nE as duas herdam margem_valor() e margem_percentual() prontas,")
    print("escritas uma unica vez na classe Produto.")

    subtitulo("Produto abstrato nao pode ser instanciado")
    try:
        Produto("Doce genérico", "10.00")  # type: ignore[abstract]
    except TypeError as e:
        print(f"Recusado por Python: {e}")
    print("\nE por isso que nenhum produto consegue existir sem dizer de onde")
    print("vem o custo dele. A garantia e estrutural, nao depende de lembrar.")


def demo_strategy(cookie: Produto, refrigerante: Produto) -> None:
    titulo("PADRAO STRATEGY: formas de dar desconto")

    pedido = Pedido(numero=101, cliente="Bianca")
    pedido.adicionar_item(cookie, 12)
    pedido.adicionar_item(refrigerante, 2)

    print(f"Encomenda de {pedido.quantidade_total():g} itens, "
          f"subtotal R$ {pedido.subtotal():.2f}\n")

    estrategias = [
        SemDesconto(),
        DescontoPercentual("0.10"),
        DescontoPorQuantidade(12, "0.15"),
        DescontoPorQuantidade(24, "0.20"),
        CupomValorFixo("5.00"),
    ]
    for estrategia in estrategias:
        pedido.aplicar_estrategia(estrategia)
        print(f"  {estrategia!s:<30} desconto R$ {pedido.desconto():>6.2f}  "
              f"total R$ {pedido.total():>7.2f}")

    print("\nA ultima regra de 20% exige 24 unidades e a encomenda tem 14,")
    print("por isso nao desconta nada. A estrategia olha a quantidade;")
    print("o Pedido nao sabe disso e nem precisa saber.")

    subtitulo("O cupom nunca passa do subtotal")
    pequeno = Pedido(numero=102, cliente="Fred")
    pequeno.adicionar_item(refrigerante, 1)
    pequeno.aplicar_estrategia(CupomValorFixo("20.00"))
    print(f"  Subtotal R$ {pequeno.subtotal():.2f}, cupom de R$ 20,00 "
          f"-> desconto R$ {pequeno.desconto():.2f}, total R$ {pequeno.total():.2f}")


def demo_state(cookie: Produto, refrigerante: Produto, estoque: dict[str, Ingrediente]) -> None:
    titulo("PADRAO STATE: ciclo de vida da encomenda")

    farinha = estoque["Farinha de trigo"]
    pedido = Pedido(numero=103, cliente="Bianca")
    pedido.adicionar_item(cookie, 15)
    pedido.adicionar_item(refrigerante, 3)
    pedido.aplicar_estrategia(DescontoPorQuantidade(12, "0.15"))

    print(f"{pedido}")
    print("\n  itens:")
    for item in pedido.itens:
        print(f"    {item}")
    print(f"\n  subtotal R$ {pedido.subtotal():.2f}  "
          f"desconto R$ {pedido.desconto():.2f}  total R$ {pedido.total():.2f}")
    print(f"  custo R$ {pedido.custo_total():.2f}  "
          f"lucro R$ {pedido.lucro():.2f} ({pedido.margem_percentual():.2f}%)")

    estados = [
        ("confirmar", pedido.confirmar),
        ("marcar_pronto", pedido.marcar_pronto),
        ("entregar", pedido.entregar),
    ]

    subtitulo("Nova: aceita mudanca, nada reservado ainda")
    print(f"  editavel: {pedido.estado.editavel()}  |  "
          f"estorna se cancelar: {pedido.estado.insumos_estornaveis()}")
    print(f"  estoque de farinha: {farinha.estoque:g} g")

    for nome, transicao in estados:
        transicao()
        subtitulo(f"Depois de {nome}(): encomenda {pedido.estado}")
        print(f"  editavel: {pedido.estado.editavel()}  |  "
              f"estorna se cancelar: {pedido.estado.insumos_estornaveis()}  |  "
              f"final: {pedido.estado.final()}")
        print(f"  estoque de farinha: {farinha.estoque:g} g")

    subtitulo("Entregue recusa tudo, inclusive cancelar")
    for descricao, chamada in [
        ("adicionar item", lambda: pedido.adicionar_item(cookie, 1)),
        ("mudar desconto", lambda: pedido.aplicar_estrategia(SemDesconto())),
        ("confirmar de novo", pedido.confirmar),
        ("cancelar", pedido.cancelar),
    ]:
        try:
            chamada()
        except ErroDeDominio as e:
            print(f"  {descricao:<20} -> {e}")
    print("\n  Cancelar aqui devolveria ao estoque farinha que ja virou cookie")
    print("  e foi comido. O estoque passaria a mentir, e todo custo")
    print("  calculado depois disso sairia errado.")


def demo_cancelamento(cookie: Produto, estoque: dict[str, Ingrediente]) -> None:
    titulo("CANCELAMENTO: estorno e a protecao contra estorno duplo")

    farinha = estoque["Farinha de trigo"]
    pedido = Pedido(numero=104, cliente="Fred")
    pedido.adicionar_item(cookie, 15)

    print(f"Estoque de farinha antes:     {farinha.estoque:g} g")
    pedido.confirmar()
    print(f"Depois de confirmar:          {farinha.estoque:g} g")
    pedido.cancelar()
    print(f"Depois de cancelar (estorno): {farinha.estoque:g} g")

    subtitulo("Cancelar de novo")
    try:
        pedido.cancelar()
    except ErroDeDominio as e:
        print(f"  Recusado: {e}")
    print(f"  Estoque continua correto:    {farinha.estoque:g} g")
    print("\n  Sem essa recusa, o segundo cancelamento estornaria de novo e o")
    print("  sistema passaria a mostrar mais farinha do que existe na prateleira.")


def main() -> None:
    estoque = montar_estoque()
    receita = montar_receita(estoque)

    demo_encapsulamento(estoque)
    demo_abstracao(receita)
    cookie, refrigerante = demo_factory(receita)
    demo_heranca_polimorfismo(cookie, refrigerante)
    demo_strategy(cookie, refrigerante)
    demo_state(cookie, refrigerante, estoque)
    demo_cancelamento(cookie, estoque)

    print(f"\n{'=' * 70}")
    print("Fim da demonstracao. Nenhum banco de dados foi usado.")
    print(f"{'=' * 70}\n")


if __name__ == "__main__":
    main()
