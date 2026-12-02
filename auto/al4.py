"""AL4 — roda sozinho até o episódio pronto e PARA na sua aprovação.

Um ciclo (o timer chama 1x por dia, ou de hora em hora: ele sabe se tem o que fazer):
  pausado?                        → nada
  episódio com nota sua?          → refaz só os planos anotados, remonta, volta a esperar você
  episódio esperando você?        → nada (lembrete depois de 24 h)
  senão                           → próximo episódio: F3..F7, cada fase com teste e tentativas
                                    → "episódio pronto" no Telegram; planos inseguros listados
Falha de fase vira alerta; N falhas seguidas pausam a série (alerta crítico).
"""
import time

from .base import ler, gravar, mexer, estado, registrar, config
from .fases import Ctx, FASES, Elenco, Escolha, Montagem, executar, FaseFalhou, inseguros
from .alertas import alertar
from . import provedores as pv


def _ep_proximo(e, total):
    feitos = [int(n) for n, x in e['episodios'].items() if x['status'] in ('aprovado', 'publicado')]
    n = max(feitos, default=0) + 1
    return n if n <= total else None


def _pendente(e):
    for n, x in sorted(e['episodios'].items(), key=lambda kv: int(kv[0])):
        if x['status'] in ('aguardando', 'nota', 'gerando'):
            return int(n), x
    return None, None


def produzir(sid, ep):
    """Roda F3..F7 para o episódio. Devolve o caminho do mp4. Levanta FaseFalhou."""
    ctx = Ctx(sid, ep)
    for fase in FASES:
        if isinstance(fase, Elenco) and not fase.testar(ctx):
            continue                                   # elenco é feito uma vez por série
        executar(fase, ctx)
    return ctx.epdir / f'ep{ep:02d}.mp4', inseguros(ctx)


def _pronto(sid, ep, mp4, inseg, avisar=True):
    mexer(sid, lambda e: e['episodios'][str(ep)].update(
        {'status': 'aguardando', 'mp4': str(mp4), 'pronto_em': time.time(), 'inseguros': inseg}))
    if avisar:
        alertar(sid, 'episodio_pronto', f'episódio {ep} pronto: {mp4}')
    if inseg and avisar:
        alertar(sid, 'critico_inseguro', f'ep {ep}: planos para você conferir: {", ".join(inseg)}')


def ciclo(sid, agora=None, avisar=True):
    """Um passo do AL4. Devolve o que fez (texto curto) — o timer registra."""
    agora = agora or time.time()
    e = estado(sid)
    if e.get('pausado'):
        return 'pausado'
    ctx0 = Ctx(sid)
    total = int(ctx0.biblia.get('episodios') or 8)
    n, x = _pendente(e)
    if x and x['status'] == 'nota':
        return refazer_notas(sid, n, avisar)
    if x and x['status'] == 'aguardando':
        if agora - x.get('pronto_em', agora) > 24 * 3600:
            alertar(sid, 'aguardando_voce', f'episódio {n} espera a sua aprovação', agora=agora)
        return f'aguardando ep {n}'
    ep = n or _ep_proximo(e, total)
    if ep is None:
        alertar(sid, 'fim_temporada', f'temporada de {total} episódios concluída', agora=agora)
        return 'fim'
    mexer(sid, lambda e: e['episodios'].setdefault(str(ep), {}).update({'status': 'gerando', 'inicio': agora}))
    try:
        mp4, inseg = produzir(sid, ep)
    except FaseFalhou as f:
        def marcar(e):
            e['episodios'][str(ep)]['status'] = 'falhou'
            e['episodios'][str(ep)]['erro'] = str(f)
            e['falhas_seguidas'] = e.get('falhas_seguidas', 0) + 1
            return e['falhas_seguidas']
        seguidas = mexer(sid, marcar)
        if seguidas >= config(sid)['alertas']['falhas_seguidas']:
            mexer(sid, lambda e: e.update({'pausado': True}))
            alertar(sid, 'falhas_seguidas', f'{seguidas} falhas seguidas; série pausada. Última: {f}', agora=agora)
        else:
            alertar(sid, 'fase_falhou', f'ep {ep}: {f}', agora=agora)
        # o próximo ciclo tenta de novo o mesmo episódio
        mexer(sid, lambda e: e['episodios'][str(ep)].update({'status': 'gerando'}))
        return f'falhou ep {ep}'
    mexer(sid, lambda e: e.update({'falhas_seguidas': 0}))
    _pronto(sid, ep, mp4, inseg, avisar)
    return f'pronto ep {ep}'


# ------------------------------------------------------------------ a sua parte
def aprovar(sid, ep):
    """Seu 'aprovado'. A memória da série só aprende o que você aprovou."""
    ctx = Ctx(sid, ep)
    r = ctx.roteiro() or {}
    mem = ctx.memoria()
    mem['episodios'].append({'ep': ep, 'titulo': r.get('titulo'), 'resumo': r.get('resumo'),
                             'gancho_final': r.get('gancho_final')})
    mem['revelados'] += r.get('revela', [])
    gravar(ctx.dir / 'memoria.json', mem)
    teve_nota = mexer(sid, lambda e: bool(e['episodios'][str(ep)].get('notas_total')))
    mexer(sid, lambda e: (e['episodios'][str(ep)].update({'status': 'aprovado', 'aprovado_em': time.time()}),
                          e['historico'].append({'ep': ep, 'sem_nota': not teve_nota,
                                                 'inseguros': len(e['episodios'][str(ep)].get('inseguros', []))})))
    registrar(sid, 'aprovado', ep=ep, sem_nota=not teve_nota)
    return True


def nota(sid, ep, plano, texto, escolha=None):
    """Sua nota num plano ('mais escuro', 'ela olhando a porta') ou a sua escolha de versão (escolha=2)."""
    def f(e):
        x = e['episodios'][str(ep)]
        x.setdefault('notas', {})[plano] = {'texto': texto, 'escolha': escolha}
        x['notas_total'] = x.get('notas_total', 0) + 1
        x['status'] = 'nota'
    mexer(sid, f)
    registrar(sid, 'nota', ep=ep, plano=plano, texto=texto, escolha=escolha)


def refazer_notas(sid, ep, avisar=True):
    """Refaz só os planos anotados: escolha sua → aplica; texto → imagens novas com a nota no prompt."""
    ctx = Ctx(sid, ep)
    x = estado(sid)['episodios'][str(ep)]
    r = ctx.roteiro()
    esc = ler(ctx.epdir / 'escolhas.json', {})
    for pid, n in x.get('notas', {}).items():
        d = ctx.epdir / pid
        if n.get('escolha'):
            esc[pid] = {'img': str(d / f'img-{n["escolha"]}.png'), 'confianca': 1.0, 'quem': 'voce', 'motivo': 'sua'}
            continue
        p = next(p for p in r['planos'] if p['id'] == pid)
        p['prompt_en'] += f' Director note: {n["texto"]}.'
        for img in d.glob('img-*.png'):
            img.unlink()
        esc.pop(pid, None)
    gravar(ctx.epdir / 'roteiro.json', r)
    gravar(ctx.epdir / 'escolhas.json', esc)
    from .fases import Geracao
    try:
        for fase in (Geracao(), Escolha(), Montagem()):
            executar(fase, ctx)
    except FaseFalhou as f:
        alertar(sid, 'fase_falhou', f'ep {ep} (notas): {f}')
        return f'falhou notas ep {ep}'
    mexer(sid, lambda e: e['episodios'][str(ep)].update({'notas': {}}))
    _pronto(sid, ep, ctx.epdir / f'ep{ep:02d}.mp4', inseguros(ctx), avisar)
    return f'refeito ep {ep}'


def promocao(sid):
    """O AL4 já acerta o que você aprovaria? Devolve (pronto, motivos)."""
    c = config(sid)['promocao_al5']
    h = estado(sid)['historico']
    motivos = []
    if len(h) < c['episodios_minimos']:
        motivos.append(f'{len(h)} episódios aprovados; precisa de {c["episodios_minimos"]}')
    taxa = sum(1 for x in h if x['sem_nota']) / len(h) if h else 0
    if taxa < c['aprovados_sem_nota_min']:
        motivos.append(f'{taxa:.0%} aprovados sem nota; precisa de {c["aprovados_sem_nota_min"]:.0%}')
    recentes = {x['ep'] for x in h[-c['episodios_minimos']:]}
    falhas_f4 = sum(1 for linha in _diario(sid)
                    if linha.get('fase') == 'F4 roteiro' and linha.get('erros') and linha.get('ep') in recentes)
    if falhas_f4 > c['contradicoes_max']:
        motivos.append(f'{falhas_f4} roteiros barrados pelo verificador')
    return not motivos, motivos


def _diario(sid):
    import json
    from .base import pasta
    p = pasta(sid) / 'diario.jsonl'
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []
