from pathlib import Path

# Referência qualitativa definida pela leitura das notícias, antes da busca.
# Os IDs servem apenas para comentar a saída, nunca para calcular os scores.
referencias = [
    ({1, 27, 39, 40, 60}, {5, 17, 21, 25, 54, 57},
     'As notícias 1 e 60 tratam da dívida; 39 e 40 tratam do déficit. A notícia 50 fala de déficit externo, não fiscal.'),
    ({48}, {38, 63},
     'A notícia 48 descreve queda da produção. As notícias 19 e 59 falam de alta de indicadores industriais, e não de queda. A 63 aborda emprego industrial, não produção.'),
    ({6, 22, 18, 24, 45}, {7, 38, 47, 61},
     'O corpus aborda câmbio e exportações em notícias distintas. As notícias 6 e 22 descrevem valorização do dólar; 18, 24 e 45 tratam de exportações, mas não estabelecem que o dólar causou seu desempenho. A 47 tem apenas uma palavra.'),
    ({51}, {15, 42, 56},
     'A notícia 51 trata da alta de alimentos. As notícias 15, 42 e 56 descrevem redução ou alívio dos preços, portanto são relacionadas ao tema, mas têm direção diferente.'),
]


def atualizar_readme(resultados):
    linhas = []
    for resultado, (diretos, relacionados, observacao) in zip(resultados, referencias):
        linhas.append('**' + resultado['consulta'] + '**')
        linhas.append('')
        linhas.append('| ID | Score | Título |')
        linhas.append('|---|---:|---|')
        for artigo in resultado['artigos']:
            linhas.append(f"| {artigo['id']} | {artigo['score']:.4f} | {artigo['titulo']} |")
        ids = {a['id'] for a in resultado['artigos']}
        n_diretos = len(ids & diretos)
        n_relacionados = len(ids & relacionados)
        linhas.append('')
        linhas.append(f'Pela referência de leitura, {n_diretos} dos três resultados abordam diretamente pelo menos um dos aspectos da consulta e {n_relacionados} são relacionados de forma indireta ou parcial. ' + observacao)
        if not n_diretos:
            linhas.append('Nenhum dos exemplos de relevância direta foi recuperado entre os três primeiros; esse resultado merece revisão.')
        if len(ids - diretos - relacionados):
            linhas.append('Os demais resultados não estavam na referência inicial de relevância e precisam de revisão qualitativa.')
        linhas.append('')
    linhas.append('Essa referência é uma checagem qualitativa pequena, não um gabarito oficial nem uma avaliação abrangente da busca.')
    caminho = Path(__file__).resolve().parent / 'README.md'
    texto = caminho.read_text(encoding='utf-8')
    inicio = '<!-- BUSCA_INICIO -->'
    fim = '<!-- BUSCA_FIM -->'
    antes, resto = texto.split(inicio, 1)
    _, depois = resto.split(fim, 1)
    caminho.write_text(antes + inicio + '\n\n' + '\n'.join(linhas) + '\n\n' + fim + depois, encoding='utf-8')
