"""AL4 (para na sua aprovação), AL5 (publica, mede, ajusta), alertas e filtros, Telegram."""
import time

import pytest

from conftest import serie_aprovada, roteiro
from auto import al4, al5, alertas, base, telegram

DIA = time.mktime((2026, 12, 3, 14, 0, 0, 0, 0, -1))     # 14h: fora do silêncio


def test_al4_produz_e_para_esperando_voce(f):
    sid = serie_aprovada()
    assert al4.ciclo(sid, DIA) == 'pronto ep 1'
    assert al4.ciclo(sid, DIA) == 'aguardando ep 1'          # não passa do ep 1 sem você
    assert any('episódio 1 pronto' in t for t in f.enviados)
    al4.aprovar(sid, 1)
    assert al4.ciclo(sid, DIA) == 'pronto ep 2'
    mem = base.ler(base.pasta(sid) / 'memoria.json')
    assert mem['episodios'][0]['ep'] == 1                     # a memória só aprende o aprovado


def test_nota_refaz_so_o_plano_anotado(f):
    sid = serie_aprovada()
    al4.ciclo(sid, DIA)
    d = base.pasta(sid) / 'episodios' / 'ep01'
    antes = {str(p.relative_to(d)): p.stat().st_mtime_ns for p in d.glob('p0*/img-*.png')}
    al4.nota(sid, 1, 'p03', 'mais escuro')
    time.sleep(0.01)
    assert al4.ciclo(sid, DIA) == 'refeito ep 1'
    r = base.ler(d / 'roteiro.json')
    assert 'mais escuro' in r['planos'][2]['prompt_en'] and 'Director note' not in r['planos'][0]['prompt_en']
    assert (d / 'p01' / 'img-1.png').stat().st_mtime_ns == antes['p01/img-1.png']   # sem nota: intocado
    assert (d / 'p03' / 'img-1.png').stat().st_mtime_ns != antes['p03/img-1.png']   # anotado: refeito
    assert base.estado(sid)['episodios']['1']['status'] == 'aguardando'


def test_escolha_sua_vence_o_critico(f):
    sid = serie_aprovada()
    al4.ciclo(sid, DIA)
    al4.nota(sid, 1, 'p02', 'escolha sua', escolha=2)
    al4.ciclo(sid, DIA)
    esc = base.ler(base.pasta(sid) / 'episodios' / 'ep01' / 'escolhas.json')
    assert esc['p02']['quem'] == 'voce' and esc['p02']['img'].endswith('img-2.png')


def test_falhas_seguidas_pausam_a_serie(f):
    sid = serie_aprovada()
    f.roteiros = [roteiro(quem='zeca')]                       # roteiro sempre inválido
    for _ in range(3):
        al4.ciclo(sid, DIA)
    e = base.estado(sid)
    assert e['pausado'] and e['falhas_seguidas'] == 3
    assert any('🚨' in t and 'pausada' in t for t in f.enviados)
    assert al4.ciclo(sid, DIA) == 'pausado'


def test_fim_da_temporada_avisa(f):
    sid = serie_aprovada(episodios=1)
    al4.ciclo(sid, DIA); al4.aprovar(sid, 1)
    assert al4.ciclo(sid, DIA) == 'fim'


def test_promocao_so_depois_de_acertar(f):
    sid = serie_aprovada(episodios=20, config={'promocao_al5': {'episodios_minimos': 3}})
    for ep in (1, 2, 3):
        al4.ciclo(sid, DIA)
        if ep == 2:
            al4.nota(sid, 2, 'p01', 'refaz'); al4.ciclo(sid, DIA)
        al4.aprovar(sid, ep)
    ok, motivos = al4.promocao(sid)
    assert not ok and 'sem nota' in motivos[0]
    with pytest.raises(SystemExit, match='ainda não'):
        al5.ligar(sid)
    al5.ligar(sid, forcar=True)
    assert base.estado(sid)['nivel'] == 'AL5'


def test_al5_publica_sozinho_quando_tudo_verde(f):
    sid = serie_aprovada(episodios=5)
    al5.ligar(sid, forcar=True)
    assert al5.ciclo(sid, DIA) == 'publicado ep 1'
    assert not f.enviados                                      # nada para você
    assert al5.ciclo(sid, DIA + 3600).startswith('ep 2 para você')   # teto de 1 por dia


def test_al5_devolve_para_voce_quando_inseguro(f):
    sid = serie_aprovada(episodios=5)
    al5.ligar(sid, forcar=True)
    f.critico = {'escolha': 1, 'confianca': 0.2, 'motivo': '?'}
    assert al5.ciclo(sid, DIA) == 'ep 1 para você'
    assert base.estado(sid)['episodios']['1']['status'] == 'aguardando'


def test_al5_publicacao_recusada_pausa(f):
    sid = serie_aprovada(episodios=5)
    al5.ligar(sid, forcar=True)
    f.publicar_ok = False
    assert al5.ciclo(sid, DIA).startswith('publicação recusada')
    assert base.estado(sid)['pausado'] and any('🚨' in t for t in f.enviados)


def test_retencao_que_cai_alerta_e_diretor_ajusta_dentro_das_regras(f):
    sid = serie_aprovada(episodios=9, config={'tetos': {'episodios_dia': 9}, 'al5': {'medir_depois_h': 0}})
    al5.ligar(sid, forcar=True)
    f.metricas = {1: {'retencao': 0.6}, 2: {'retencao': 0.6}, 3: {'retencao': 0.3}}
    f.ajustes = [{'tipo': 'ritmo', 'detalhe': 'planos mais curtos', 'por_que': 'queda'},
                 {'tipo': 'revelar', 'detalhe': 'revelar o segredo já', 'por_que': 'pressa'}]
    for i in range(4):
        al5.ciclo(sid, DIA + i * 60)
    assert any('retenção 30%' in t for t in f.enviados)
    b = base.ler(base.pasta(sid) / 'biblia.json')
    assert b['ajustes'] and all(a['tipo'] == 'ritmo' for a in b['ajustes'])
    assert any('não permitido' in t for t in f.enviados)


def test_filtro_de_ajustes():
    b = {'regras_imutaveis': ['Ana nunca mente']}
    bons, barrados = al5.filtrar_ajustes([
        {'tipo': 'ritmo', 'detalhe': 'ok'}, {'tipo': 'abertura', 'detalhe': 'Ana nunca mente, mas agora mente'},
        {'tipo': 'mais_tempo_personagem', 'detalhe': 'matar o Rui'}, {'tipo': 'outro', 'detalhe': 'x'}], b)
    assert [a['tipo'] for a in bons] == ['ritmo'] and len(barrados) == 3


# ------------------------------------------------------------------ alertas
def test_filtros_de_alerta(f):
    sid = serie_aprovada()
    noite = time.mktime((2026, 12, 3, 2, 0, 0, 0, 0, -1))
    assert alertas.alertar(sid, 'fase_falhou', 'x', agora=DIA) == 'enviado'
    assert alertas.alertar(sid, 'fase_falhou', 'x', agora=DIA + 60) == 'repetido'
    assert alertas.alertar(sid, 'teto_kling', 'y', agora=DIA) == 'resumo'          # info < aviso
    assert alertas.alertar(sid, 'fase_falhou', 'z', agora=noite) == 'resumo'       # silêncio
    assert alertas.alertar(sid, 'retencao_queda', 'w', agora=noite) == 'enviado'   # crítico fura o silêncio
    for i in range(10):
        alertas.alertar(sid, 'fase_falhou', f'n{i}', agora=DIA + 10 + i)
    assert len(f.enviados) == 5 + 1                                               # 5 por dia + o crítico
    n = alertas.resumo_do_dia(sid)
    assert n >= 2 and f.enviados[-1].startswith('📋')


# ------------------------------------------------------------------ telegram
def test_telegram_so_obedece_o_seu_chat(f, monkeypatch):
    sid = serie_aprovada()
    al4.ciclo(sid, DIA)
    monkeypatch.setenv('MICROAUTO_TELEGRAM_TOKEN', 't')
    monkeypatch.setenv('MICROAUTO_TELEGRAM_CHAT', '42')
    respostas = []

    def api(metodo, dados, arquivo):
        if metodo == 'getUpdates':
            return {'result': [
                {'update_id': 1, 'message': {'chat': {'id': 99}, 'text': f'/aprovar {sid} 1'}},
                {'update_id': 2, 'message': {'chat': {'id': 42}, 'text': f'/nota {sid} 1 p02 mais perto'}},
                {'update_id': 3, 'message': {'chat': {'id': 42}, 'text': '/status'}}]}
        respostas.append(dados.get('text'))
        return {'ok': True}
    monkeypatch.setitem(telegram.API, 'fn', api)
    assert telegram.escutar_uma_vez() == 2
    e = base.estado(sid)
    assert e['episodios']['1']['status'] == 'nota'            # o estranho (99) não aprovou
    assert 'p02' in e['episodios']['1']['notas'] and any('esperando você: 1' in r for r in respostas)
    assert base.ler(base.SERIES / '.telegram-offset.json')['offset'] == 4


def test_servico_fora_do_ar_vira_alerta_e_nao_derruba_o_ciclo(f, monkeypatch):
    """Ensaio real 03/12/2026: o 403 da voz saía como exceção crua, sem alerta e sem contar falha."""
    from auto import provedores as pv
    sid = serie_aprovada()
    def cai(*a, **k):
        raise RuntimeError('edge-tts falhou: 403')
    monkeypatch.setitem(pv.P, 'voz', cai)
    assert al4.ciclo(sid, DIA) == 'falhou ep 1'
    assert base.estado(sid)['falhas_seguidas'] == 1 and any('403' in t for t in f.enviados)
