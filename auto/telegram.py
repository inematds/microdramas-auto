"""Telegram: você aprova e anota do celular. Bot SEU (crie com o @BotFather), token e chat no .env.

Comandos (só do chat configurado; qualquer outro é ignorado):
  /status [serie]                       séries, nível e o que espera você
  /ver <serie> <ep>                     manda o episódio em vídeo
  /aprovar <serie> <ep>                 aprova (a memória da série aprende o episódio)
  /nota <serie> <ep> <plano> <texto>    refaz só aquele plano com a nota
  /escolher <serie> <ep> <plano> <n>    usa a versão n daquele plano
  /pausar <serie>   /seguir <serie>     para e retoma o automático
"""
import json, os, urllib.parse, urllib.request, uuid
from pathlib import Path

from . import base
from .base import ler, gravar, config, estado, mexer
from . import al4

API = {'fn': None}     # os testes trocam por uma função falsa: fn(metodo, dados, arquivo) -> dict


def _cred():
    from .provedores import carregar_env
    carregar_env()
    c = config()['telegram']
    return os.environ.get(c['token_env']), os.environ.get(c['chat_env'])


def _chamar(metodo, dados=None, arquivo=None):
    if API['fn']:
        return API['fn'](metodo, dados or {}, arquivo)
    tok, _ = _cred()
    url = f'https://api.telegram.org/bot{tok}/{metodo}'
    if not arquivo:
        corpo = urllib.parse.urlencode(dados or {}).encode()
        return json.loads(urllib.request.urlopen(url, data=corpo, timeout=60).read())
    lim = uuid.uuid4().hex
    partes = []
    for k, v in (dados or {}).items():
        partes.append(f'--{lim}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    campo, caminho = arquivo
    partes.append(f'--{lim}\r\nContent-Disposition: form-data; name="{campo}"; filename="{Path(caminho).name}"\r\n'
                  f'Content-Type: video/mp4\r\n\r\n'.encode() + Path(caminho).read_bytes() + b'\r\n')
    partes.append(f'--{lim}--\r\n'.encode())
    req = urllib.request.Request(url, data=b''.join(partes),
                                 headers={'Content-Type': f'multipart/form-data; boundary={lim}'})
    return json.loads(urllib.request.urlopen(req, timeout=300).read())


def responder(chat, texto):
    _chamar('sendMessage', {'chat_id': chat, 'text': texto[:3900]})


def series():
    S = base.SERIES
    return sorted(p.name for p in S.iterdir() if (p / 'biblia.json').exists()) if S.exists() else []


def tratar(texto, chat):
    """Executa um comando e devolve a resposta (texto)."""
    partes = texto.strip().split(maxsplit=4)
    cmd, args = partes[0].split('@')[0].lower(), partes[1:]
    try:
        if cmd == '/status':
            linhas = []
            for sid in ([args[0]] if args else series()):
                e = estado(sid)
                esp = [n for n, x in e['episodios'].items() if x['status'] in ('aguardando', 'nota')]
                linhas.append(f'{sid}: {e.get("nivel")}{" PAUSADA" if e.get("pausado") else ""} · '
                              f'esperando você: {", ".join(esp) or "nada"}')
            return '\n'.join(linhas) or 'nenhuma série'
        sid = args[0]
        if cmd == '/pausar':
            mexer(sid, lambda e: e.update({'pausado': True}))
            return f'{sid} pausada'
        if cmd == '/seguir':
            mexer(sid, lambda e: e.update({'pausado': False, 'falhas_seguidas': 0}))
            return f'{sid} seguindo'
        ep = int(args[1])
        if cmd == '/ver':
            mp4 = estado(sid)['episodios'][str(ep)].get('mp4')
            _chamar('sendVideo', {'chat_id': chat, 'caption': f'{sid} ep {ep}'}, ('video', mp4))
            return ''
        if cmd == '/aprovar':
            al4.aprovar(sid, ep)
            return f'{sid} ep {ep} aprovado'
        if cmd == '/nota':
            al4.nota(sid, ep, args[2], args[3] if len(args) > 3 else '')
            return f'nota no {args[2]}: refaço no próximo ciclo'
        if cmd == '/escolher':
            al4.nota(sid, ep, args[2], 'escolha sua', escolha=int(args[3]))
            return f'versão {args[3]} no {args[2]}'
    except (IndexError, ValueError, KeyError) as e:
        return f'não entendi ({e}). Veja /status e o formato no README.'
    return 'comandos: /status /ver /aprovar /nota /escolher /pausar /seguir'


def escutar_uma_vez():
    """Lê os comandos novos (long polling curto). O timer de comandos chama a cada minuto."""
    _, chat_ok = _cred()
    base.SERIES.mkdir(parents=True, exist_ok=True)
    p = base.SERIES / '.telegram-offset.json'
    off = ler(p, {'offset': 0})['offset']
    r = _chamar('getUpdates', {'offset': off, 'timeout': 20})
    n = 0
    for u in r.get('result', []):
        off = u['update_id'] + 1
        m = u.get('message') or {}
        chat = str((m.get('chat') or {}).get('id', ''))
        if chat != str(chat_ok) or not m.get('text', '').startswith('/'):
            continue                                  # só o seu chat manda no estúdio
        resp = tratar(m['text'], chat)
        if resp:
            responder(chat, resp)
        n += 1
    gravar(p, {'offset': off})
    return n
