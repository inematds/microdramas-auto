#!/usr/bin/env bash
# Instala o microdramas-auto numa VPS Ubuntu/Debian (sem placa de vídeo). Rode como o usuário que vai operar:
#   bash deploy/install.sh
# Não pede senha de serviço nenhum e não grava chave: as chaves vão no .env, à mão (veja VPS.md).
set -euo pipefail
cd "$(dirname "$0")/.."
KIT="$(pwd)"

echo "== 1/5 pacotes do sistema (ffmpeg, python, node)"
# --no-upgrade e NEEDRESTART_SUSPEND: não mexe no que já está instalado nem reinicia serviço seu (docker, por exemplo)
APT="sudo env DEBIAN_FRONTEND=noninteractive NEEDRESTART_SUSPEND=1 apt-get"
$APT update -qq
$APT install -y -qq --no-upgrade ffmpeg python3 python3-venv python3-pip git curl fonts-dejavu-core
if ! command -v node >/dev/null || [ "$(node -v | cut -c2- | cut -d. -f1)" -lt 18 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && $APT install -y -qq nodejs
fi

echo "== 2/5 ambiente Python do kit (.venv) com edge-tts e pytest"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip edge-tts pytest
mkdir -p "$HOME/.local/bin"
ln -sf "$KIT/.venv/bin/edge-tts" "$HOME/.local/bin/edge-tts"

echo "== 3/5 Claude Code (a LLM, pela sua assinatura) e, se quiser o estilo realista, a CLI do Kling"
if ! command -v claude >/dev/null; then
  if [ -w "$(npm prefix -g)/lib" ]; then npm install -g @anthropic-ai/claude-code
  else sudo npm install -g @anthropic-ai/claude-code; fi      # node do sistema: a pasta global é do root
fi
echo "   depois rode:  claude   e faça o login (uma vez). Kling: veja VPS.md."

echo "== 4/5 .env e testes"
[ -f .env ] || { cp .env.exemplo .env; chmod 600 .env; echo "   criei .env: preencha as chaves (VPS.md, passo 3)"; }
.venv/bin/python -m pytest tests -q

echo "== 5/5 timers do systemd (do seu usuário)"
mkdir -p "$HOME/.config/systemd/user"
for f in deploy/systemd/*; do
  sed "s#@KIT@#$KIT#g" "$f" > "$HOME/.config/systemd/user/$(basename "$f")"
done
systemctl --user daemon-reload
sudo loginctl enable-linger "$USER"     # os timers seguem rodando com você desconectado
echo
echo "Pronto. Falta: preencher o .env, fazer o login do Claude, conferir com"
echo "   .venv/bin/python microauto.py checar"
echo "e ligar os timers (VPS.md, passo 6)."
