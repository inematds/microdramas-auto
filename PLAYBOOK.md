# PLAYBOOK — microdramas-auto, fase por fase

Para cada fase: **o prompt** para colar no Claude Code (construir ou adaptar a fase), **os pontos
importantes**, **a área crítica** (onde a série quebra se você errar), **as ferramentas** e **o teste**
que barra a fase seguinte. O código de cada fase já está no kit; os prompts servem para você entender,
trocar um motor ou criar uma fase nova sem quebrar o resto.

Mapa:

```
F1 rota e estilo ─► F2 sala de ideias ─► F3 elenco ─► F4 roteiro ─► F5 geração ─► F6 escolha ─► F7 montagem
   (você)            (você + chat)        ─────────────── automático, com teste em cada fase ───────────────
                                                                                                   │
            AL5: publica ◄─ auto-aprova se tudo verde ◄─ AL4: PARA e espera o seu /aprovar ◄───────┘
               │                                         (ou /nota → refaz só o plano anotado)
               └─► mede (24 h) ─► alerta de queda ─► diretor de temporada ─► ajuste do ep+2 (filtrado)
```

Regra de toda fase: **entrada → motor → saída → teste**. A fase só termina quando o teste passa; ela é
refeita até `al4.tentativas_por_fase` e, se não passar, vira alerta. Para criar uma fase nova, é uma
classe com `nome`, `rodar(ctx)` e `testar(ctx) -> [erros]` na lista `FASES` de `auto/fases.py`.

---

## F1 · Rota e estilo (você, uma vez)

**Prompt**
```
Leia o README e o ESTILOS.md do microdramas-auto. Rode `python3 microauto.py checar` nesta VPS e me diga,
em linguagem simples, o que falta instalar. Depois me explique os 3 estilos (ilustrado, animado, realista)
com o custo por episódio de cada um e me recomende um para começar, considerando que eu quero publicar
todo dia. Não instale nada nem crie conta sem o meu sim.
```
**Pontos importantes:** comece pelo estilo **ilustrado** (custo zero) até a série provar que segura gente;
o estilo muda só o movimento dos planos-chave, a história é a mesma.
**Área crítica:** escolher realista sem teto de crédito. O teto diário (`tetos.creditos_kling_dia`) vem
em 0: o Kling fica desligado até você subir o número.
**Ferramentas:** `microauto.py checar`, ESTILOS.md.
**Teste:** `checar` sem nenhum "FALTA" obrigatório.

---

## F2 · Sala de ideias (você + chat)

**Prompt**
```
Abra a sala de ideias do microdramas-auto para a série <nome> com o tema "<tema, público, tom>":
`python3 microauto.py ideias <nome> --tema "..."`. Depois converse comigo rodada a rodada usando
`python3 microauto.py ideias <nome> "<minha mensagem>"`: me mostre a resposta do roteirista e as propostas
com a nota do crítico e o que falta em cada uma. Discorde quando a ideia for fraca. Só aprove uma proposta
(`microauto.py biblia <nome> <id>`) quando eu disser "aprovo <id>".
```
**Pontos importantes**
- Uma proposta boa tem: gancho de até 20 palavras, **segredo central** (o público sabe, alguém não),
  antagonista, 3 ganchos de fim de episódio, estilo e **regras imutáveis**.
- As regras imutáveis são o limite do automático: no AL5, o diretor de temporada nunca pode mudá-las.
- Faça pelo menos 3 rodadas: a 1ª proposta quase sempre é genérica.

**Área crítica:** a bíblia. Tudo o que vem depois lê dela. Bíblia sem segredo vira episódios sem motivo
para continuar; sem regras imutáveis, o AL5 pode "otimizar" a série até ela perder o sentido.
**Ferramentas:** Claude Code pela assinatura (`claude -p`), crítico por regra (`ideias.criticar`, sem LLM:
a mesma proposta dá sempre a mesma nota).
**Teste:** `ideias.aprovar` recusa proposta com nota abaixo de 7.

---

## F3 · Elenco

**Prompt (para adaptar)**
```
Em auto/fases.py, classe Elenco: quero <4> personagens fixos e voz <X> para o protagonista. Ajuste o
PROMPT_ELENCO e o sorteio de vozes sem mudar o contrato (elenco.json + fichas/<id>.png) e rode
`python3 -m pytest tests -q`. Me mostre os retratos antes de seguir.
```
**Pontos importantes:** `aparencia_en` em inglês e sempre igual (o gerador de imagem ignora português e
o rosto só se mantém se a descrição não muda); uma voz diferente por personagem.
**Área crítica:** o **retrato de referência**. Ele vai como referência em todo plano; retrato ruim =
rosto diferente em toda cena. Olhe as fichas antes do primeiro episódio.
**Ferramentas:** Claude Code (elenco), Agnes imagem (retrato), edge-tts (vozes pt-BR).
**Teste:** todo personagem com aparência, voz e retrato.

---

## F4 · Roteiro do episódio

**Prompt (para adaptar)**
```
No microdramas-auto, quero que o verificador de roteiro (auto/fases.py, verificar_roteiro) também barre
<regra nova, ex.: "episódio sem nenhuma fala da antagonista">. Escreva o teste primeiro em
tests/test_fases.py, veja falhar, implemente e rode a suíte inteira.
```
**Pontos importantes**
- Conflito nos 3 primeiros segundos; falas de até 18 palavras; 8 a 16 planos; gancho no fim.
- A memória da série (`memoria.json`) só guarda episódios **aprovados**: o roteiro do ep N lê o que de
  fato foi ao ar.
- Quando o verificador barra, o motivo volta para a LLM na tentativa seguinte.

**Área crítica:** **contradição** e **segredo revelado cedo**. É o que faz o público largar a série. O
verificador é por regra, não por opinião: personagem que não existe, fala longa, duração fora de
45–150 s, segredo central antes do último episódio, revelação repetida.
**Ferramentas:** Claude Code, `verificar_roteiro`.
**Teste:** `verificar_roteiro` sem erro.

---

## F5 · Geração (imagens, vozes, movimento)

**Prompt (para trocar um motor)**
```
No microdramas-auto, quero trocar o gerador de imagem do Agnes por <outro serviço>. Crie a função em
auto/provedores.py com a mesma assinatura de agnes_imagem(dest, prompt, refs=None), registre em P['imagem'],
leia a chave do .env (nunca no código) e rode os testes. Não chame o serviço de verdade sem o meu OK.
```
**Pontos importantes**
- 2 versões de imagem por plano (o crítico escolhe na F6).
- Plano com fala fica sempre com **imagem parada + câmera**: a voz é dublada e uma boca animada não bate.
- Vídeo só nos planos-chave sem fala (1 a 3 por episódio), conforme o estilo.
- Kling só dentro do teto diário; sem crédito, o plano fica com câmera e vira alerta `info`.

**Área crítica:** **custo e voz que divaga**. O Kling cobra a cada pedido, mesmo que o clipe saia ruim
(o kit guarda a resposta crua antes de ler). A voz às vezes repete e inventa palavras: fala que dura mais
que `2,5 s + 1,1 s por palavra` é refeita (medido: 8 palavras viraram 18 s).
**Ferramentas:** Agnes imagem e vídeo (grátis, chave própria), Kling CLI (pago), edge-tts.
**Teste:** imagem em todo plano, voz em toda fala, nenhuma voz longa demais.

---

## F6 · Escolha (o crítico)

**Prompt (para calibrar)**
```
No microdramas-auto, o crítico (auto/fases.py, Escolha e PROMPT_CRITICO) escolheu versões que eu
reprovei nos episódios <N>. Leia as minhas notas em series/<serie>/diario.jsonl, ajuste os critérios do
prompt ou a confiança mínima (config al4.confianca_minima) e me mostre, plano a plano, o que ele escolheria
agora nos episódios já feitos, sem gerar imagem nova.
```
**Pontos importantes:** a escolha **sua** (`/escolher`) nunca é trocada pelo crítico; arquivo pequeno
demais (erro do serviço) não conta como versão.
**Área crítica:** a **confiança**. Abaixo de `confianca_minima` o plano vai para você; no AL5 isso
impede a auto-aprovação. É este número que separa o AL4 do AL5.
**Ferramentas:** Claude Code lendo as imagens, nota por regra como reserva.
**Teste:** todo plano com uma imagem escolhida.

---

## F7 · Montagem

**Prompt (para mudar o acabamento)**
```
No microdramas-auto, quero a legenda <maior / em outra cor / palavra por palavra> e uma trilha de fundo
baixa. Mude só auto/provedores.py (montar) e rode tests/test_ffmpeg.py, que monta um episódio de verdade.
```
**Pontos importantes:** 1080×1920; cada fala vira um trecho com a duração da voz + 0,35 s; legenda
queimada a partir do texto do roteiro (não de transcrição).
**Área crítica:** **o tempo da fala**. Trecho cortado antes da voz terminar engole a última palavra.
**Ferramentas:** ffmpeg (zoompan, concat, subtitles).
**Teste:** episódio existe e dura de 30 a 180 s.

---

## AL4 · Automático até a sua aprovação

**Prompt**
```
Ligue o microdramas-auto no AL4 para a série <nome>: rode `python3 microauto.py ciclo <nome>` uma vez
aqui, me mostre o episódio e o que o crítico não teve certeza. Depois confira se os timers do systemd
estão ativos (VPS.md, passo 6) e me diga como aprovo e anoto pelo Telegram.
```
**Como funciona:** de hora em hora o timer chama `ciclo`. Se há episódio esperando você, não faz nada
(lembra depois de 24 h). Se há nota sua, refaz só o plano anotado. Senão produz o próximo episódio
(F3–F7) e manda "episódio pronto" no Telegram. Você responde `/aprovar serie 3` ou
`/nota serie 3 p05 mais escuro`.
**Pontos importantes:** a memória só aprende o aprovado; 3 falhas seguidas pausam a série (alerta
crítico); `/seguir` retoma.
**Área crítica:** **deixar acumular**. O AL4 não passa do episódio que espera você: é de propósito.
**Teste:** `tests/test_automatico.py` (para esperando você, nota refaz só o plano, falhas pausam).

## Promoção AL4 → AL5

`microauto.py promocao <serie>` diz se já dá: 10 episódios aprovados, 90% sem nota e nenhum roteiro
barrado nos últimos 10. Só então `microauto.py al5 <serie>` (ou `--forcar`, por sua conta).

## AL5 · Publica, mede, ajusta e chama você só na exceção

**Prompt**
```
A série <nome> passou na promoção. Configure a publicação do microdramas-auto: o comando em
config.json → al5.publicar recebe <mp4> <título> e publica no meu canal <X>; o comando al5.medir recebe
o id publicado e devolve {"retencao": 0-1, "views": n, "comentarios": [...]}. Escreva os dois scripts,
teste com um episódio de ensaio (sem publicar) e só ligue o AL5 com o meu "ligar".
```
**Auto-aprova só se:** todas as fases passaram de primeira, nenhum plano inseguro e o teto de episódios
do dia permite. Senão o episódio volta para você.

**Alertas** (Telegram, ou `series/<serie>/alertas.log` sem bot):

| Alerta | Gravidade | Quando |
|---|---|---|
| `retencao_queda` | crítico | retenção do episódio caiu ≥ 25% contra a média dos 3 anteriores |
| `publicacao_recusada` | crítico | a plataforma recusou; a série pausa |
| `falhas_seguidas` | crítico | 3 ciclos seguidos com fase que não passa; a série pausa |
| `episodio_pronto` | aviso | AL4: episódio para aprovar · AL5: só quando volta para você |
| `critico_inseguro` | aviso | planos em que o crítico não teve certeza |
| `fase_falhou` | aviso | uma fase não passou nas tentativas |
| `ajuste_barrado` | aviso | o diretor de temporada propôs algo fora das regras |
| `fim_temporada` | aviso | acabou: volte à sala de ideias |
| `teto_kling` · `aguardando_voce` | info | só no resumo do dia |

**Filtros** (`config.json → alertas`), nesta ordem: abaixo da gravidade mínima → resumo; a mesma
mensagem em menos de 12 h → descartada; entre 23 h e 7 h → resumo; mais de 5 por dia → resumo.
O **crítico** fura o silêncio e não gasta a cota. O resumo do dia sai às 8 h.

**Filtro do diretor de temporada:** ajuste só de 4 tipos (`mais_tempo_personagem`, `tipo_de_gancho`,
`ritmo`, `abertura`), no máximo 2 por episódio, e nunca o que cite uma regra imutável, revelar o segredo,
trocar o protagonista ou matar alguém. O ajuste entra no ep+2 (o ep+1 pode já estar pronto).
**Área crítica:** **publicar sozinho o que você não veria**. Por isso a promoção exige histórico, e
qualquer dúvida do crítico devolve o episódio para você.
**Teste:** `tests/test_automatico.py` (publica quando verde, devolve quando inseguro, recusa pausa,
queda de retenção alerta, ajuste proibido barrado, filtros de alerta, Telegram só do seu chat).
