# Busca semântica de notícias econômicas

Desafio técnico de Ciência de Dados — FGV IBRE. Os dados fornecidos são fictícios.

O projeto limpa as notícias, permite buscar artigos por similaridade e classifica os textos que ainda não têm categoria.

## Como executar

Python 3.11 recomendado. No terminal, dentro da pasta do projeto:

```bash
python -m venv .venv
```

No Windows (PowerShell):

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

No Linux ou macOS:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Na primeira execução é necessário ter internet para baixar o modelo público do Hugging Face. A inferência é feita localmente na CPU, sem API paga ou chave. Em Linux, pode-se instalar o PyTorch para CPU antes das demais dependências com `python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu` (dentro do ambiente virtual).

O programa gera `dados/noticias_limpas.json`, `previsoes.csv`, `avaliacao.txt` e os resultados da busca em TXT e JSON. A execução padrão também atualiza a seção de resultados de busca deste README. Para testar apenas a limpeza e a classificação, use `python main.py --sem-busca`. Para testar uma consulta diferente, use `python main.py --query "taxa de desemprego"` (com o ambiente ativado).

O GitHub Actions é uma forma adicional de reproduzir o pipeline sem depender da máquina local. Ele executa no envio de alterações à branch principal ou manualmente pela aba Actions. Os arquivos gerados são publicados no próprio repositório quando a execução termina com sucesso e tem permissão de escrita.

## 1. Limpeza dos dados

O arquivo inicial tem 63 notícias, sendo 50 com categoria e 13 sem categoria. Há tags HTML, espaços repetidos, scripts, publicidade, rodapés, datas de publicação e sugestões de outras notícias.

Usei BeautifulSoup para retirar o HTML e interpretar as entidades, como `&ccedil;` e `&nbsp;`. Removi os scripts e elementos de rodapé, além das linhas de fonte, data e "Leia também". As expressões regulares ajudam a identificar esses trechos e a normalizar espaços. Mantive acentos, números, pontuação e o texto de links dentro dos parágrafos, pois podem ser importantes para entender as notícias. Os campos de identificação e os metadados foram preservados no JSON.

Encontrei duas duplicatas depois da limpeza: 9/52 (gasolina) e 32/55 (serviços). Mantive os IDs 9 e 32. Além de evitar resultados repetidos na busca, isso impede que cópias dessas notícias apareçam no treino e na validação ao mesmo tempo.

Restaram 61 notícias, das quais 48 rotuladas, com oito exemplos de cada uma das seis categorias. As 13 sem categoria foram mantidas. A notícia 47 tem apenas a palavra "Dólar."; não descartei porque também precisa de uma previsão, mas não tem contexto suficiente para uma classificação segura.

## 2. Embeddings

Utilizei o modelo [paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2), por ser multilíngue, incluir português e gerar vetores de 384 dimensões. É um modelo pré-treinado, o que evita treinar uma rede neural com tão poucas notícias. A revisão do modelo está fixada no código para facilitar a reprodução.

A entrada contém o título e o texto limpo de cada notícia. O título ajuda a identificar o assunto sem precisar usar a categoria. Não usei data, fonte ou categoria como entrada. Uma limitação é a janela de 128 tokens, que pode truncar parte dos artigos mais longos.

## 3. Busca semântica

Os vetores dos artigos e das consultas são normalizados. Assim, o produto escalar entre os vetores equivale à similaridade de cosseno. O programa ordena os scores e retorna as três notícias mais próximas da consulta. O score não representa a probabilidade de uma notícia ser relevante.

Além das três consultas obrigatórias, escolhi "aumento dos preços dos alimentos" para verificar se a busca diferencia notícias de alta e de queda dos preços.

<!-- BUSCA_INICIO -->

**déficit fiscal e endividamento do governo**

| ID | Score | Título |
|---|---:|---|
| 1 | 0.7773 | Despesa com juros da dívida pública chega a 6,2% do PIB em doze meses |
| 40 | 0.7578 | Governo central tem déficit primário de R$ 18,4 bilhões em maio |
| 60 | 0.7381 | Dívida bruta do governo geral sobe para 78,1% do PIB |

Pela referência de leitura, 3 dos três resultados abordam diretamente pelo menos um dos aspectos da consulta e 0 são relacionados de forma indireta ou parcial. As notícias 1 e 60 tratam da dívida; 39 e 40 tratam do déficit. A notícia 50 fala de déficit externo, não fiscal.

**queda da atividade industrial**

| ID | Score | Título |
|---|---:|---|
| 63 | 0.7134 | Indústria fecha vagas em dois meses seguidos, mostram dados do Caged |
| 48 | 0.6048 | Produção industrial recua 0,9% em abril e interrompe sequência de altas |
| 41 | 0.5637 | INCC-M sobe 0,62% e custo da construção reflete reajuste da mão de obra |

Pela referência de leitura, 1 dos três resultados abordam diretamente pelo menos um dos aspectos da consulta e 1 são relacionados de forma indireta ou parcial. A notícia 48 descreve queda da produção. As notícias 19 e 59 falam de alta de indicadores industriais, e não de queda. A 63 aborda emprego industrial, não produção.
Os demais resultados não estavam na referência inicial de relevância e precisam de revisão qualitativa.

**valorização do dólar e impacto nas exportações**

| ID | Score | Título |
|---|---:|---|
| 22 | 0.5960 | Dólar fecha acima de R$ 5,50 com aversão a risco no exterior |
| 6 | 0.5507 | Real tem a maior desvalorização entre moedas emergentes em 2024 |
| 38 | 0.5453 | Importações de bens de capital caem 5% e refletem juros elevados |

Pela referência de leitura, 2 dos três resultados abordam diretamente pelo menos um dos aspectos da consulta e 1 são relacionados de forma indireta ou parcial. O corpus aborda câmbio e exportações em notícias distintas. As notícias 6 e 22 descrevem valorização do dólar; 18, 24 e 45 tratam de exportações, mas não estabelecem que o dólar causou seu desempenho. A 47 tem apenas uma palavra.

**aumento dos preços dos alimentos**

| ID | Score | Título |
|---|---:|---|
| 51 | 0.5808 | IPC-S acelera na segunda quadrissemana de julho com alta dos alimentos in natura |
| 42 | 0.5786 | IPA agropecuário recua e reduz pressão sobre os preços ao consumidor |
| 56 | 0.5643 | IPCA de março desacelera para 0,16% com alívio nos preços de alimentos |

Pela referência de leitura, 1 dos três resultados abordam diretamente pelo menos um dos aspectos da consulta e 2 são relacionados de forma indireta ou parcial. A notícia 51 trata da alta de alimentos. As notícias 15, 42 e 56 descrevem redução ou alívio dos preços, portanto são relacionadas ao tema, mas têm direção diferente.

Essa referência é uma checagem qualitativa pequena, não um gabarito oficial nem uma avaliação abrangente da busca.

<!-- BUSCA_FIM -->

## 4. Classificação de temas

Usei TF-IDF do corpo limpo e regressão logística. O TF-IDF dá peso a palavras que ajudam a diferenciar os documentos; a regressão logística é uma opção simples para classificação de textos com poucos exemplos. Não usei fonte, data, ID ou categoria como atributos.

Como o conjunto é pequeno, escolhi validação cruzada estratificada de cinco partições, com embaralhamento e semente 42. Isso permite avaliar todos os artigos rotulados sem depender de uma única divisão. O TF-IDF faz parte do pipeline e é ajustado somente com os dados de treinamento em cada partição, evitando vazamento de informações. Os 13 artigos sem rótulo ficam fora da avaliação.

### Resultados da validação

- Acurácia: 64,6% (31 acertos em 48 notícias).
- F1-macro: 0,644.
- Referência de um classificador que sempre escolhe a mesma categoria: 16,7% de acurácia.

| Categoria | Precisão | Recall | F1 |
|---|---:|---:|---:|
| Atividade Econômica | 0,143 | 0,125 | 0,133 |
| Contas Públicas | 0,857 | 0,750 | 0,800 |
| Inflação | 0,556 | 0,625 | 0,588 |
| Mercado de Trabalho | 0,556 | 0,625 | 0,588 |
| Política Monetária | 1,000 | 0,875 | 0,933 |
| Setor Externo e Câmbio | 0,778 | 0,875 | 0,824 |

Escolhi acurácia para medir a proporção de acertos e F1-macro para dar o mesmo peso a todas as categorias, combinando precisão e recall. A matriz de confusão e os erros individuais estão em `avaliacao.txt`.

Política Monetária teve o melhor resultado, possivelmente pela presença de termos como Selic e Copom. Já Atividade Econômica teve apenas um acerto em oito. É um tema mais amplo e compartilha vocabulário com outras classes. Por exemplo, o artigo 32, sobre o volume de serviços, foi classificado como Mercado de Trabalho, e o artigo 23, sobre reajustes salariais, foi classificado como Inflação. O artigo 48, sobre produção industrial, também foi confundido com Mercado de Trabalho.

### Previsões

Após a avaliação, o mesmo modelo foi treinado com todas as 48 notícias rotuladas e aplicado às 13 notícias restantes. O arquivo `previsoes.csv` contém os IDs e as categorias previstas.

Alguns resultados parecem coerentes, como a notícia 16 (juros futuros) em Política Monetária e a 33 (desocupação) em Mercado de Trabalho. A 47 foi classificada como Setor Externo e Câmbio, mas o texto é muito curto. A 61, sobre leilão de dólares do Banco Central para conter a volatilidade do câmbio, foi classificada como Política Monetária, embora Setor Externo e Câmbio também pareça uma categoria plausível. Não alterei manualmente as previsões.

As maiores probabilidades produzidas pelo classificador ficaram entre 0,185 e 0,277. São valores baixos e não calibrados, portanto não interpreto esses números como chances reais de acerto. As notícias 4 e 31 foram classificadas em Atividade Econômica, que teve desempenho fraco na validação. Sem os rótulos verdadeiros, não é possível calcular a acurácia das 13 previsões; a revisão humana seria importante.

## Limitações e melhorias

O corpus é pequeno e fictício, então a avaliação não permite afirmar que o modelo teria o mesmo desempenho em notícias reais. Com mais tempo, testaria n-gramas, SVM linear e a inclusão do título no classificador. Também compararia os embeddings com TF-IDF na classificação, usando uma validação separada para escolher o modelo sem superestimar seu desempenho.

Na busca, seria interessante avaliar mais consultas, identificar duplicatas aproximadas e montar uma referência de relevância com avaliação humana. Também investigaria a dificuldade de distinguir altas de quedas de indicadores econômicos.
