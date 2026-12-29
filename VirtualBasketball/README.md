# Virtual Basketball

Jogo de basquetebol em realidade aumentada que se joga com a mão, em frente à
câmara. Projeto individual de Computação Visual 2026/27 (aluno 79370).

## Instalação

Requer Python 3.10 a 3.13 e uma câmara.

```
python -m venv .venv
.venv\Scripts\activate          # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python descarregar_modelos.py   # só na primeira vez
python main.py                  # outra câmara: python main.py --camara 1
```

Os pesos não vão no repositório. O `descarregar_modelos.py` obtém-nos das páginas
oficiais do MediaPipe e da Ultralytics.

## Como jogar

Fique a 1,5–2 m da câmara, com os ombros e os braços visíveis. O jogo começa quando
a face é detetada. Cada ronda tem 10 lançamentos.

| Tipo | Evento | Reação |
|---|---|---|
| Mão | Punho junto à bola | Agarrar |
| Mão | Abrir a mão em movimento | Lançar |
| Mão | Aberta e parada 2 s | Pausar / continuar |
| Mão | Polegar para cima | Nova ronda |
| Mão | Sinal V | Mudar de nível |
| Mão | Só o indicador | Ligar / desligar a mira |
| Mão | Três dedos | Mudar a cor da bola |
| Corpo | Braços levantados | Celebração |
| Corpo | Braços em T | Reiniciar a partida |
| Corpo | Braço esquerdo esticado | Cesto para a esquerda |
| Corpo | Braço direito esticado | Cesto para a direita |
| Corpo | Braços cruzados | Mostrar / esconder estatísticas |
| Face | Detetada / ausente 1,5 s | Iniciar / pausar |
| Objeto | Garrafa | Próximo cesto vale a dobrar |
| Objeto | Copo | Gravidade lunar durante 15 s |
| Objeto | Banana | Cesto gigante durante 15 s |
| Objeto | Telemóvel | Guardar fotografia em `capturas/` |
| Objeto | Livro | Abrir / fechar a ajuda |

Teclas auxiliares: `H` ajuda, `Q` sair.

## Estrutura

| Ficheiro | Função |
|---|---|
| `main.py` | Captura, ligação entre eventos e reações |
| `detetores.py` | Modelos: MediaPipe Hands, Pose, Face Detection e YOLO11n |
| `gestos.py` | Regras geométricas dos gestos e poses, estabilização |
| `jogo.py` | Máquina de estados, física e pontuação |
| `sprites.py` | Composição alfa dos renders do Blender |
| `interface.py` | Marcador, ajuda e avisos |
| `config.py` | Constantes a afinar |
| `testes/` | Testes automáticos: `python -m pytest testes` |

## Decisões técnicas

- **Dedo estendido:** a ponta está mais longe do pulso do que a articulação. A regra
  compara distâncias, por isso serve para as duas mãos e várias rotações.
- **Poses do corpo:** medidas em larguras de ombros, para não dependerem da distância à câmara.
- **Estabilização:** um gesto só conta depois de 3 deteções seguidas (6 nas poses, 2 nos objetos).
- **Lançamento:** usa a maior velocidade média do pulso nas últimas 8 amostras, porque a
  mão já vai a travar quando o gesto de abrir é confirmado.
- **Cesto:** a posição horizontal é interpolada no instante em que a bola cruza a linha do
  aro; assim não se perdem cestos entre dois frames.
- **Desempenho:** com a bola na mão ou no ar só corre o detetor da mão. Pose, face e YOLO
  correm em alternância quando a bola está parada.

## Afinação

Em `config.py`: `FATOR_LANCAMENTO` (força), `DIST_AGARRAR`, `CONFIANCA_OBJETO`, `NIVEIS`.

## Diferenças face à proposta

- Acrescentados: reconhecimento de objetos com YOLO, os gestos "indicador" e "três dedos",
  e as poses de braço esticado e braços cruzados.
- O MediaPipe é usado pela API Tasks, porque a versão instalada já não inclui a antiga
  `mp.solutions`.

## Uso de IA

O código Python desta versão (todos os ficheiros `.py`, incluindo os testes) e este README
foram gerados com o Claude (Anthropic), a partir do enunciado e da proposta do aluno.
A ideia, a proposta e os modelos e renders em Blender são do aluno.

## Recursos

- Bola, cesto e animação da rede: modelados em Blender (`blender/virtualBasket.blend`).
- Modelos: MediaPipe (Google) e YOLO11n (Ultralytics, licença AGPL-3.0).
