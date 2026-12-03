# microdramas-auto

[![microdramas-auto: a new soap opera every day on your VPS](guia/assets/banner-en.jpg)](https://inematds.github.io/microdramas-auto/guia/en/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## 📖 User guide

Full guide (landing + how to get started, no coding required): **https://inematds.github.io/microdramas-auto/guia/en/**

Build each phase from scratch: [PLAYBOOK.md](PLAYBOOK.md) (in Portuguese).

## What it is

You want to publish a short soap opera for mobile phones **every day**, but you don't have time to produce each episode. **microdramas-auto** is a free kit that runs on an ordinary VPS, with no graphics card. You discuss the series with the chat until you approve the bible. After that, the kit writes, generates, picks the versions and assembles each episode on its own, and **stops to wait for your "approved"** on Telegram (level AL4). Once it already gets right what you would approve, it starts publishing, measuring the audience and adjusting course within the series' rules, and only calls you when something goes out of the ordinary (level AL5).

You need: a Linux VPS (2 vCPU, 4 GB), Claude Code with your subscription, a free Agnes key, and a Telegram bot of your own. The realistic style uses Kling, which charges credits and comes turned off.

## How to get started (no coding)

Open Claude Code on your VPS (or on your computer) and paste:

> Read the repository https://github.com/inematds/microdramas-auto (README, VPS.md, ESTILOS.md and PLAYBOOK.md). Clone the kit onto this machine, run `python3 microauto.py checar` and tell me in plain language what is missing to install and which accounts I need to create. Do not install anything or create any account before my yes. With my yes, follow VPS.md up to step 5 and then open the ideas room with me (PLAYBOOK, phase F2) for my first series.

## The autonomy levels

| | Who picks the versions | Who approves | Who publishes | Who decides the direction |
|---|---|---|---|---|
| AL3 (manual studio) | you | you | you | you |
| **AL4** (this kit, default) | the critic | **you, ~5 min per episode** | you | you |
| **AL5** (after promotion) | the critic | the critic, if everything is green | the kit | the kit, within the bible |

AL5 only turns on after 10 approved episodes, 90% of them with no notes and no script blocked (`microauto.py promocao`). Any doubt from the critic sends the episode back to you.

## The process, from start to finish

Legend: 🧠 you · 💬 you + chat · ⚙️ the kit on its own (timer) · 📱 you via Telegram

| # | Step | Command | Who |
|---|---|---|---|
| 1 | Install on the VPS | `bash deploy/install.sh` | 🧠 |
| 2 | Keys in `.env`, Claude Code login | VPS.md, steps 3–4 | 🧠 |
| 3 | Check | `python3 microauto.py checar` | 🧠 |
| 4 | Choose the style (illustrated, animated, realistic) | ESTILOS.md | 🧠 |
| 5 | Ideas room: open and chat | `microauto.py ideias <serie> --tema "..."` and `microauto.py ideias <serie> "mensagem"` | 💬 |
| 6 | Approve the bible | `microauto.py biblia <serie> <proposta>` | 🧠 |
| 7 | Turn on the timers | `systemctl --user enable --now microauto-ciclo.timer microauto-telegram.timer microauto-resumo.timer` | 🧠 |
| 8 | Cast, script, generation, selection and assembly of the episode | `microauto.py ciclo <serie>` (timer, every hour) | ⚙️ |
| 9 | Watch and approve, or leave a note on a shot | `/ver`, `/aprovar`, `/nota`, `/escolher` | 📱 |
| 10 | Redo only the annotated shot | the next cycle | ⚙️ |
| 11 | Publish the approved episode (in AL4) | your uploader | 🧠 |
| 12 | Check whether it is ready for AL5 | `microauto.py promocao <serie>` | 🧠 |
| 13 | Configure publishing and measurement and turn on AL5 | `config.json → al5`, `microauto.py al5 <serie>` | 🧠 |
| 14 | Publish, measure at 24 h and adjust ep+2 | the cycle, in AL5 | ⚙️ |
| 15 | Alerts on exceptions and summary at 8 am | Telegram | 📱 |
| 16 | End of season: new ideas room | step 5 | 💬 |

## What's in here

| File | What |
|---|---|
| `microauto.py` | the single command (`--help` lists everything) |
| `auto/ideias.py` | F2, ideas room and rule-based critic of the proposals |
| `auto/fases.py` | F3–F7, each with the test that blocks the next one; the script verifier |
| `auto/estilos.py` | the 3 styles and which engine each shot uses |
| `auto/provedores.py` | Agnes, Kling, edge-tts and ffmpeg, with the measured pitfalls |
| `auto/al4.py` · `auto/al5.py` | the automation, approval, notes, promotion, publishing, measurement and the season director |
| `auto/alertas.py` | the alerts and the filters |
| `auto/telegram.py` | approve and annotate from your phone |
| `deploy/` | installer and systemd timers |
| `PLAYBOOK.md` | phase by phase: prompt to build, key points, critical area, tools and test (in Portuguese) |
| `ESTILOS.md` · `VPS.md` | styles and tools; running on a VPS (in Portuguese) |

## How much it costs

- **Illustrated and animated:** zero per episode (free Agnes with your own key, edge-tts, ffmpeg). You pay for the VPS (from ~US$ 5/month) and the Claude plan.
- **Realistic:** + Kling, ~30 credits per 5 s clip (720p, no sound, measured on 11/30/2026), 1 to 3 clips per episode, always within the daily cap you set.

## Technical installation and tests

Python 3.10+ (standard library only in the core), ffmpeg, edge-tts, Claude Code. Linux.

```bash
python3 -m pytest tests -q        # 35 testes: fases, verificador, crítico, AL4, AL5, alertas, Telegram,
                                  # e câmera + montagem com o ffmpeg de verdade. Sem rede, sem placa, sem crédito.
```

**Real run (Dec 3, 2026):** a full episode in the animated style, from the ideas room to the final cut, with Claude Code, Agnes and edge-tts → 13 shots, 86 s, 26 images, 3 animated clips, 0 credits. Generation in 14 min, selection in 2 and a half minutes, assembly in 47 s (on a machine stronger than a typical VPS). The critic left 3 shots for human review. Limits seen: one flashback scene showed the character at her current age and two scenes inherited the plain background of the portrait.

The tests replace the LLM, image, voice, publishing, measurement and Telegram with fakes. The installation ran on an Ubuntu 24.04 VPS already in use, as root, in 1 min 34 s (Dec 3, 2026). Not yet run by us: the end-to-end automatic cycle with real approval through Telegram (the episode was produced phase by phase, by hand), an episode generated inside the VPS, the installation on a brand-new VPS with a regular user, and the timers running for days.

## Origin

It was born from [motor-microdramas](https://github.com/inematds/motor-microdramas) (narrative memory and studio mode, AL3) and from [estudio-drama-local](https://github.com/inematds/estudio-drama-local) (which route fits your PC). Where to publish the series: [drama-ia-onde-publicar](https://github.com/inematds/drama-ia-onde-publicar).

## License

MIT.
