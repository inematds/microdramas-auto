"""Fase 2 — Sala de ideias: você discute a série com o chat até aprovar a bíblia.

Cada rodada: a sua mensagem → o chat responde como roteirista-parceiro e devolve as propostas
atualizadas em JSON → um crítico por REGRA (sem opinião de LLM) dá nota a cada proposta.
Nada vira produção antes de você aprovar uma proposta; a aprovação grava a bíblia, com as
regras que o automático nunca pode quebrar (AL4/AL5 leem dali).
"""
import json, re, time

from .base import ler, gravar, pasta, llm, extrair_json, registrar
from .estilos import ESTILOS

PROMPT_SALA = """Você é roteirista-parceiro de microdrama (novela vertical de 60 a 120 s por episódio).
Converse com o criador em português simples, discorde quando a ideia for fraca e proponha caminhos.

Tema e preferências do criador: {tema}
Estilos possíveis: {estilos}

Conversa até aqui:
{conversa}

Nova mensagem do criador: {mensagem}

Responda em duas partes:
1) RESPOSTA: até 6 linhas, falando com o criador (o que mudou, o que você recomenda e por quê).
2) Um bloco ```json``` com a lista COMPLETA e atualizada de propostas (no máximo 3), cada uma:
{{"id": "slug-curto", "titulo": "...", "gancho": "uma frase de até 20 palavras que faz parar",
  "segredo_central": "o que o público sabe e algum personagem não", "regra_do_mundo": "...",
  "protagonista": "...", "antagonista": "...", "episodios": 8,
  "ganchos_de_fim": ["fim do ep 1", "fim do ep 2", "fim do ep 3"],
  "estilo": "um dos estilos possíveis", "regras_imutaveis": ["o que nunca pode mudar na série"],
  "riscos": ["o que pode dar errado"]}}
"""


def criticar(p):
    """Nota 0-10 por regra. Devolve (nota, motivos). Sem LLM: o mesmo texto dá a mesma nota."""
    nota, motivos = 10, []
    g = (p.get('gancho') or '').split()
    if not g:
        nota -= 4; motivos.append('sem gancho')
    elif len(g) > 20:
        nota -= 2; motivos.append(f'gancho longo ({len(g)} palavras; até 20)')
    if not p.get('segredo_central'):
        nota -= 3; motivos.append('sem segredo central: não há o que o público espere descobrir')
    if not p.get('antagonista'):
        nota -= 1; motivos.append('sem antagonista')
    if len(p.get('ganchos_de_fim') or []) < 3:
        nota -= 2; motivos.append('menos de 3 ganchos de fim de episódio')
    if p.get('estilo') not in ESTILOS:
        nota -= 1; motivos.append(f'estilo "{p.get("estilo")}" fora da lista')
    if not p.get('regras_imutaveis'):
        nota -= 1; motivos.append('sem regras imutáveis: o automático não terá limite')
    return max(nota, 0), motivos


def abrir(sid, tema):
    s = pasta(sid)
    gravar(s / 'sala.json', {'tema': tema, 'aberta': time.strftime('%Y-%m-%d %H:%M'), 'propostas': []})
    (s / 'conversa.jsonl').write_text('')
    registrar(sid, 'sala_aberta', tema=tema)
    return s


def _conversa(sid, ultimas=12):
    linhas = [json.loads(l) for l in (pasta(sid) / 'conversa.jsonl').read_text().splitlines() if l.strip()]
    return '\n'.join(f"{l['quem']}: {l['texto']}" for l in linhas[-ultimas:]) or '(começo)'


def rodada(sid, mensagem):
    """Uma troca na sala. Devolve {'resposta', 'propostas': [... com nota e motivos]}."""
    s = pasta(sid)
    sala = ler(s / 'sala.json')
    if sala is None:
        raise SystemExit(f'abra a sala primeiro: microauto.py ideias {sid} --tema "..."')
    txt = llm(PROMPT_SALA.format(tema=sala['tema'], estilos=', '.join(ESTILOS), conversa=_conversa(sid),
                                 mensagem=mensagem))
    resposta = re.sub(r'^[\s*#]*(1\)\s*)?[*\s]*RESPOSTA[*\s]*:?[*\s]*', '', txt.split('```')[0].strip())
    resposta = re.sub(r'\n[\s*#]*2\)[^\n]*$', '', resposta).strip()
    try:
        propostas = extrair_json(txt)
        if isinstance(propostas, dict):
            propostas = propostas.get('propostas', [propostas])
    except (ValueError, json.JSONDecodeError):
        propostas = sala['propostas']          # resposta sem JSON: mantém as anteriores
    for p in propostas:
        p['nota'], p['motivos'] = criticar(p)
    sala['propostas'] = propostas
    gravar(s / 'sala.json', sala)
    with open(s / 'conversa.jsonl', 'a') as f:
        f.write(json.dumps({'quem': 'criador', 'texto': mensagem}, ensure_ascii=False) + '\n')
        f.write(json.dumps({'quem': 'chat', 'texto': resposta}, ensure_ascii=False) + '\n')
    return {'resposta': resposta, 'propostas': propostas}


def aprovar(sid, proposta_id, nota_minima=7):
    """Sua aprovação: a proposta vira bíblia. Recusa proposta abaixo da nota mínima do crítico."""
    s = pasta(sid)
    sala = ler(s / 'sala.json') or {}
    p = next((x for x in sala.get('propostas', []) if x['id'] == proposta_id), None)
    if not p:
        raise SystemExit(f'proposta "{proposta_id}" não está na sala')
    if p.get('nota', 0) < nota_minima:
        raise SystemExit(f'nota {p["nota"]} < {nota_minima}: corrija antes ({"; ".join(p["motivos"])})')
    biblia = {k: p.get(k) for k in ('titulo', 'gancho', 'segredo_central', 'regra_do_mundo', 'protagonista',
                                     'antagonista', 'episodios', 'ganchos_de_fim', 'estilo', 'regras_imutaveis')}
    biblia.update({'id': p['id'], 'aprovada': time.strftime('%Y-%m-%d %H:%M'), 'ajustes': []})
    gravar(s / 'biblia.json', biblia)
    registrar(sid, 'biblia_aprovada', proposta=p['id'], nota=p['nota'])
    return biblia
