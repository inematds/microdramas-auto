"""Fase 2 (sala de ideias) e fases 3–7: cada teste de fase barra o que deve barrar."""
import pytest

from conftest import serie_aprovada, roteiro, ELENCO
from auto import ideias, fases, base
from auto.estilos import motor_do_plano


def test_sala_de_ideias_da_nota_e_so_aprova_proposta_boa(f):
    ideias.abrir('s1', 'herança')
    f.propostas.append({'id': 'fraca', 'titulo': 'x', 'gancho': '', 'estilo': 'neon'})
    r = ideias.rodada('s1', 'duas ideias')
    notas = {p['id']: p['nota'] for p in r['propostas']}
    assert notas['heranca'] == 10 and notas['fraca'] < 7
    with pytest.raises(SystemExit, match='nota'):
        ideias.aprovar('s1', 'fraca')
    b = ideias.aprovar('s1', 'heranca')
    assert b['regras_imutaveis'] == ['Ana nunca mente'] and b['ajustes'] == []
    assert (base.pasta('s1') / 'conversa.jsonl').read_text().count('\n') == 2


def test_sem_biblia_nada_roda(f):
    with pytest.raises(SystemExit, match='bíblia'):
        fases.Ctx('nova', 1)


def test_elenco_da_voz_e_retrato_a_todos(f):
    sid = serie_aprovada()
    ctx = fases.Ctx(sid, 1)
    fases.executar(fases.Elenco(), ctx)
    el = ctx.elenco()
    assert {p['id'] for p in el} == {'ana', 'rui'} and all(p['voz_id'] for p in el)
    assert el[0]['voz_id'] != el[1]['voz_id']


@pytest.mark.parametrize('ruim,erro', [
    (roteiro(quem='zeca'), 'não existe'),
    (roteiro(fala=' '.join(['palavra'] * 25)), 'mais de 18'),
    (roteiro(n_planos=3), 'fora de'),
    (roteiro(revela=['Rui é o pai dela, e todos sabem']), 'segredo central'),
])
def test_verificador_barra_roteiro_ruim_e_a_llm_recebe_o_motivo(f, ruim, erro):
    sid = serie_aprovada()
    ctx = fases.Ctx(sid, 1)
    fases.executar(fases.Elenco(), ctx)
    f.roteiros = [ruim, roteiro()]             # 1ª barrada, 2ª boa
    fases.executar(fases.Roteiro(), ctx)
    assert any(erro in c for c in [str(fases.verificar_roteiro(ruim, ctx))])
    f.roteiros = [ruim]
    with pytest.raises(fases.FaseFalhou, match=erro.split()[0]):
        fases.executar(fases.Roteiro(), ctx)


def test_voz_que_divaga_nao_passa(f):
    sid = serie_aprovada()
    ctx = fases.Ctx(sid, 1)
    for fase in (fases.Elenco(), fases.Roteiro()):
        fases.executar(fase, ctx)
    f.dur_voz = 30.0                           # 6 palavras em 30 s: divagou
    with pytest.raises(fases.FaseFalhou, match='divagou'):
        fases.executar(fases.Geracao(), ctx)


def test_critico_escolhe_e_marca_inseguro(f):
    sid = serie_aprovada()
    ctx = fases.Ctx(sid, 1)
    for fase in (fases.Elenco(), fases.Roteiro(), fases.Geracao()):
        fases.executar(fase, ctx)
    f.critico = {'escolha': 2, 'confianca': 0.4, 'motivo': 'dúvida'}
    fases.executar(fases.Escolha(), ctx)
    esc = base.ler(ctx.epdir / 'escolhas.json')
    assert esc['p01']['img'].endswith('img-2.png')
    assert len(fases.inseguros(ctx)) == 10


def test_imagem_vazia_nao_conta_como_versao(f):
    sid = serie_aprovada()
    ctx = fases.Ctx(sid, 1)
    for fase in (fases.Elenco(), fases.Roteiro()):
        fases.executar(fase, ctx)
    f.img_kb = 5                               # arquivo de erro, não imagem
    fases.Geracao().rodar(ctx)
    fases.Escolha().rodar(ctx)
    assert fases.Escolha().testar(ctx)         # sem imagem válida → erro


def test_estilos_decidem_o_motor_e_fala_fica_sempre_com_camera():
    chave, fala = {'chave': True, 'falas': []}, {'chave': True, 'falas': [{'texto': 'oi'}]}
    assert motor_do_plano('ilustrado', chave) == 'camera'
    assert motor_do_plano('animado', chave) == 'agnes'
    assert motor_do_plano('realista', chave) == 'kling'
    assert motor_do_plano('realista', fala) == 'camera'


def test_kling_respeita_o_teto_diario(f):
    sid = serie_aprovada(estilo='realista', config={'tetos': {'creditos_kling_dia': 30}})
    ctx = fases.Ctx(sid, 1)
    r = roteiro()
    r['planos'][3]['chave'], r['planos'][3]['falas'] = True, []      # 2 planos-chave, teto paga 1
    f.roteiros = [r]
    for fase in (fases.Elenco(), fases.Roteiro(), fases.Geracao()):
        fases.executar(fase, ctx)
    assert f.chamadas.count('KLING') == 1
    assert base.ler(ctx.dir / 'gastos.json')


def test_montagem_usa_camera_na_fala_e_legenda_o_texto(f):
    sid = serie_aprovada()
    ctx = fases.Ctx(sid, 1)
    for fase in fases.FASES:
        fases.executar(fase, ctx)
    assert (ctx.epdir / 'ep01.mp4').exists()
    com_texto = [t for t in f.trechos if t['texto']]
    assert len(com_texto) == 9 and all(t['audio'] for t in com_texto)


def test_cada_personagem_tem_voz_unica():
    from auto.base import CONFIG_PADRAO
    lista = [{'voz': 'feminina'}, {'voz': 'masculina'}, {'voz': 'feminina'}, {'voz': 'feminina'},
             {'voz': 'masculina'}]
    fases.atribuir_vozes(lista, CONFIG_PADRAO['provedores'])
    ids = [p['voz_id'] for p in lista]
    assert len(set(ids)) == len(ids)
    assert ids[0] == 'pt-BR-FranciscaNeural|+0Hz' and ids[3] == 'pt-BR-FranciscaNeural|-12Hz'


def test_voz_com_403_diz_para_atualizar(tmp_path, monkeypatch):
    """Ensaio real 03/12/2026: edge-tts antigo leva 403 e derrubava a fase sem dizer por quê."""
    import subprocess, pytest
    from auto import provedores as pv
    monkeypatch.setattr(pv.subprocess, 'run', lambda *a, **k: subprocess.CompletedProcess(a, 1, '', 'x\nErro: 403, Invalid'))
    with pytest.raises(RuntimeError, match='pip install -U edge-tts'):
        pv.voz(tmp_path / 'v.wav', 'oi', 'pt-BR-AntonioNeural|+0Hz')


def test_estilo_vai_em_ingles_para_a_imagem():
    """Ensaio real: estilo em português no fim do pedido → um personagem saiu foto, os outros desenho."""
    from auto.estilos import ESTILOS
    assert all(e.get('visual_en', '').isascii() and e['visual_en'] for e in ESTILOS.values())
