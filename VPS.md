# Rodar numa VPS

O kit não precisa de placa de vídeo: a imagem e a animação vêm de serviço em nuvem, a voz do edge-tts e
a montagem do ffmpeg. A VPS só orquestra, monta e guarda.

## O que contratar

| | Mínimo | Confortável |
|---|---|---|
| CPU | 2 vCPU | 4 vCPU (a montagem com ffmpeg fica 2× mais rápida) |
| Memória | 4 GB | 8 GB |
| Disco | 40 GB | 80 GB (cada episódio deixa ~150–300 MB de versões) |
| Sistema | Ubuntu 22.04 ou 24.04, Debian 12 | o mesmo |

Testado por nós em 03/12/2026: `install.sh` numa VPS Ubuntu 24.04 já em uso, como root, em 1 min 34 s, com os
34 testes passando e nenhum serviço reiniciado. **Ainda não feito por nós:** VPS zerada com usuário comum, um episódio
gerado dentro da VPS e os timers ligados por dias. Se algo falhar, a linha vai no `FALHAS.md`.

## Passo a passo

1. **Copie o kit para a VPS.**
   `git clone https://github.com/inematds/microdramas-auto && cd microdramas-auto`
2. **Instale.** `bash deploy/install.sh` (pacotes, ambiente Python com edge-tts, Claude Code, testes e
   os timers do systemd do seu usuário).
3. **Preencha o `.env`** (o instalador criou a partir do `.env.exemplo`, com permissão só sua):
   - `AGNES_API_KEY`: chave grátis em https://agnes-ai.com/campaign
   - `MICROAUTO_TELEGRAM_TOKEN`: crie um bot com o @BotFather
   - `MICROAUTO_TELEGRAM_CHAT`: mande `/start` ao bot e pegue o seu id em
     `https://api.telegram.org/bot<TOKEN>/getUpdates`. Só esse chat manda no estúdio.
4. **Faça o login do Claude Code uma vez:** `claude` e siga o link (ele mostra uma URL; abra no seu
   computador e cole o código de volta). O kit usa a sua assinatura, nunca uma chave de API.
   Estilo realista: instale e faça o login da CLI oficial do Kling também
   (`npm install -g @klingai/cli-global` e `kling login`), e suba o teto em `config.json → tetos.creditos_kling_dia`.
5. **Confira:** `.venv/bin/python microauto.py checar` → nenhum "FALTA" obrigatório.
6. **Abra a sala de ideias e aprove a bíblia** (PLAYBOOK, F2). Depois ligue os timers:
   ```bash
   systemctl --user enable --now microauto-ciclo.timer microauto-telegram.timer microauto-resumo.timer
   systemctl --user list-timers 'microauto*'
   ```
7. **Do celular:** `/status`, `/ver serie 1`, `/aprovar serie 1`, `/nota serie 1 p05 mais escuro`,
   `/escolher serie 1 p03 2`, `/pausar serie`, `/seguir serie`.

## O que roda e quando

| Timer | Quando | O que faz |
|---|---|---|
| `microauto-ciclo` | de hora em hora | um ciclo em cada série; trava para não rodar dois juntos; teto de 2 GB e 3 h |
| `microauto-telegram` | a cada minuto | lê os seus comandos |
| `microauto-resumo` | 8 h | manda o que os filtros guardaram |

## Operação

- **Logs:** `series/ciclos.log` (um resumo por ciclo), `series/<serie>/diario.jsonl` (cada fase,
  tentativa e erro), `journalctl --user -u microauto-ciclo`.
- **Parar tudo:** `/pausar serie` no Telegram, ou
  `systemctl --user disable --now microauto-ciclo.timer`.
- **Backup:** a pasta `series/` é tudo (bíblia, memória, episódios). Copie para fora da VPS de vez em
  quando, por exemplo com `rsync -a series/ <seu-computador>:backup-microauto/`.
- **Disco:** as versões não escolhidas ficam em `series/<serie>/episodios/epNN/pNN/`. Depois de publicar,
  apague as pastas de episódios antigos se o disco apertar (a memória da série fica em `memoria.json`).
- **Atualizar o kit:** `git pull && .venv/bin/python -m pytest tests -q`.

## Segurança

- O `.env` fica com permissão 600 e fora do git. Nunca cole uma chave no chat.
- O bot só obedece o chat do `.env`; qualquer outra conversa é ignorada.
- O Kling vem desligado (teto 0). O AL5 só liga depois da promoção ou com `--forcar`.
