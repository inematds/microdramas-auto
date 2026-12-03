"""Fases 3 a 7: cada fase = entrada → motor → saída → TESTE. O teste barra a fase seguinte.

  F3 Elenco      bíblia → personagens (aparência, voz, segredos) + ficha (retrato)   teste: todos com voz e retrato
  F4 Roteiro     bíblia + memória → planos do episódio N                          teste: verificador por regra
  F5 Geração     planos → versões de imagem, vozes, vídeo nos planos-chave         teste: arquivos + voz sem divagar
  F6 Escolha     versões → a melhor de cada plano (crítico)                        teste: confiança mínima
  F7 Montagem    escolhas → episódio 9:16 com legenda                              teste: duração e arquivo

Para criar uma fase nova: uma classe com `nome`, `rodar(ctx)` e `testar(ctx) -> [erros]`, e
entrar na lista FASES. `executar()` refaz a fase até `tentativas_por_fase` e, se não passar, levanta
FaseFalhou (vira alerta no AL4).
"""
import json, re
from pathlib import Path

from .base import ler, gravar, pasta, llm, extrair_json, config, registrar
from .estilos import ESTILOS, MOVIMENTOS, motor_do_plano
from . import provedores as pv

PALAVRAS_FALA_MAX = 18
DURACAO_EP = (45, 150)


class FaseFalhou(Exception):
    def __init__(self, fase, erros):
        super().__init__(f'{fase}: ' + '; '.join(erros[:5]))
        self.fase, self.erros = fase, erros


class Ctx:
    """O que as fases compartilham: série, episódio, bíblia e pastas."""
    def __init__(self, sid, ep=None):
        self.sid, self.ep = sid, ep
        self.dir = pasta(sid)
        self.biblia = ler(self.dir / 'biblia.json')
        if not self.biblia:
            raise SystemExit('sem bíblia aprovada: passe pela sala de ideias (fase 2) primeiro')
        self.estilo = ESTILOS[self.biblia['estilo']]
        self.cfg = config(sid)

    @property
    def epdir(self):
        d = self.dir / 'episodios' / f'ep{self.ep:02d}'
        d.mkdir(parents=True, exist_ok=True)
        return d

    def elenco(self):
        return ler(self.dir / 'elenco.json', [])

    def roteiro(self):
        return ler(self.epdir / 'roteiro.json')

    def memoria(self):
        return ler(self.dir / 'memoria.json', {'episodios': [], 'revelados': []})


# ------------------------------------------------------------------ F3 elenco
PROMPT_ELENCO = """Bíblia da série (JSON): {biblia}
Crie o elenco: de 3 a 5 personagens. Para cada um:
{{"id": "slug", "nome": "...", "papel": "protagonista|antagonista|apoio",
  "aparencia_en": "physical description in ENGLISH for an image model: age, face, hair, clothes, same every time",
  "jeito_de_falar": "...", "sabe": ["segredos que ele conhece"], "voz": "masculina|feminina"}}
Responda com a lista JSON."""


def atribuir_vozes(lista, prov):
    """Uma combinação única (voz|altura) por personagem, contada dentro de cada gênero.
    O edge-tts tem poucas vozes pt-BR: a altura diferente separa dois personagens da mesma voz."""
    usados = {'f': 0, 'm': 0}
    for p in lista:
        g = 'f' if p.get('voz', '').lower().startswith('fem') else 'm'
        vozes = prov['vozes_femininas'] if g == 'f' else prov['vozes_masculinas']
        i = usados[g]
        usados[g] += 1
        p['voz_id'] = f"{vozes[i % len(vozes)]}|{prov['alturas'][(i // len(vozes)) % len(prov['alturas'])]}"
    return lista


class Elenco:
    nome = 'F3 elenco'

    def rodar(self, ctx):
        if not ctx.elenco():
            lista = extrair_json(llm(PROMPT_ELENCO.format(biblia=json.dumps(ctx.biblia, ensure_ascii=False))))
            atribuir_vozes(lista, ctx.cfg['provedores'])
            gravar(ctx.dir / 'elenco.json', lista)
        fichas = ctx.dir / 'fichas'
        fichas.mkdir(exist_ok=True)
        for p in ctx.elenco():
            f = fichas / f'{p["id"]}.png'
            if not f.exists():
                pv.P['imagem'](f, f'{ctx.estilo["visual_en"]}. Character reference portrait, front view, neutral '
                                  f'background. {p["aparencia_en"]}.')

    def testar(self, ctx):
        erros = []
        for p in ctx.elenco():
            if not p.get('aparencia_en'):
                erros.append(f'{p.get("id")}: sem aparência')
            if not p.get('voz_id'):
                erros.append(f'{p.get("id")}: sem voz')
            if not (ctx.dir / 'fichas' / f'{p["id"]}.png').exists():
                erros.append(f'{p["id"]}: sem retrato')
        return erros or ([] if ctx.elenco() else ['elenco vazio'])


# ------------------------------------------------------------------ F4 roteiro
PROMPT_ROTEIRO = """Você escreve o EPISÓDIO {ep} de {total} de um microdrama vertical (60 a 120 s).
Bíblia: {biblia}
Elenco: {elenco}
Memória (o que já aconteceu e o que já foi revelado): {memoria}
Ajustes do público para este episódio (respeitando as regras imutáveis): {ajustes}
Gancho de fim previsto: {gancho}

Regras: abra com conflito nos 3 primeiros segundos; falas curtas (até {pmax} palavras); o segredo central
só é revelado no episódio {total}; termine com um gancho que faça querer o próximo.
Responda com JSON: {{"titulo": "...", "resumo": "2 frases", "revela": ["segredos revelados neste ep"],
 "gancho_final": "...", "planos": [{{"id": "p01", "local": "...", "personagens": ["ids"],
 "prompt_en": "scene in ENGLISH for an image model, vertical 9:16, no text", "movimento": "{movs}",
 "chave": false, "seg": 4, "falas": [{{"personagem": "id", "texto": "...", "tipo": "fala|pensamento"}}]}}]}}
Use de 8 a 16 planos; marque "chave": true em 1 a 3 planos SEM fala (reação, susto, revelação)."""


def verificar_roteiro(r, ctx):
    """Verificador por REGRA (sem opinião de LLM): o que o AL4 nunca deixa passar."""
    erros = []
    if not r or not r.get('planos'):
        return ['roteiro vazio']
    ids = {p['id'] for p in ctx.elenco()}
    total = int(ctx.biblia.get('episodios') or 8)
    seg = 0
    for p in r['planos']:
        seg += float(p.get('seg') or 0)
        for pid in p.get('personagens', []):
            if pid not in ids:
                erros.append(f'{p["id"]}: personagem "{pid}" não existe no elenco')
        for f in p.get('falas', []):
            if f.get('personagem') not in ids:
                erros.append(f'{p["id"]}: fala de "{f.get("personagem")}" que não existe')
            if len(f.get('texto', '').split()) > PALAVRAS_FALA_MAX:
                erros.append(f'{p["id"]}: fala com mais de {PALAVRAS_FALA_MAX} palavras')
        if p.get('movimento') not in MOVIMENTOS:
            p['movimento'] = 'aproxima'
    if not (DURACAO_EP[0] <= seg <= DURACAO_EP[1]):
        erros.append(f'duração {seg:.0f} s fora de {DURACAO_EP[0]}–{DURACAO_EP[1]} s')
    if not r.get('gancho_final'):
        erros.append('sem gancho final')
    segredo = (ctx.biblia.get('segredo_central') or '').lower()
    if ctx.ep < total and any(segredo and segredo[:40] in s.lower() for s in r.get('revela', [])):
        erros.append(f'segredo central revelado no ep {ctx.ep} (só no {total})')
    ja = set(ctx.memoria()['revelados'])
    for s in r.get('revela', []):
        if s in ja:
            erros.append(f'revela de novo o que já foi revelado: "{s[:50]}"')
    return erros


class Roteiro:
    nome = 'F4 roteiro'

    def rodar(self, ctx, erros_anteriores=None):
        b = ctx.biblia
        total = int(b.get('episodios') or 8)
        ganchos = b.get('ganchos_de_fim') or []
        prompt = PROMPT_ROTEIRO.format(
            ep=ctx.ep, total=total, biblia=json.dumps(b, ensure_ascii=False),
            elenco=json.dumps([{k: p[k] for k in ('id', 'nome', 'papel', 'sabe')} for p in ctx.elenco()],
                              ensure_ascii=False),
            memoria=json.dumps(ctx.memoria(), ensure_ascii=False),
            ajustes=json.dumps([a for a in b.get('ajustes', []) if a.get('ep') == ctx.ep], ensure_ascii=False),
            gancho=ganchos[ctx.ep - 1] if ctx.ep - 1 < len(ganchos) else 'o que deixar a pessoa curiosa',
            pmax=PALAVRAS_FALA_MAX, movs='|'.join(MOVIMENTOS))
        if erros_anteriores:
            prompt += '\n\nA versão anterior foi barrada por: ' + '; '.join(erros_anteriores) + '. Corrija.'
        gravar(ctx.epdir / 'roteiro.json', extrair_json(llm(prompt)))

    def testar(self, ctx):
        return verificar_roteiro(ctx.roteiro(), ctx)


# ------------------------------------------------------------------ F5 geração
def creditos_hoje(ctx):
    import time
    hoje = time.strftime('%Y-%m-%d')
    g = ler(ctx.dir / 'gastos.json', {})
    return g.get(hoje, 0), g, hoje


class Geracao:
    nome = 'F5 geração'

    def rodar(self, ctx):
        r = ctx.roteiro()
        elenco = {p['id']: p for p in ctx.elenco()}
        n = ctx.cfg['al4']['versoes_por_plano']
        for p in r['planos']:
            d = ctx.epdir / p['id']
            d.mkdir(exist_ok=True)
            refs = [ctx.dir / 'fichas' / f'{pid}.png' for pid in p.get('personagens', [])][:2]
            aparencia = ' '.join(elenco[pid]['aparencia_en'] for pid in p.get('personagens', []) if pid in elenco)
            for v in range(1, n + 1):
                img = d / f'img-{v}.png'
                if not img.exists():
                    pv.P['imagem'](img, f'{ctx.estilo["visual_en"]}. {p["prompt_en"]} Characters: {aparencia}. '
                                        f'Vertical 9:16, no text.', refs=refs)
            for i, f in enumerate(p.get('falas', [])):
                wav = d / f'voz-{i}.wav'
                if not wav.exists() or pv.longa_demais(wav, f['texto']):
                    pv.P['voz'](wav, f['texto'], elenco[f['personagem']]['voz_id'])
            motor = motor_do_plano(ctx.biblia['estilo'], p)
            if motor != 'camera' and (d / 'img-1.png').exists() and not (d / f'video-{motor}.mp4').exists():
                if motor == 'kling':
                    gasto, g, hoje = creditos_hoje(ctx)
                    custo = pv.CREDITOS_KLING_POR_S * 5
                    if gasto + custo > ctx.cfg['tetos']['creditos_kling_dia']:
                        registrar(ctx.sid, 'teto_kling', ep=ctx.ep, plano=p['id'], gasto=gasto)
                        continue                     # sem crédito no teto: o plano fica com câmera
                    g[hoje] = gasto + custo
                    gravar(ctx.dir / 'gastos.json', g)
                pv.P[motor](d / f'video-{motor}.mp4', d / 'img-1.png', p['prompt_en'], seg=p.get('seg', 5))

    def testar(self, ctx):
        erros = []
        for p in ctx.roteiro()['planos']:
            d = ctx.epdir / p['id']
            if not list(d.glob('img-*.png')):
                erros.append(f'{p["id"]}: nenhuma imagem')
            for i, f in enumerate(p.get('falas', [])):
                wav = d / f'voz-{i}.wav'
                if not wav.exists():
                    erros.append(f'{p["id"]}: fala {i} sem voz')
                elif pv.longa_demais(wav, f['texto']):
                    erros.append(f'{p["id"]}: fala {i} divagou (longa demais para o texto)')
        return erros


# ------------------------------------------------------------------ F6 escolha (crítico)
def _nota_imagem(img):
    """Nota por regra: existe, tem tamanho de imagem de verdade (não é erro/branco)."""
    p = Path(img)
    if not p.exists():
        return 0.0
    kb = p.stat().st_size / 1024
    return 0.0 if kb < 20 else min(1.0, kb / 400)


PROMPT_CRITICO = """Você escolhe a melhor imagem para um plano de microdrama.
Plano: {plano}
Ficha dos personagens (como devem parecer): {aparencia}
Imagens candidatas (leia os arquivos): {imagens}
Critérios, em ordem: o rosto bate com a ficha; a cena mostra o que o plano pede; sem texto ou defeito
(dedo a mais, rosto deformado); enquadramento vertical forte.
Responda JSON: {{"escolha": <número da imagem, começando em 1>, "confianca": 0.0-1.0, "motivo": "..."}}"""


class Escolha:
    nome = 'F6 escolha'

    def rodar(self, ctx):
        elenco = {p['id']: p for p in ctx.elenco()}
        esc = ler(ctx.epdir / 'escolhas.json', {})
        for p in ctx.roteiro()['planos']:
            if esc.get(p['id'], {}).get('quem') == 'voce':
                continue                              # escolha sua nunca é trocada pelo crítico
            imgs = sorted((ctx.epdir / p['id']).glob('img-*.png'))
            validas = [i for i in imgs if _nota_imagem(i) > 0]
            if len(validas) <= 1:
                esc[p['id']] = {'img': str(validas[0]) if validas else None, 'confianca': 1.0 if validas else 0.0,
                                'quem': 'regra', 'motivo': 'única versão válida' if validas else 'nenhuma válida'}
                continue
            try:
                d = extrair_json(llm(PROMPT_CRITICO.format(
                    plano=p['prompt_en'], imagens=', '.join(str(i) for i in validas),
                    aparencia='; '.join(elenco[x]['aparencia_en'] for x in p.get('personagens', []) if x in elenco))))
                k = int(d['escolha']) - 1
                esc[p['id']] = {'img': str(validas[k]), 'confianca': float(d.get('confianca', 0)), 'quem': 'critico',
                                'motivo': d.get('motivo', '')}
            except Exception as e:
                melhor = max(validas, key=_nota_imagem)
                esc[p['id']] = {'img': str(melhor), 'confianca': 0.3, 'quem': 'regra', 'motivo': f'crítico falhou: {e}'}
        gravar(ctx.epdir / 'escolhas.json', esc)

    def testar(self, ctx):
        """Plano sem imagem é erro. Confiança baixa NÃO é erro: vira pendência sua (o AL4 avisa)."""
        esc = ler(ctx.epdir / 'escolhas.json', {})
        return [f'{pid}: sem imagem escolhida' for pid, e in esc.items() if not e.get('img')]


def inseguros(ctx):
    minimo = ctx.cfg['al4']['confianca_minima']
    return [pid for pid, e in ler(ctx.epdir / 'escolhas.json', {}).items()
            if e.get('quem') != 'voce' and e.get('confianca', 0) < minimo]


# ------------------------------------------------------------------ F7 montagem
class Montagem:
    nome = 'F7 montagem'

    def rodar(self, ctx):
        esc = ler(ctx.epdir / 'escolhas.json', {})
        trechos = []
        for p in ctx.roteiro()['planos']:
            d = ctx.epdir / p['id']
            img = esc[p['id']]['img']
            motor = motor_do_plano(ctx.biblia['estilo'], p)
            falas = p.get('falas', [])
            if not falas:
                seg = float(p.get('seg') or 3)
                video = d / f'video-{motor}.mp4'
                if motor == 'camera' or not video.exists():
                    video = pv.P['camera'](d / 'camera.mp4', img, seg, p.get('movimento', 'aproxima'))
                trechos.append({'video': video, 'audio': None, 'texto': None, 'seg': seg})
                continue
            for i, f in enumerate(falas):
                wav = d / f'voz-{i}.wav'
                seg = pv.P['dur'](wav) + 0.35
                cam = pv.P['camera'](d / f'camera-{i}.mp4', img, seg, p.get('movimento', 'aproxima'))
                trechos.append({'video': cam, 'audio': wav, 'texto': f['texto'], 'seg': seg})
        pv.P['montar'](ctx.epdir / f'ep{ctx.ep:02d}.mp4', trechos)

    def testar(self, ctx):
        mp4 = ctx.epdir / f'ep{ctx.ep:02d}.mp4'
        if not mp4.exists():
            return ['episódio não foi montado']
        d = pv.P['dur'](mp4)
        return [] if DURACAO_EP[0] - 15 <= d <= DURACAO_EP[1] + 30 else [f'episódio com {d:.0f} s']


FASES = [Elenco(), Roteiro(), Geracao(), Escolha(), Montagem()]


def executar(fase, ctx, tentativas=None):
    """Roda a fase e o teste; refaz até `tentativas`. A F4 recebe os erros para corrigir."""
    tentativas = tentativas or ctx.cfg['al4']['tentativas_por_fase']
    erros = []
    for t in range(1, tentativas + 1):
        try:
            if isinstance(fase, Roteiro):
                fase.rodar(ctx, erros_anteriores=erros)
            else:
                fase.rodar(ctx)
            erros = fase.testar(ctx)
        except Exception as e:                # serviço fora do ar vira falha da fase (alerta), não queda do ciclo
            erros = [f'{type(e).__name__}: {str(e)[:200]}']
        registrar(ctx.sid, 'fase', fase=fase.nome, ep=ctx.ep, tentativa=t, erros=erros[:5])
        if not erros:
            return True
    raise FaseFalhou(fase.nome, erros)
