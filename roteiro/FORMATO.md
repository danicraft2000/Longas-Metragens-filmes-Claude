# Formato do roteiro e notas de revisão

## 1. Como o roteiro vira filme

Os arquivos `ato1.md`, `ato2.md` e `ato3.md` são o roteiro **e** o arquivo de entrada do motor de animação (`motor/`). Se você mudar uma fala aqui, ela muda no filme.

| Tipo de linha | Exemplo | O que acontece |
|---|---|---|
| Cena | `## CENA 03 — O BANCO CENTRAL` | começa uma cena nova |
| Fala | `XERIFE MAL (assustado): Que lugar sinistro!` | voz sintética + boca sincronizada + expressão |
| Direção | `> anda: prefeito 0.78` | ação, câmera, som, efeito... |
| Simultâneas | `> ação: prefeito alavanca \| som: alavanca` | as duas coisas ao mesmo tempo |
| Descrição | `*texto em itálico*` | só para leitura (o motor ignora) |

**Posições no palco:** 0 = canto esquerdo, 0.5 = meio, 1 = canto direito.

**Emoções:** normal, feliz, triste, bravo, furioso, assustado, surpreso, malvado, cansado, curioso, chorando, sonolento, envergonhado, determinado, emocionado, irônico.

**Marcas especiais na emoção:**
- `fora de cena`: só a voz.
- `narrando`: voz de narrador.
- `sussurro`: voz baixa.
- `lobisomem` e `robô`: voz grossa ou metálica.

**Direções:**

| Direção | Uso |
|---|---|
| `cenário: id` | troca o cenário e esvazia o palco |
| `em cena: id pos, id pos` | coloca personagens parados |
| `entra: id esquerda\|direita pos` | o personagem entra andando |
| `sai: id esquerda\|direita` | o personagem sai andando |
| `anda: id pos` | o personagem anda até a posição |
| `corre: id pos` | o personagem corre até a posição |
| `expressão: id emoção` | muda a expressão do rosto |
| `ação: id gesto` | faz um gesto |
| `forma: id variante` | troca a forma do personagem (por exemplo, normal, lobisomem, mutante, robo, xerife) |
| `câmera: geral \| close id \| dupla id id \| tremor N \| zoom N \| revela \| afasta \| auto` | controla a câmera |
| `efeito: id pos` | efeito visual |
| `som: id` | efeito sonoro |
| `música: id \| parar` | começa ou para a música |
| `letreiro: texto` | texto na tela |
| `transição: fade \| corte \| branco \| flashback \| iris` | transição de cena |
| `pausa: segundos` | espera |
| `luta: id id segundos` | coreografia de luta: ataques, desvios, saltos, impactos e cortes de anime |
| `perseguição: quem_persegue fugitivo segundos` | correria de um lado para o outro do palco, com poeira e passos |
| `dança: id id ... segundos` (ou `dança: todos segundos`) | comemoração com braços para cima, giros, pulinhos e abraços |

Sem direção de câmera, o **diretor automático** escolhe os planos (geral, close, dupla) conforme quem está falando.

**Cena que continua:** se uma cena começa sem `cenário:`, ela continua a anterior. O cenário, os personagens, a música e os efeitos são mantidos, sem fade entre as duas.

## 2. O que foi editado em relação ao roteiro original

**Direitos autorais**
- **Abertura:** saíram os logos da 20th Century Fox e do YouTube. Entraram estúdios inventados no estilo Hollywood: **Estrela do Oeste Pictures** (a estrela de xerife gira no céu, ligada à história do pai), **Tela Mágica** e **DANICRAFT2000 Studios**.
- **Laboratório:** "Laboratório de Among-Us" passou a se chamar **Laboratório do Mal** (nome que o roteiro já usava).
- **Amongo:** mantém o nome e a personalidade, mas com novo visual: cientista laranja com capacete, óculos-viseira, jaleco e o chapeuzinho amarelo.
- **Mutantes:** originais, mantendo a ideia de cada um. DANICRAFT2000 é cão branco, SAMU cão vermelho, RAFA gato amarelo, LCJUNIOR2 cinza de moicano verde e LÉO galinha cinza.
- **Shopping:** Shopping Plaza Tietê passou a se chamar **Shopping Tietê Gigante** (nome fictício).

**Pontas soltas resolvidas**
1. **O objeto do pai** é a **estrela de xerife**, que "brilha quando o coração de quem a usa é corajoso". Ela:
   - aparece na cerimônia de 1995;
   - é encontrada no túmulo;
   - brilha na luta com o Samu;
   - encaixa no Relógio dos Heróis;
   - quebra a hipnose da Dona Iguilda;
   - dá a força da batalha final;
   - é entregue oficialmente pelo pai no jantar.
2. **O cachecol de arco-íris** foi tricotado pela mãe e dado a ele em 1995. É por ele que a Dona Iguilda o reconhece, e a mãe também, no reencontro.
3. **O sonho de ser policial se cumpre:** o pai prende a Dona Iguilda com o Dani e, no jantar, diz que ele "já é o melhor xerife de São Paulo".
4. **O agente secreto é o Saule**, o gêmeo gentil, disfarçado. O Dani reconhece a voz e a gravata azul na Cena 23.
5. **A Pedra Azul:**
   - cai na cidade na Cena 16;
   - a tempestade da máquina a faz brilhar na praça (Cena 19);
   - o agente a leva de volta ao laboratório por teletransporte.
6. **O Amongo vira lobisomem** porque o Saulo confisca o resto da bebida mágica do Rafa (Cena 23) e o Amongo a bebe na Cena 26.
7. **Motivo do Amongo:** ele construiu a máquina para trazer de volta o avô. Ao saber da verdade, usa a única carga da pedra nos pais do Dani. É a redenção dele.
8. **O Chalão encontra o laboratório** porque o LCJUNIOR2 e o LÉO veem no telão da caverna que os sinais dos relógios pararam e vão ao hotel pedir ajuda.
9. **A Dona Iguilda é derrotada, mas não morre:** fica presa nos escombros e é presa pela polícia. O tom continua familiar.
10. **Prefeito e Xerife:** o filme começa no presente, numa gravação. Na Cena 04 alguém pergunta por que eles trabalham no estúdio, e o Dani conta a história. No jantar (Cena 30) eles viram atores, e a Cena 31 volta para a sala de descanso. A história fecha em círculo.
