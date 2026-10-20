# Passeios de fronteira: trajetórias, tempo na origem e morte

Simulador do passeio discreto de fronteira da ALEA, com `alpha` e `beta`
configuráveis e não negativos. O padrão é o regime mixed (`alpha = 2`,
`beta = 1`). Inclui uma página estática para GitHub Pages e
um renderizador Python para PNG e MP4 H.264 comprimido. Os arquivos exportados mostram
somente as trajetórias, os eixos e a legenda individual embaixo, em inglês.
A página é somente o gerador e não é capturada no vídeo. Os contadores
do vídeo são inteiros: passos totais, tempo local em passos, permanências
0 → 0 e passo da morte.

## Página interativa

Abra `site/index.html` no navegador. Não precisa instalar bibliotecas nem ter
um servidor. A página permite escolher alpha, beta, A, B, N, T, posição inicial,
quantidade de trajetórias (1 a 12) e duração do vídeo.

- **Gerar novas trajetórias** aplica os parâmetros e faz um novo sorteio.
- **Imagem final PNG** exporta o quadro final, sem os controles.
- **Exportar vídeo destas trajetórias** grava só o canvas no perfil de tamanho e qualidade escolhido.
  Mantenha a aba visível. O formato será MP4 ou WebM, conforme o navegador.
  Ao finalizar, aparece um link para baixar o arquivo final, separado do gerador.
- **CSV** e **JSON** exportam os resultados individuais no horizonte T.

Cada abertura da página e cada clique em **Gerar novas trajetórias** sorteiam
uma simulação nova usando aleatoriedade do sistema. Não existe semente
fixa na interface. **Exportar vídeo destas trajetórias** exporta a realização
que está na tela, sem substituí-la por outro caminho durante a gravação.

O Python também sorteia uma realização nova a cada execução, por padrão.
O identificador aleatório usado fica no JSON exportado apenas para permitir
reproduzir um resultado, se isso for necessário. Não há seleção prévia de
caminhos, nem carregamento de trajetórias prontas.

## GitHub Pages

Copie os arquivos da pasta `site/` para uma pasta do seu repositório, por
exemplo `simulacoes/mixed/`. Se o seu GitHub Pages já funciona, publique
essa pasta junto com o restante do site e aponte um link para o seu
`index.html`. Os links e scripts são relativos, então a página funciona
em uma subpasta. Não substitua o `index.html` da sua página acadêmica.

Para usar um repositório dedicado, copie o conteúdo de `site/` para a raiz
da branch publicada pelo GitHub Pages. A página é HTML/CSS/JavaScript
estático, sem backend. `codigo_github.zip` na página é apenas um download
opcional: se não quiser hospedar o pacote, remova esse link do cabeçalho.

O pacote contém apenas o gerador e o código de simulação. Para mostrar
somente um vídeo no seu site, gere o MP4, copie-o para sua pasta de vídeos
e use, por exemplo:

```html
<video autoplay muted loop playsinline preload="metadata" style="width:100%;height:auto">
  <source src="mixed_trajetorias.mp4" type="video/mp4">
</video>
```

Isso incorpora somente o filme; não incorpora a página geradora.
Para usar botões de reprodução, adicione `controls` à tag `<video>`.

## Criar vídeo MP4 no computador

Requer **Python 3.10 ou superior**. O comando abaixo sorteia novos caminhos
a cada execução, sem precisar informar ou mudar uma semente. Na pasta com `render.py`:

```bash
python -m pip install -r requirements.txt
python render.py --alpha 2 --beta 1 --trajetorias 5 --N 180 --A 0.65 --B 1.3 --T 8 --x0 0.5 --duracao 30 --perfil leve --saida output
```

No macOS/Linux, use `python3` se o comando `python` não estiver disponível.
O renderizador usa o FFmpeg do sistema, se instalado, ou o executável
fornecido pelo pacote `imageio-ffmpeg` dos requisitos.

Para dez trajetórias, por exemplo:

```bash
python render.py --alpha 2.2 --beta 0.8 --trajetorias 10 --T 12 --duracao 45 --perfil leve --saida output_10
```

Para gerar só a imagem e os dados, sem vídeo:

```bash
python render.py --trajetorias 6 --so-imagem --saida imagem_6
```

`--duracao` controla segundos do filme; `--T` controla o horizonte do
processo. Os dois tempos são distintos. O filme tem uma breve pausa no
início e dois segundos de quadro final.

### Compressão para o site

O padrão já é **MP4 H.264 leve**, sem áudio e com `faststart`, que move
os metadados para o começo do arquivo e permite iniciar a reprodução
antes de baixar o arquivo inteiro.

| Perfil (`--perfil`) | Resolução | FPS | CRF no Python |
| --- | --- | --- | --- |
| `leve` (padrão) | 1280 × 720 | 60 | 30 |
| `menor` | 1280 × 720 | 30 | 33 |
| `alta` | 1920 × 1080 | 60 | 23 |

Um exemplo testado, com cinco trajetórias e 30 segundos no perfil `leve`,
ficou com aproximadamente 1,22 MB. Cada execução gera outros caminhos e
o tamanho pode variar. O perfil `menor` prioriza o tamanho do arquivo.

```bash
python render.py --alpha 2 --beta 1 --trajetorias 5 --perfil menor --saida output_menor
```

`--fps`, `--largura`, `--altura` e `--crf` substituem os valores do perfil.
Quanto maior o CRF, maior a compressão e menor a fidelidade dos pixels.
A página usa o controle de bitrate do navegador (1,2 Mb/s no perfil leve,
0,7 Mb/s no perfil menor e 5 Mb/s em alta). O tamanho real aparece após a
gravação. A gravação no navegador é em tempo real; os FPS são o alvo
solicitado e podem variar com o desempenho. O renderizador Python produz
a quantidade exata de quadros do FPS escolhido. A compressão do Python usa CRF; portanto não é esperado que os
tamanhos produzidos pelos dois renderizadores sejam idênticos.

### Bolinha suave

A bolinha tem halo radial, borda suavizada e destaque no centro. No perfil
leve e no de alta qualidade, a animação tem 60 fps. A posição da bolinha é
interpolada linearmente entre estados consecutivos somente para desenhar:
os passos, o tempo local, as esperas e a morte são contados no passeio
discreto. Transições para Δ não são interpoladas; a morte continua no
passo exato. Se o passeio fica no zero, a bolinha permanece no zero.

Arquivos gerados:

- `mixed_trajetorias.mp4`: animação limpa;
- `mixed_trajetorias.png`: quadro final;
- `parametros_e_resultados.json`: parâmetros e métricas individuais;
- `resumo.csv`: resultados finais por trajetória;
- `trajetorias.npz`: posições na malha e contadores acumulados de origem
  e permanências 0 → 0 para todos os passos; posição -1 representa Δ.

O número N aumenta o número de passos quadraticamente. No navegador há
um limite de 8 milhões de estados somados; no Python, 40 milhões.

## Como ler a legenda em inglês

Cada cor corresponde a `X1`, `X2`, etc. Os números se atualizam durante o vídeo:

- **Total steps**: todas as transições realizadas, incluindo esperas no zero.
  A contagem para no passo da morte; não inclui passos posteriores em Δ.
- **Local time at 0**: L_m(0), a contagem de todos os índices de 0 a m
  em que X_k = 0, conforme a ALEA. Inclui chegadas e esperas, e inclui
  o estado inicial se ele já estiver no zero.
- **Zero-hold steps**: quantidade de transições completas 0 → 0. Aumenta
  apenas quando o passeio permanece na origem, sem sair.
- **Death step**: índice da transição que leva para Δ. O tempo reescalado
  t = death_step/N² aparece ao lado. `— (alive)` indica que o passeio
  ainda não morreu no tempo exibido.

Exemplo curto: para o caminho `[1, 0, 0, 1, 0, Δ]`, há cinco passos
até a morte, três visitas ao zero (tempo local = 3) e uma permanência
0 → 0. É por isso que as duas contagens de zero diferem.

Um `×` no zero marca o término por morte. O estado cemitério não é
desenhado como uma posição negativa. Os contadores da legenda são inteiros;
vírgulas separam milhares em inglês. O filme usa ponto como separador decimal.

## Definição matemática

No interior da malha, o passeio salta para o vizinho à esquerda ou à direita
com probabilidade 1/2. No zero:

```text
P(0 -> cemitério) = A/N^alpha
P(0 -> 1)        = B/N^beta
P(0 -> 0)        = 1 - A/N^alpha - B/N^beta
```

Exigimos A e B positivos, alpha e beta não negativos e
`A/N^alpha + B/N^beta <= 1`. A página rejeita probabilidades inválidas.
O espaço é reescalado por
1/N e cada passo consome 1/N² unidades de tempo:

```text
B_N(t) = X_floor(N² t) / N, antes da morte.
```

O tempo local discreto da ALEA, mostrado no vídeo, é:

```text
L_m(0) = soma de k=0 a m de 1{X_k = 0}.
```

Ele aparece no JSON em `local_count`. As transições 0 → 0 são outra
quantidade, mostrada em `zero_hold_steps`:

```text
H_m(0) = soma de k=0 a m-1 de 1{X_k = 0 e X_(k+1) = 0}.
```

Os dados também guardam a duração reescalada de ocupação em `origin_time`:

```text
O_0(t) = integral de 0 a t de 1{B_N(s) = 0} ds.
O_0(m/N²) = (1/N²) * soma de k=0 a m-1 de 1{X_k = 0}.
```

A legenda atual usa L_m e H_m em passos, sem exibir O_0 como se fosse
uma contagem. No modelo anexado, a espera é na origem; fora dela, as
probabilidades de saltar para cada vizinho são 1/2.

Uma espera geométrica amostrada diretamente comprime os passos repetidos
no zero, mantendo a lei exata do passeio. A contagem de passos e a ocupação
incluem todos os passos comprimidos. Cada posição reescalada é um múltiplo
de 1/N, com x0 arredondado ao ponto de malha mais próximo (meios para cima).

Com alpha = 2 e beta = 1, o mixed browniano é o limite de malha fina.
Nesse caso, a condição de fronteira é
`A f(0) - B f'(0) + (1/2) f''(0) = 0`, com os coeficientes normalizados
`(c1,c2,c3) = (A,B,1)/(1+A+B)`.

No desenho, uma redução por mínimos e máximos em intervalos pequenos
preserva excursões visíveis. Essa redução afeta somente os pixels:
os contadores e os dados completos usam todos os passos. Não aplicamos
splines; a interpolação linear é apenas um recurso visual da bolinha.
Ao variar alpha e beta, o regime muda; a interface indica o limite previsto
e exibe as probabilidades efetivamente usadas no zero.

## Organização e verificação

- `site/engine.js`: dinâmica discreta e métricas;
- `site/draw.js`: desenho limpo;
- `site/app.js`: controles, reprodução e exportações;
- `mixed.py`: mesma dinâmica no Python, com o mesmo PRNG e as mesmas sementes;
- `render.py`: criação de imagem, MP4 e dados;
- `tests/`: verificação do espaço de estados, absorção, ocupação, estabilidade
  das sementes e igualdade entre Python e JavaScript.

```bash
python -m unittest discover -s tests -v
node tests/boundary.cjs
```

Node é opcional para rodar o renderizador; ele é usado na comparação entre
as duas implementações e no teste estatístico da lei de um passo no zero.
