# microdramas-auto

[![microdramas-auto: novela todo dia na sua VPS](guia/assets/banner.jpg)](https://inematds.github.io/microdramas-auto/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## 📖 Guia de uso

Guia completo (landing + como começar, sem programar): **https://inematds.github.io/microdramas-auto/guia/**

Construir cada fase do zero: [PLAYBOOK.md](PLAYBOOK.md).

## O que é

Você quer publicar uma novela curta para o celular **todo dia**, mas não tem tempo de produzir cada
episódio. O **microdramas-auto** é um kit grátis que roda numa VPS comum, sem placa de vídeo. Você
discute a série com o chat até aprovar a bíblia. Depois o kit escreve, gera, escolhe as versões e monta
cada episódio sozinho, e **para esperando o seu "aprovado"** no Telegram (nível AL4). Quando ele já
acerta o que você aprovaria, passa a publicar, medir o público e ajustar o rumo dentro das regras da
série, e só chama você quando algo foge do normal (nível AL5).

Precisa de: uma VPS Linux (2 vCPU, 4 GB), o Claude Code com a sua assinatura, uma chave grátis do Agnes
e um bot de Telegram seu. O estilo realista usa o Kling, que cobra crédito e vem desligado.

## Como começar (sem programar)

Abra o Claude Code na sua VPS (ou no seu computador) e cole:

> Leia o repositório https://github.com/inematds/microdramas-auto (README, VPS.md, ESTILOS.md e PLAYBOOK.md). Clone o kit nesta máquina, rode `python3 microauto.py checar` e me diga em linguagem simples o que falta instalar e quais contas eu preciso criar. Não instale nada nem crie conta antes do meu sim. Com o meu sim, siga o VPS.md até o passo 5 e depois abra comigo a sala de ideias (PLAYBOOK, fase F2) para a minha primeira série.

## Os níveis de autonomia

| | Quem escolhe as versões | Quem aprova | Quem publica | Quem decide o rumo |
|---|---|---|---|---|
| AL3 (estúdio manual) | você | você | você | você |
| **AL4** (este kit, padrão) | o crítico | **você, ~5 min por episódio** | você | você |
| **AL5** (depois da promoção) | o crítico | o crítico, se tudo verde | o kit | o kit, dentro da bíblia |

O AL5 só liga depois de 10 episódios aprovados, 90% deles sem nota e nenhum roteiro barrado
(`microauto.py promocao`). Qualquer dúvida do crítico devolve o episódio para você.

## O processo, do início ao fim

Legenda: 🧠 você · 💬 você + chat · ⚙️ o kit sozinho (timer) · 📱 você pelo Telegram

| # | Passo | Comando | Quem |
|---|---|---|---|
| 1 | Instalar na VPS | `bash deploy/install.sh` | 🧠 |
| 2 | Chaves no `.env`, login do Claude Code | VPS.md, passos 3–4 | 🧠 |
| 3 | Conferir | `python3 microauto.py checar` | 🧠 |
| 4 | Escolher o estilo (ilustrado, animado, realista) | ESTILOS.md | 🧠 |
| 5 | Sala de ideias: abrir e conversar | `microauto.py ideias <serie> --tema "..."` e `microauto.py ideias <serie> "mensagem"` | 💬 |
| 6 | Aprovar a bíblia | `microauto.py biblia <serie> <proposta>` | 🧠 |
| 7 | Ligar os timers | `systemctl --user enable --now microauto-ciclo.timer microauto-telegram.timer microauto-resumo.timer` | 🧠 |
| 8 | Elenco, roteiro, geração, escolha e montagem do episódio | `microauto.py ciclo <serie>` (timer, de hora em hora) | ⚙️ |
| 9 | Assistir e aprovar, ou anotar um plano | `/ver`, `/aprovar`, `/nota`, `/escolher` | 📱 |
| 10 | Refazer só o plano anotado | o próximo ciclo | ⚙️ |
| 11 | Publicar o episódio aprovado (no AL4) | o seu uploader | 🧠 |
| 12 | Ver se já dá para o AL5 | `microauto.py promocao <serie>` | 🧠 |
| 13 | Configurar publicação e medição e ligar o AL5 | `config.json → al5`, `microauto.py al5 <serie>` | 🧠 |
| 14 | Publicar, medir em 24 h e ajustar o ep+2 | o ciclo, no AL5 | ⚙️ |
| 15 | Alertas na exceção e resumo às 8 h | Telegram | 📱 |
| 16 | Fim da temporada: nova sala de ideias | passo 5 | 💬 |

## O que tem aqui

| Arquivo | O quê |
|---|---|
| `microauto.py` | o comando único (`--help` lista tudo) |
| `auto/ideias.py` | F2, sala de ideias e crítico das propostas por regra |
| `auto/fases.py` | F3–F7, cada uma com o teste que barra a próxima; o verificador de roteiro |
| `auto/estilos.py` | os 3 estilos e qual motor cada plano usa |
| `auto/provedores.py` | Agnes, Kling, edge-tts e ffmpeg, com as armadilhas medidas |
| `auto/al4.py` · `auto/al5.py` | o automático, a aprovação, as notas, a promoção, a publicação, a medição e o diretor de temporada |
| `auto/alertas.py` | os alertas e os filtros |
| `auto/telegram.py` | aprovar e anotar pelo celular |
| `deploy/` | instalador e timers do systemd |
| `PLAYBOOK.md` | fase por fase: prompt para construir, pontos importantes, área crítica, ferramentas e teste |
| `ESTILOS.md` · `VPS.md` | estilos e ferramentas; rodar numa VPS |

## Quanto custa

- **Ilustrado e animado:** zero por episódio (Agnes grátis com chave própria, edge-tts, ffmpeg). Você
  paga a VPS (a partir de ~US$ 5/mês) e o plano do Claude.
- **Realista:** + Kling, ~30 créditos por clipe de 5 s (720p, sem som, medido em 30/11/2026), 1 a 3
  clipes por episódio, sempre dentro do teto diário que você define.

## Instalação técnica e testes

Python 3.10+ (só biblioteca padrão no núcleo), ffmpeg, edge-tts, Claude Code. Linux.

```bash
python3 -m pytest tests -q        # 35 testes: fases, verificador, crítico, AL4, AL5, alertas, Telegram,
                                  # e câmera + montagem com o ffmpeg de verdade. Sem rede, sem placa, sem crédito.
```

**Ensaio real (03/12/2026):** um episódio inteiro no estilo animado, da sala de ideias à montagem, com Claude Code, Agnes e edge-tts → 13 planos, 86 s, 26 imagens, 3 clipes animados, 0 crédito. Geração em 14 min, escolha em 2 min e meio, montagem em 47 s (numa máquina mais forte que uma VPS comum). O crítico deixou 3 planos para conferência humana. Limites vistos: uma cena do passado mostrou a personagem com a idade atual e duas cenas herdaram o fundo liso do retrato.

Os testes trocam a LLM, a imagem, a voz, a publicação, a medição e o Telegram por falsos. A instalação rodou numa VPS Ubuntu 24.04 já em uso, como root, em 1 min 34 s (03/12/2026). Ainda não rodado por nós: o ciclo automático de ponta a ponta com a aprovação pelo Telegram de verdade (o episódio saiu fase por fase, à mão), um episódio gerado dentro da VPS, a instalação numa VPS zerada com usuário comum e os timers ligados por dias.

## Origem

Nasceu do [motor-microdramas](https://github.com/inematds/motor-microdramas) (memória narrativa e
modo estúdio, AL3) e do [estudio-drama-local](https://github.com/inematds/estudio-drama-local) (qual rota
cabe no seu PC). Onde publicar a série: [drama-ia-onde-publicar](https://github.com/inematds/drama-ia-onde-publicar).

## Licença

MIT.
