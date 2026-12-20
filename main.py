import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup, Comment
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.metrics import classification_report, confusion_matrix

BASE = Path(__file__).resolve().parent
QUERIES = ['déficit fiscal e endividamento do governo', 'queda da atividade industrial', 'valorização do dólar e impacto nas exportações', 'aumento dos preços dos alimentos']


def limpar(texto):
    soup = BeautifulSoup(texto, 'html.parser')
    for tag in soup.select('script, style, .rodape, .data-publicacao'):
        tag.decompose()
    for comentario in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comentario.extract()
    for tag in soup.find_all('br'):
        tag.replace_with('\n')
    for tag in soup.find_all(['p', 'div']):
        tag.insert_before('\n')
        tag.insert_after('\n')
    linhas = soup.get_text().splitlines()
    limpas = []
    for linha in linhas:
        linha = re.sub(r'\s+', ' ', linha).strip()
        if not linha or re.match(r'^(Por Redação\s*\||Publicado em:|Atualizado em |Leia também:|Fonte:|\[?\d{2}/\d{2}/\d{4}(?:\s|\]|$))', linha, re.I):
            continue
        limpas.append(linha)
    return ' '.join(limpas)


def preparar():
    dados = json.loads((BASE / 'dados/noticias_brutas.json').read_text(encoding='utf-8'))
    unicos = {}
    for noticia in dados:
        item = dict(noticia)
        item['texto'] = limpar(item['texto'])
        if not item['texto']:
            raise ValueError(f"Texto vazio: {item['id']}")
        chave = (item['titulo'].casefold(), item['texto'].casefold())
        if chave in unicos:
            anterior = unicos[chave]
            if item['categoria'] != anterior['categoria']:
                raise ValueError('Duplicata com categorias diferentes')
            print('Duplicata removida:', item['id'], 'de', anterior['id'])
            continue
        unicos[chave] = item
    dados = list(unicos.values())
    (BASE / 'dados/noticias_limpas.json').write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Distribuição após limpeza:', Counter(i['categoria'] for i in dados))
    return dados


def classificar(dados):
    rotuladas = [i for i in dados if i['categoria'] is not None]
    faltantes = [i for i in dados if i['categoria'] is None]
    x = [i['texto'] for i in rotuladas]
    y = [i['categoria'] for i in rotuladas]
    modelo = make_pipeline(TfidfVectorizer(sublinear_tf=True), LogisticRegression(max_iter=1000, random_state=42))
    # O TF-IDF é ajustado dentro de cada divisão para evitar vazamento.
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    previsto = cross_val_predict(modelo, x, y, cv=cv)
    classes = sorted(set(y))
    relatorio = classification_report(y, previsto, labels=classes, digits=3, zero_division=0)
    erros = [f"{i['id']} | {i['titulo']} | real: {real} | previsto: {pred}" for i, real, pred in zip(rotuladas, y, previsto) if real != pred]
    resultado = relatorio + '\nOrdem da matriz: ' + str(classes) + '\n' + str(confusion_matrix(y, previsto, labels=classes)) + '\n\nErros:\n' + '\n'.join(erros)
    print(resultado)
    (BASE / 'avaliacao.txt').write_text(resultado, encoding='utf-8')
    modelo.fit(x, y)
    previsoes = modelo.predict([i['texto'] for i in faltantes])
    probabilidades = modelo.predict_proba([i['texto'] for i in faltantes]).max(axis=1)
    with (BASE / 'previsoes.csv').open('w', encoding='utf-8', newline='') as arquivo:
        writer = csv.writer(arquivo)
        writer.writerow(['id', 'categoria_prevista'])
        for i, pred, prob in zip(faltantes, previsoes, probabilidades):
            writer.writerow([i['id'], pred])
            print(i['id'], pred, round(prob, 3))


def buscar(dados, queries):
    from sentence_transformers import SentenceTransformer
    modelo = SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', device='cpu', revision='8d6b950845285729817bf8e1af1861502c2fed0c')
    textos = [i['titulo'] + '. ' + i['texto'] for i in dados]
    vetores = modelo.encode(textos, normalize_embeddings=True)
    consultas = modelo.encode(queries, normalize_embeddings=True)
    linhas = []
    resultados = []
    for query, vetor in zip(queries, consultas):
        scores = vetores @ vetor
        linhas.append(f'Consulta: {query}')
        artigos = []
        for pos in scores.argsort()[::-1][:3]:
            noticia = dados[pos]
            linhas.append(f"{noticia['id']} | {scores[pos]:.4f} | {noticia['titulo']}")
            artigos.append({'id': noticia['id'], 'titulo': noticia['titulo'], 'score': float(scores[pos])})
        resultados.append({'consulta': query, 'artigos': artigos})
        linhas.append('')
    saida = '\n'.join(linhas)
    print(saida)
    (BASE / 'resultados_busca.txt').write_text(saida, encoding='utf-8')
    (BASE / 'resultados_busca.json').write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding='utf-8')
    if queries == QUERIES:
        from relatorio import atualizar_readme
        atualizar_readme(resultados)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--sem-busca', action='store_true')
    parser.add_argument('--query', action='append')
    args = parser.parse_args()
    dados = preparar()
    classificar(dados)
    if not args.sem_busca:
        buscar(dados, args.query or QUERIES)
