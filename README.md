# As Aventuras de DANICRAFT2000 — O Filme

Longa-metragem em **Cartoon 2D com momentos de Anime**, com duração alvo de 1h45. O filme é **programado**: o roteiro em `roteiro/` é lido por um motor de animação em Python, que desenha cada quadro, gera as vozes e a trilha sonora e grava o vídeo.

## O filme em números

| | |
|---|---|
| Duração | 1h44min54s (34 cenas: 32 cenas, créditos e pós-créditos) |
| Atos | Ato 1: 44 min 40 s · Ato 2: 30 min 33 s · Ato 3: 29 min 41 s |
| Falas | 1.173, todas com voz sintética e sincronia labial |
| Quadros | cerca de 151 mil (24 por segundo) |

## Como está organizado

| Pasta | O que tem |
|---|---|
| `roteiro/` | Roteiro completo, dividido em 3 atos. `FORMATO.md` explica como escrever falas e direções e lista o que foi mudado no roteiro original. |
| `motor/` | O motor de animação: personagens, cenários, efeitos, vozes, música, diretor (câmera e tempos) e renderizador. |
| `assets/originais/` | Os desenhos originais do autor, que servem de referência. |
| `assets/` | Cenários tirados dos desenhos originais, sem os textos. |

## Qualidades

O quadro mestre é desenhado em 1920x1080 a 24 quadros por segundo. O ffmpeg grava as três versões ao mesmo tempo:

| Versão | Resolução | Vídeo | Áudio |
|---|---|---|---|
| baixa | 854x480 | H.264, até 0,9 Mbit/s | AAC 96 kbit/s |
| média | 1280x720 | H.264, até 2 Mbit/s | AAC 128 kbit/s |
| alta | 1920x1080 | H.264, até 5 Mbit/s | AAC 192 kbit/s |

Os vídeos ficam em `saida/` (fora do git). As versões finais são publicadas nas **Releases** do GitHub.

## Como renderizar

Precisa de Python 3.11+, ffmpeg (com rubberband) e as dependências:

```bash
pip install -r requirements.txt
python3 -m motor.render --verificar                 # confere se o motor conhece tudo do roteiro
python3 -m motor.render --cena 03                   # cena 03 nas 3 qualidades
python3 -m motor.render --cena 03 --qualidades baixa
python3 -m motor.render --cena 03 --quadro 42.5     # uma imagem do segundo 42,5
python3 -m motor.folha_personagens                  # folha com todos os personagens
python3 -m motor.render --todas                     # o filme inteiro, pulando as cenas já prontas
python3 -m motor.montar                             # junta as cenas em um filme por qualidade
python3 -m motor.montar --partes                    # o mesmo, dividido em partes menores que 400 MB
```

As cenas ficam em `saida/cenas/<qualidade>/` e os filmes montados em `saida/filme/`, com um capítulo por cena. Renderizar o filme inteiro leva cerca de 2 horas numa máquina de 4 núcleos.

Na primeira execução, os modelos de voz (Piper, pt-BR) são baixados para `.cache/vozes/`.

## Publicar o filme nas Releases

No GitHub, abra a aba **Actions**, escolha **Renderizar e publicar o filme** e aperte **Run workflow**. O GitHub renderiza o filme em 6 partes ao mesmo tempo (cerca de 40 minutos), monta as versões baixa, média e alta e cria a Release com os três arquivos. Arquivos maiores que 2 GB, o limite das Releases, são divididos em duas partes.

## Créditos técnicos

- **Vozes:** sintetizadas com Piper, usando os modelos pt-BR Cadu, Faber e Jeff.
- **Música e efeitos sonoros:** sintetizados pelo próprio motor.
- **Fonte:** Comic Neue (SIL Open Font License).
- **Estúdios e marcas:** todos os estúdios, lugares e marcas do filme são fictícios.
