"""AL5 — publica sozinho, mede o público e ajusta o rumo dentro da bíblia. Chama você só na exceção.

Só liga depois da promoção (al4.promocao) ou com --forcar seu. Um ciclo:
  1. produz o próximo episódio como no AL4
  2. AUTO-APROVA só se: todas as fases passaram de primeira, nenhum plano inseguro e o teto do dia
     permite. Senão volta a ser AL4 para aquele episódio (alerta: espera você).
  3. publica pelo comando seu (fila do canal); recusa → alerta crítico e para
  4. mede os publicados há mais de N horas (comando seu que devolve JSON); queda de retenção → alerta
  5. diretor de temporada: transforma as métricas em AJUSTE do próximo episódio, só dos tipos
     permitidos (FILTRO); fora disso é barrado e vira alerta
"""
import json, shlex, subprocess, time

from .base import ler, gravar, pasta, mexer, estado, registrar, config, llm, extrair_json
from .alertas import alertar
from . import al4

AJUSTES_PERMITIDOS = {
    'mais_tempo_personagem': 'dar mais cena a um personagem que segura o público',
    'tipo_de_gancho': 'trocar o tipo de gancho do fim (pergunta, ameaça, revelação parcial, virada)',
    'ritmo': 'planos mais curtos ou mais longos',
    'abertura': 'abrir o próximo episódio retomando o gancho anterior em até 3 s',
}

PUBLICAR = {'fn': None}     # trocáveis nos testes
MEDIR = {'fn': None}


def _publicar(sid, mp4, titulo):
    if PUBLICAR['fn']:
        return PUBLICAR['fn'](mp4, titulo)
    cmd = config(sid)['al5']['publicar']
    r = subprocess.run(shlex.split(cmd) + [str(mp4), titulo], capture_output=True, text=True, timeout=1800)
    return r.returncode == 0, (r.stdout + r.stderr)[-300:]


def _medir(sid, ep, info):
    """Comando seu (config al5.medir) que recebe o id publicado e devolve JSON
    {"retencao": 0-1, "views": n, "comentarios": ["..."]}. Sem comando: não mede."""
    if MEDIR['fn']:
        return MEDIR['fn'](ep, info)
    cmd = config(sid)['al5'].get('medir')
    if not cmd:
        return None
    r = subprocess.run(shlex.split(cmd) + [str(info.get('publicado_id', ''))], capture_output=True, text=True,
                       timeout=300)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None


def ligar(sid, forcar=False):
    ok, motivos = al4.promocao(sid)
    if not ok and not forcar:
        raise SystemExit('ainda não: ' + '; '.join(motivos))
    mexer(sid, lambda e: e.update({'nivel': 'AL5'}))
    registrar(sid, 'nivel', para='AL5', forcado=forcar and not ok)
    return True


def _passou_de_primeira(sid, ep):
    linhas = [json.loads(l) for l in (pasta(sid) / 'diario.jsonl').read_text().splitlines() if l.strip()]
    return not any(l.get('evento') == 'fase' and l.get('ep') == ep and l.get('tentativa', 1) > 1 for l in linhas)


def publicados_hoje(e, dia):
    return sum(1 for x in e['episodios'].values() if x.get('publicado_dia') == dia)


def ciclo(sid, agora=None):
    agora = agora or time.time()
    e = estado(sid)
    if e.get('nivel') != 'AL5':
        return al4.ciclo(sid, agora)
    medir(sid, agora)
    feito = al4.ciclo(sid, agora, avisar=False)
    if not feito.startswith(('pronto ep', 'refeito ep')):
        return feito
    ep = int(feito.split()[-1])
    x = estado(sid)['episodios'][str(ep)]
    dia = time.strftime('%Y-%m-%d', time.localtime(agora))
    motivos = []
    if x.get('inseguros'):
        motivos.append('planos inseguros')
    if not _passou_de_primeira(sid, ep):
        motivos.append('fase refeita')
    if publicados_hoje(estado(sid), dia) >= config(sid)['tetos']['episodios_dia']:
        motivos.append('teto de episódios do dia')
    if motivos:
        alertar(sid, 'episodio_pronto', f'ep {ep} espera você ({", ".join(motivos)}): {x["mp4"]}', agora=agora)
        return f'ep {ep} para você'
    al4.aprovar(sid, ep)
    roteiro = ler(pasta(sid) / 'episodios' / f'ep{ep:02d}' / 'roteiro.json', {})
    titulo = f'{ler(pasta(sid) / "biblia.json")["titulo"]} — ep {ep}: {roteiro.get("titulo", "")}'
    ok, saida = _publicar(sid, x['mp4'], titulo)
    if not ok:
        mexer(sid, lambda e: e.update({'pausado': True}))
        alertar(sid, 'publicacao_recusada', f'ep {ep}: {saida}', agora=agora)
        return f'publicação recusada ep {ep}'
    mexer(sid, lambda e: e['episodios'][str(ep)].update(
        {'status': 'publicado', 'publicado_em': agora, 'publicado_dia': dia, 'publicado_id': saida.strip()[-80:]}))
    registrar(sid, 'publicado', ep=ep, titulo=titulo)
    return f'publicado ep {ep}'


# ------------------------------------------------------------------ medição e rumo
def medir(sid, agora=None):
    agora = agora or time.time()
    espera = config(sid)['al5']['medir_depois_h'] * 3600
    e = estado(sid)
    for n, x in e['episodios'].items():
        if x.get('status') == 'publicado' and 'metricas' not in x and agora - x.get('publicado_em', agora) >= espera:
            m = _medir(sid, int(n), x)
            if m:
                mexer(sid, lambda e, n=n, m=m: e['episodios'][n].update({'metricas': m}))
                checar_retencao(sid, int(n), agora)
                diretor_de_temporada(sid, int(n), m)


def checar_retencao(sid, ep, agora=None):
    e = estado(sid)
    serie = [(int(n), x['metricas']['retencao']) for n, x in e['episodios'].items()
             if x.get('metricas', {}).get('retencao') is not None]
    atual = dict(serie).get(ep)
    anteriores = [r for n, r in serie if n < ep][-3:]
    if atual is None or not anteriores:
        return False
    media = sum(anteriores) / len(anteriores)
    queda = (media - atual) / media if media else 0
    if queda >= config(sid)['alertas']['retencao_queda']:
        alertar(sid, 'retencao_queda', f'ep {ep}: retenção {atual:.0%} contra média {media:.0%} (−{queda:.0%})',
                agora=agora)
        return True
    return False


PROMPT_DIRETOR = """Você é diretor de temporada de um microdrama. Métricas do episódio {ep}: {metricas}
Bíblia (regras imutáveis valem acima de tudo): {biblia}
Proponha NO MÁXIMO 2 ajustes para o episódio {prox}, só destes tipos: {tipos}.
Responda JSON: [{{"tipo": "...", "detalhe": "...", "por_que": "métrica que motivou"}}]"""


def filtrar_ajustes(ajustes, biblia):
    """FILTRO: só tipos permitidos e nada que cite mudar uma regra imutável."""
    bons, barrados = [], []
    regras = [r.lower() for r in biblia.get('regras_imutaveis', [])]
    for a in ajustes or []:
        det = (a.get('detalhe') or '').lower()
        if a.get('tipo') not in AJUSTES_PERMITIDOS:
            barrados.append((a, f'tipo "{a.get("tipo")}" não permitido'))
        elif any(p in det for p in ('revelar o segredo', 'mudar a regra', 'trocar o protagonista', 'matar')):
            barrados.append((a, 'mexe numa regra da série'))
        elif any(r and r[:30] in det for r in regras):
            barrados.append((a, 'cita uma regra imutável'))
        else:
            bons.append(a)
    return bons[:2], barrados


def diretor_de_temporada(sid, ep, metricas):
    s = pasta(sid)
    b = ler(s / 'biblia.json')
    try:
        props = extrair_json(llm(PROMPT_DIRETOR.format(
            ep=ep, prox=ep + 2, metricas=json.dumps(metricas, ensure_ascii=False),
            biblia=json.dumps(b, ensure_ascii=False), tipos=json.dumps(AJUSTES_PERMITIDOS, ensure_ascii=False))))
    except Exception:
        return []
    bons, barrados = filtrar_ajustes(props if isinstance(props, list) else [props], b)
    for a, motivo in barrados:
        alertar(sid, 'ajuste_barrado', f'ep {ep + 2}: {a.get("tipo")} — {motivo}')
    for a in bons:
        a['ep'] = ep + 2          # o ep+1 já pode estar pronto; o ajuste entra no seguinte
        b['ajustes'].append(a)
    gravar(s / 'biblia.json', b)
    registrar(sid, 'ajustes', ep=ep + 2, aceitos=len(bons), barrados=len(barrados))
    return bons
