"""Provedores: imagem, vídeo, voz e montagem. Cada armadilha medida mora aqui, nunca no núcleo.

  agnes_imagem   agnes-image-2.1-flash (grátis, chave própria)      — todos os estilos
  agnes_video    agnes-video-2.5-flash, keyframe (grátis)          — estilo animado
  kling_video    Kling pela CLI oficial, GASTA crédito             — estilo realista, com teto diário
  voz            edge-tts (grátis, sem placa de vídeo)             — uma voz por personagem
  camera         ffmpeg: zoom/pan/tremor sobre a imagem parada     — todo plano com fala
  montar         ffmpeg: planos + vozes + legenda → episódio 9:16

Origem: motor-microdramas/motor/provedores.py (inematds, MIT), medições de 30/11/2026.
Nenhuma chave no código: AGNES_API_KEY vem do ambiente ou do .env na raiz do kit.
"""
import base64, json, math, os, re, shutil, subprocess, time, urllib.error, urllib.request
from pathlib import Path

from .base import RAIZ, config

NEGATIVO = ('text, captions, letters, watermark, speech bubble, extra fingers, deformed face, '
            'morphing face, flicker, duplicate person')
W, H = 1080, 1920


def carregar_env():
    """Lê o .env da raiz do kit para o ambiente (sem sobrescrever o que já existe). Nunca imprime valores."""
    p = RAIZ / '.env'
    if p.exists():
        for linha in p.read_text().splitlines():
            linha = linha.strip()
            if linha and not linha.startswith('#') and '=' in linha:
                k, v = linha.split('=', 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def chave_agnes():
    carregar_env()
    v = os.environ.get('AGNES_API_KEY')
    if not v:
        raise RuntimeError('AGNES_API_KEY não encontrada: crie a chave grátis em https://agnes-ai.com/campaign '
                           'e grave AGNES_API_KEY=<sua chave> no arquivo .env na raiz do kit')
    return v


def _post(url, body, headers, timeout=400):
    r = urllib.request.Request(url, data=json.dumps(body).encode())
    for k, v in headers.items():
        r.add_header(k, v)
    r.add_header('Content-Type', 'application/json')
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())


def _get(url, headers, timeout=120):
    r = urllib.request.Request(url)
    for k, v in headers.items():
        r.add_header(k, v)
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())


def _baixar(url, dest, timeout=300):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    Path(dest).write_bytes(urllib.request.urlopen(req, timeout=timeout).read())
    return dest


def data_uri(arq):
    mime = 'image/jpeg' if str(arq).lower().endswith(('.jpg', '.jpeg')) else 'image/png'
    return f'data:{mime};base64,' + base64.b64encode(Path(arq).read_bytes()).decode()


def ffmpeg(*args):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, args)], check=True)


def dur(arq):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(arq)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


# ------------------------------------------------------------------ imagem
def agnes_imagem(dest, prompt, refs=None, size='736x1312', tentativas=6):
    """Medido: prompt em INGLÊS (português cai no filtro → 400); `size` em pixels (o `ratio` é ignorado
    com referência); no máximo 2 referências; ~1 em 3 pedidos dá 503 → espera e tenta de novo."""
    url = config()['provedores']['agnes_url'] + '/images/generations'
    body = {'model': config()['provedores']['agnes_modelo_imagem'], 'prompt': prompt, 'size': size,
            'extra_body': {'response_format': 'url'}}
    if refs:
        body['extra_body']['image'] = [data_uri(r) for r in refs[:2] if Path(str(r)).exists()]
    h = {'Authorization': 'Bearer ' + chave_agnes()}
    for t in range(1, tentativas + 1):
        try:
            d = _post(url, body, h)
            return _baixar(d['data'][0]['url'], dest, 180)
        except urllib.error.HTTPError as e:
            time.sleep(70 if e.code == 429 else 5 * t)
        except Exception:
            time.sleep(5 * t)
    return None


# ------------------------------------------------------------------ vídeo
def agnes_video(dest, imagem, prompt, seg=5, tentativas=4):
    """keyframe, seconds 4..12 (texto), 720P; 5 pedidos/min; não aceita aspect_ratio (segue a imagem)."""
    base_url = config()['provedores']['agnes_url'] + '/videos'
    h = {'Authorization': 'Bearer ' + chave_agnes()}
    jpg = Path(str(dest) + '.kf.jpg')
    ffmpeg('-i', imagem, '-q:v', '3', jpg)
    body = {'model': 'agnes-video-2.5-flash', 'prompt': f'{prompt} Avoid: {NEGATIVO}.', 'mode': 'keyframe',
            'seconds': str(int(min(12, max(4, math.ceil(seg - 0.1))))), 'n': 1, 'size': '720P',
            'first_frame': data_uri(jpg)}
    vid = None
    for t in range(1, tentativas + 1):
        try:
            d = _post(base_url, body, h, timeout=300)
            vid = d.get('id') or d.get('task_id') or d.get('video_id')
            break
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return None
            time.sleep(70 if e.code == 429 else 30 * t)
        except Exception:
            time.sleep(6 * t)
    if not vid:
        return None
    t0 = time.time()
    while time.time() - t0 < 1800:
        time.sleep(15)
        try:
            d = _get(f'{base_url}/{vid}', h)
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return None
            continue
        except Exception:
            continue
        if d.get('status') == 'completed':
            u = (d.get('video_url') or d.get('url') or (d.get('metadata') or {}).get('url')
                 or (d.get('data') or [{}])[0].get('url'))
            return _baixar(u, dest, 600) if u else None
        if d.get('status') == 'failed':
            return None
    return None


CREDITOS_KLING_POR_S = 6      # kling-video-v3_0, 720p, sem som — MEDIDO 30/11/2026 (6 clipes de 5 s = 180)


def kling_video(dest, imagem, prompt, seg=5):
    """GASTA CRÉDITO. Quem chama confere o teto diário antes (fases.Gerar). Guarda a resposta crua
    ANTES de ler: o pedido já foi cobrado e o id não pode se perder."""
    seg = max(3, min(15, round(seg)))
    cmd = [config()['provedores']['kling_cli'], 'image_to_video', '--model', 'kling-video-v3_0',
           '--image', str(imagem), '--duration', str(seg), '--resolution', '720p', '--enable_audio', 'false',
           '--poll', '900', f'{prompt} Avoid: {NEGATIVO}.']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1100)
    bruto = Path(str(dest) + '.kling.json')
    bruto.write_text(r.stdout + ('\n' + r.stderr if r.stderr else ''))
    urls = (re.findall(r'"url_without_watermark":\s*"([^"]+\.mp4[^"]*)"', r.stdout)
            or re.findall(r'"url":\s*"([^"]+\.mp4[^"]*)"', r.stdout))
    return _baixar(urls[0], dest, 600) if urls else None


# ------------------------------------------------------------------ voz
def voz(dest, texto, voz_id, tom=None):
    """edge-tts: grátis e roda em qualquer VPS. `tom` muda ritmo e altura (versões da mesma fala)."""
    ajuste = {'contida': ['--rate=-10%', '--pitch=-4Hz'], 'intensa': ['--rate=+8%', '--pitch=+6Hz'],
              'educada': ['--rate=-4%']}.get(tom, [])
    voz_id, _, altura = voz_id.partition('|')          # 'pt-BR-FranciscaNeural|-12Hz'
    if altura and altura != '+0Hz' and not any(x.startswith('--pitch') for x in ajuste):
        ajuste = ajuste + [f'--pitch={altura}']
    mp3 = Path(str(dest) + '.mp3')
    cmd = [config()['provedores']['voz'], '--voice', voz_id, *ajuste, '--text', texto, '--write-media', str(mp3)]
    for t in range(1, 4):
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if r.returncode == 0 and mp3.exists() and mp3.stat().st_size:
            break
        if t == 3 or '403' in r.stderr:            # 403 = cliente velho (medido: 7.2.8 falha, 7.4.2 funciona)
            mp3.unlink(missing_ok=True)
            motivo = (r.stderr.strip().splitlines() or ['sem mensagem'])[-1][:160]
            dica = ' Atualize: .venv/bin/pip install -U edge-tts' if '403' in r.stderr else ''
            raise RuntimeError(f'edge-tts falhou: {motivo}.{dica}')
        time.sleep(4 * t)
    ffmpeg('-i', mp3, '-ar', '44100', '-ac', '1', dest)
    mp3.unlink(missing_ok=True)
    return dest


def longa_demais(arq, texto):
    """Voz que divagou (repetiu, inventou palavras): dura muito mais do que o texto pede."""
    return P['dur'](arq) > 2.5 + 1.1 * len(texto.split())


# ------------------------------------------------------------------ câmera e montagem
_MOV = {
    'aproxima': "z='min(zoom+0.0009,1.18)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    'afasta': "z='if(eq(on,0),1.18,max(zoom-0.0009,1))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
    'pan-esquerda': "z=1.15:x='(iw-iw/zoom)*(1-on/{n})':y='ih/2-(ih/zoom/2)'",
    'pan-direita': "z=1.15:x='(iw-iw/zoom)*on/{n}':y='ih/2-(ih/zoom/2)'",
    'tremor': "z=1.1:x='iw/2-(iw/zoom/2)+4*sin(on/2)':y='ih/2-(ih/zoom/2)+3*cos(on/3)'",
    'parado': "z=1.0:x=0:y=0",
}


def camera(dest, imagem, seg, movimento='aproxima', fps=30):
    """Movimento de câmera em código sobre a imagem parada: grátis e o rosto não muda."""
    n = max(1, int(seg * fps))
    mov = _MOV.get(movimento, _MOV['aproxima']).format(n=n)
    ffmpeg('-loop', '1', '-i', imagem, '-vf',
           f'scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},'
           f'zoompan={mov}:d={n}:s={W}x{H}:fps={fps},format=yuv420p',
           '-t', f'{seg:.2f}', '-r', fps, '-c:v', 'libx264', '-preset', 'veryfast', dest)
    return dest


def _srt_tempo(s):
    ms = int(round(s * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def montar(dest, trechos, legenda=True):
    """trechos: [{'video': mp4, 'audio': wav|None, 'texto': str|None, 'seg': float}] → episódio 9:16."""
    dest = Path(dest)
    tmp = dest.parent / (dest.stem + '-partes')
    tmp.mkdir(parents=True, exist_ok=True)
    partes, srt, t = [], [], 0.0
    for i, tr in enumerate(trechos):
        p = tmp / f'{i:03d}.mp4'
        seg = tr['seg']
        entrada = ['-stream_loop', '-1', '-i', tr['video']]
        if tr.get('audio'):
            ffmpeg(*entrada, '-i', tr['audio'], '-map', '0:v', '-map', '1:a', '-vf',
                   f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,format=yuv420p',
                   '-af', 'apad', '-t', f'{seg:.2f}', '-c:v', 'libx264', '-preset', 'veryfast', '-c:a', 'aac',
                   '-ar', '44100', '-ac', '2', p)
        else:
            ffmpeg(*entrada, '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-map', '0:v', '-map', '1:a', '-vf',
                   f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,format=yuv420p',
                   '-t', f'{seg:.2f}', '-c:v', 'libx264', '-preset', 'veryfast', '-c:a', 'aac', p)
        if tr.get('texto'):
            srt.append(f'{len(srt) + 1}\n{_srt_tempo(t)} --> {_srt_tempo(t + seg)}\n{tr["texto"]}\n')
        partes.append(p)
        t += seg
    lista = tmp / 'lista.txt'
    lista.write_text(''.join(f"file '{p.name}'\n" for p in partes))
    bruto = tmp / 'bruto.mp4'
    ffmpeg('-f', 'concat', '-safe', '0', '-i', lista, '-c', 'copy', bruto)
    if legenda and srt:
        s = dest.with_suffix('.srt')
        s.write_text('\n'.join(srt))
        estilo = 'FontSize=13,Bold=1,Outline=2,MarginV=90,Alignment=2'
        ffmpeg('-i', bruto, '-vf', f"subtitles={s}:force_style='{estilo}'", '-c:a', 'copy', dest)
    else:
        shutil.copy(bruto, dest)
    shutil.rmtree(tmp, ignore_errors=True)
    return dest


# ------------------------------------------------------------------ registro trocável (testes)
P = {'imagem': agnes_imagem, 'agnes': agnes_video, 'kling': kling_video, 'voz': voz,
     'camera': camera, 'montar': montar, 'dur': dur}
