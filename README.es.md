# microdramas-auto

[![microdramas-auto: novela todos los días en tu VPS](guia/assets/banner-es.jpg)](https://inematds.github.io/microdramas-auto/guia/es/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## 📖 Guía de uso

Guía completa (landing + cómo empezar, sin programar): **https://inematds.github.io/microdramas-auto/guia/es/**

Construir cada fase desde cero: [PLAYBOOK.md](PLAYBOOK.md) (en portugués).

## Qué es

Quieres publicar una novela corta para el celular **todos los días**, pero no tienes tiempo de producir cada
episodio. **microdramas-auto** es un kit gratuito que corre en una VPS común, sin tarjeta de video. Tú
conversas la serie con el chat hasta aprobar la biblia. Después el kit escribe, genera, elige las versiones y monta
cada episodio solo, y **se detiene esperando tu "aprobado"** en Telegram (nivel AL4). Cuando ya
acierta lo que tú aprobarías, pasa a publicar, medir la audiencia y ajustar el rumbo dentro de las reglas de la
serie, y solo te llama cuando algo se sale de lo normal (nivel AL5).

Necesitas: una VPS Linux (2 vCPU, 4 GB), Claude Code con tu suscripción, una clave gratuita de Agnes
y un bot de Telegram propio. El estilo realista usa Kling, que cobra crédito y viene desactivado.

## Cómo empezar (sin programar)

Abre Claude Code en tu VPS (o en tu computadora) y pega:

> Lee el repositorio https://github.com/inematds/microdramas-auto (README, VPS.md, ESTILOS.md y PLAYBOOK.md). Clona el kit en esta máquina, ejecuta `python3 microauto.py checar` y dime en lenguaje simple qué falta instalar y qué cuentas necesito crear. No instales nada ni crees cuentas antes de mi sí. Con mi sí, sigue VPS.md hasta el paso 5 y después abre conmigo la sala de ideas (PLAYBOOK, fase F2) para mi primera serie.

## Los niveles de autonomía

| | Quién elige las versiones | Quién aprueba | Quién publica | Quién decide el rumbo |
|---|---|---|---|---|
| AL3 (estudio manual) | tú | tú | tú | tú |
| **AL4** (este kit, estándar) | el crítico | **tú, ~5 min por episodio** | tú | tú |
| **AL5** (después de la promoción) | el crítico | el crítico, si todo está en verde | el kit | el kit, dentro de la biblia |

El AL5 solo se activa después de 10 episodios aprobados, 90% de ellos sin notas y ningún guion rechazado
(`microauto.py promocao`). Cualquier duda del crítico te devuelve el episodio a ti.

## El proceso, de principio a fin

Leyenda: 🧠 tú · 💬 tú + chat · ⚙️ el kit solo (timer) · 📱 tú por Telegram

| # | Paso | Comando | Quién |
|---|---|---|---|
| 1 | Instalar en la VPS | `bash deploy/install.sh` | 🧠 |
| 2 | Claves en el `.env`, login de Claude Code | VPS.md, pasos 3–4 | 🧠 |
| 3 | Verificar | `python3 microauto.py checar` | 🧠 |
| 4 | Elegir el estilo (ilustrado, animado, realista) | ESTILOS.md | 🧠 |
| 5 | Sala de ideas: abrir y conversar | `microauto.py ideias <serie> --tema "..."` y `microauto.py ideias <serie> "mensaje"` | 💬 |
| 6 | Aprobar la biblia | `microauto.py biblia <serie> <propuesta>` | 🧠 |
| 7 | Activar los timers | `systemctl --user enable --now microauto-ciclo.timer microauto-telegram.timer microauto-resumo.timer` | 🧠 |
| 8 | Reparto, guion, generación, elección y montaje del episodio | `microauto.py ciclo <serie>` (timer, cada hora) | ⚙️ |
| 9 | Ver y aprobar, o anotar un plano | `/ver`, `/aprovar`, `/nota`, `/escolher` | 📱 |
| 10 | Rehacer solo el plano anotado | el próximo ciclo | ⚙️ |
| 11 | Publicar el episodio aprobado (en AL4) | tu uploader | 🧠 |
| 12 | Ver si ya se puede pasar al AL5 | `microauto.py promocao <serie>` | 🧠 |
| 13 | Configurar publicación y medición y activar el AL5 | `config.json → al5`, `microauto.py al5 <serie>` | 🧠 |
| 14 | Publicar, medir en 24 h y ajustar el ep+2 | el ciclo, en AL5 | ⚙️ |
| 15 | Alertas en la excepción y resumen a las 8 h | Telegram | 📱 |
| 16 | Fin de la temporada: nueva sala de ideas | paso 5 | 💬 |

## Qué hay aquí

| Archivo | Qué es |
|---|---|
| `microauto.py` | el comando único (`--help` lista todo) |
| `auto/ideias.py` | F2, sala de ideas y crítico de las propuestas por reglas |
| `auto/fases.py` | F3–F7, cada una con la prueba que bloquea la siguiente; el verificador de guion |
| `auto/estilos.py` | los 3 estilos y qué motor usa cada plano |
| `auto/provedores.py` | Agnes, Kling, edge-tts y ffmpeg, con las trampas medidas |
| `auto/al4.py` · `auto/al5.py` | el automático, la aprobación, las notas, la promoción, la publicación, la medición y el director de temporada |
| `auto/alertas.py` | las alertas y los filtros |
| `auto/telegram.py` | aprobar y anotar desde el celular |
| `deploy/` | instalador y timers de systemd |
| `PLAYBOOK.md` | fase por fase: prompt para construir, puntos importantes, área crítica, herramientas y prueba |
| `ESTILOS.md` · `VPS.md` | estilos y herramientas; correr en una VPS |

## Cuánto cuesta

- **Ilustrado y animado:** cero por episodio (Agnes gratis con clave propia, edge-tts, ffmpeg). Tú
  pagas la VPS (desde ~US$ 5/mes) y el plan de Claude.
- **Realista:** + Kling, ~30 créditos por clip de 5 s (720p, sin sonido, medido el 30/11/2026), de 1 a 3
  clips por episodio, siempre dentro del tope diario que tú defines.

## Instalación técnica y pruebas

Python 3.10+ (solo biblioteca estándar en el núcleo), ffmpeg, edge-tts, Claude Code. Linux.

```bash
python3 -m pytest tests -q        # 35 testes: fases, verificador, crítico, AL4, AL5, alertas, Telegram,
                                  # e câmera + montagem com o ffmpeg de verdade. Sem rede, sem placa, sem crédito.
```

**Ensayo real (03/12/2026):** un episodio completo en el estilo animado, de la sala de ideas al montaje, con Claude Code, Agnes y edge-tts → 13 planos, 86 s, 26 imágenes, 3 clips animados, 0 créditos. Generación en 14 min, selección en 2 minutos y medio, montaje en 47 s (en una máquina más potente que un VPS común). El crítico dejó 3 planos para revisión humana. Límites observados: una escena del pasado mostró al personaje con la edad actual y dos escenas heredaron el fondo liso del retrato.

Las pruebas reemplazan el LLM, la imagen, la voz, la publicación, la medición y Telegram por simulaciones. La instalación corrió en un VPS Ubuntu 24.04 ya en uso, como root, en 1 min 34 s (03/12/2026). Aún no probado por nosotros: el ciclo automático de punta a punta con la aprobación real por Telegram (el episodio salió fase por fase, a mano), un episodio generado dentro del VPS, la instalación en un VPS nuevo con usuario común y los temporizadores encendidos durante días.

## Origen

Nació de [motor-microdramas](https://github.com/inematds/motor-microdramas) (memoria narrativa y
modo estudio, AL3) y de [estudio-drama-local](https://github.com/inematds/estudio-drama-local) (qué ruta
cabe en tu PC). Dónde publicar la serie: [drama-ia-onde-publicar](https://github.com/inematds/drama-ia-onde-publicar).

## Licencia

MIT.
