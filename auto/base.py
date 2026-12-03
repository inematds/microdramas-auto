"""Base: caminhos, estado da série, config e a LLM (claude -p pela assinatura, nunca API).

Tudo que conversa com fora (LLM, motor, publicação, métricas, aviso) entra por uma função
trocável, para os testes rodarem sem rede, sem placa e sem gastar nada.
"""
import json, os, subprocess, threading, time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_venv = str(RAIZ / '.venv' / 'bin')           # o edge-tts do kit vale mesmo rodando fora dos timers
if os.path.isdir(_venv) and _venv not in os.environ.get('PATH', '').split(':'):
    os.environ['PATH'] = _venv + ':' + os.environ.get('PATH', '')
SERIES = Path(os.environ.get('MICROAUTO_SERIES', RAIZ / 'series'))
_trava = threading.RLock()

CONFIG_PADRAO = {
    'llm': {'comando': 'claude', 'modelo': 'sonnet', 'timeout_s': 600},
    'provedores': {
        'agnes_url': 'https://apihub.agnes-ai.com/v1',   # chave em AGNES_API_KEY (arquivo .env, nunca no git)
        'agnes_modelo_imagem': 'agnes-image-2.1-flash',
        'kling_cli': 'kling',                             # CLI oficial, logada na sua conta
        'voz': 'edge-tts',                                # grátis, sem placa; troque por outro comando
        'vozes_femininas': ['pt-BR-FranciscaNeural', 'pt-BR-ThalitaMultilingualNeural'],
        'vozes_masculinas': ['pt-BR-AntonioNeural'],
        'alturas': ['+0Hz', '-12Hz', '+10Hz', '-22Hz'],      # mesma voz, altura diferente = outro personagem
    },
    'telegram': {'token_env': 'MICROAUTO_TELEGRAM_TOKEN', 'chat_env': 'MICROAUTO_TELEGRAM_CHAT'},
    'al4': {
        'tentativas_por_fase': 2,        # fase que não passa no teste é refeita até aqui; depois vira alerta
        'versoes_por_plano': 2,
        'confianca_minima': 0.6,         # crítico abaixo disso: o plano vai para você decidir
        'episodios_por_ciclo': 1,
    },
    'promocao_al5': {                    # quando o AL4 já acerta o que você aprovaria
        'episodios_minimos': 10,
        'aprovados_sem_nota_min': 0.9,
        'contradicoes_max': 0,
    },
    'al5': {
        'publicar': 'echo',              # comando que recebe <mp4> <titulo> (seu uploader); 'echo' = ensaio
        'canal': 'lives8',
        'medir_depois_h': 24,
    },
    'tetos': {
        'creditos_kling_dia': 0,         # 0 = Kling desligado no automático
        'episodios_dia': 1,
        'refazer_por_plano': 3,
    },
    'alertas': {
        'severidade_minima': 'aviso',    # info < aviso < critico
        'silencio': [23, 7],             # fora do crítico, nada entre 23h e 7h (vai no resumo)
        'repetir_depois_h': 12,          # mesma chave não repete antes disso
        'max_por_dia': 5,
        'retencao_queda': 0.25,          # queda relativa contra a média dos últimos episódios
        'falhas_seguidas': 3,
    },
}


def pasta(sid):
    p = SERIES / sid
    p.mkdir(parents=True, exist_ok=True)
    return p


def ler(p, padrao=None):
    p = Path(p)
    if not p.exists():
        return padrao
    return json.loads(p.read_text())


def gravar(p, dado):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(dado, ensure_ascii=False, indent=1))
    tmp.replace(p)
    return p


def mesclar(base, extra):
    out = dict(base)
    for k, v in (extra or {}).items():
        out[k] = mesclar(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def config(sid=None):
    c = mesclar(CONFIG_PADRAO, ler(RAIZ / 'config.json', {}))
    if sid:
        c = mesclar(c, ler(SERIES / sid / 'config.json', {}))
    return c


def estado(sid):
    return ler(SERIES / sid / 'estado.json', {'nivel': 'AL4', 'episodios': {}, 'historico': []})


def mexer(sid, fn):
    """Lê, altera e grava o estado da série sob trava (o laço e os comandos podem rodar juntos)."""
    with _trava:
        e = estado(sid)
        r = fn(e)
        gravar(pasta(sid) / 'estado.json', e)
        return r


def registrar(sid, evento, **dados):
    linha = {'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'evento': evento, **dados}
    with open(pasta(sid) / 'diario.jsonl', 'a') as f:
        f.write(json.dumps(linha, ensure_ascii=False) + '\n')
    return linha


def extrair_json(txt):
    t = txt.strip()
    if '```' in t:
        partes = t.split('```')
        t = max(partes[1::2], key=len)
        t = t.split('\n', 1)[1] if t.lstrip().startswith(('json', 'JSON')) else t
    ini = min([i for i in (t.find('{'), t.find('[')) if i >= 0], default=0)
    fim = max(t.rfind('}'), t.rfind(']'))
    return json.loads(t[ini:fim + 1])


def llm_claude(prompt, modelo=None):
    """claude -p pela assinatura. Nunca API."""
    c = config()['llm']
    cmd = [c['comando'], '-p', '--model', modelo or c['modelo'], '--output-format', 'text']
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=c['timeout_s'])
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError('llm falhou: ' + (r.stderr or r.stdout)[-300:])
    return r.stdout


LLM = {'fn': llm_claude}      # os testes trocam por uma função falsa


def llm(prompt, modelo=None):
    return LLM['fn'](prompt, modelo)
