"""Tudo falso: LLM, imagem, vídeo, voz, câmera, montagem, publicação, métricas e Telegram.
Nenhum teste usa rede, placa de vídeo, crédito ou ffmpeg."""
import json, sys, time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from auto import base, provedores as pv, alertas, al5, telegram  # noqa: E402

ELENCO = [
    {'id': 'ana', 'nome': 'Ana', 'papel': 'protagonista', 'aparencia_en': 'young woman, black hair', 'voz': 'feminina',
     'sabe': ['o testamento']},
    {'id': 'rui', 'nome': 'Rui', 'papel': 'antagonista', 'aparencia_en': 'old man, grey beard', 'voz': 'masculina',
     'sabe': []},
]


def roteiro(n_planos=10, fala='Você não sabe quem eu sou.', revela=None, quem='ana'):
    planos = []
    for i in range(n_planos):
        p = {'id': f'p{i + 1:02d}', 'local': 'sala', 'personagens': [quem], 'prompt_en': 'a room', 'movimento': 'aproxima',
             'chave': i == 1, 'seg': 6, 'falas': [] if i == 1 else [{'personagem': quem, 'texto': fala, 'tipo': 'fala'}]}
        planos.append(p)
    return {'titulo': 'A herança', 'resumo': 'Ana descobre.', 'revela': revela or [], 'gancho_final': 'Rui sorri.',
            'planos': planos}


class Falsos:
    """Estado dos falsos, que cada teste pode mudar."""
    def __init__(self):
        self.roteiros = []          # fila de roteiros a devolver (o último se repete)
        self.critico = {'escolha': 1, 'confianca': 0.9, 'motivo': 'rosto bate'}
        self.ajustes = [{'tipo': 'ritmo', 'detalhe': 'planos mais curtos', 'por_que': 'saída no meio'}]
        self.propostas = [{'id': 'heranca', 'titulo': 'A herança', 'gancho': 'Ela herdou tudo, menos a verdade.',
                           'segredo_central': 'Rui é o pai dela', 'regra_do_mundo': 'ninguém sai da casa',
                           'protagonista': 'Ana', 'antagonista': 'Rui', 'episodios': 3,
                           'ganchos_de_fim': ['a carta', 'a chave', 'o pai'], 'estilo': 'ilustrado',
                           'regras_imutaveis': ['Ana nunca mente']}]
        self.chamadas = []
        self.dur_voz = 2.0
        self.publicar_ok = True
        self.metricas = {}
        self.enviados = []
        self.img_kb = 100

    def llm(self, prompt, modelo=None):
        self.chamadas.append(prompt[:60])
        if 'roteirista-parceiro' in prompt:
            return 'RESPOSTA: gostei do segredo.\n```json\n' + json.dumps(self.propostas) + '\n```'
        if 'Crie o elenco' in prompt:
            return json.dumps(ELENCO)
        if 'EPISÓDIO' in prompt:
            r = self.roteiros.pop(0) if len(self.roteiros) > 1 else (self.roteiros[0] if self.roteiros else roteiro())
            return json.dumps(r)
        if 'escolhe a melhor imagem' in prompt:
            return json.dumps(self.critico)
        if 'diretor de temporada' in prompt:
            return json.dumps(self.ajustes)
        raise AssertionError('prompt inesperado: ' + prompt[:80])


def _arq(dest, kb=1):
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    Path(dest).write_bytes(b'x' * int(kb * 1024))
    return dest


@pytest.fixture
def f(tmp_path, monkeypatch):
    fk = Falsos()
    monkeypatch.setattr(base, 'SERIES', tmp_path / 'series')
    monkeypatch.setitem(base.LLM, 'fn', fk.llm)
    monkeypatch.setitem(pv.P, 'imagem', lambda dest, prompt, refs=None: _arq(dest, fk.img_kb))
    monkeypatch.setitem(pv.P, 'voz', lambda dest, texto, voz_id, tom=None: _arq(dest))
    monkeypatch.setitem(pv.P, 'agnes', lambda dest, img, prompt, seg=5: _arq(dest))
    monkeypatch.setitem(pv.P, 'kling', lambda dest, img, prompt, seg=5: (fk.chamadas.append('KLING'), _arq(dest))[1])
    monkeypatch.setitem(pv.P, 'camera', lambda dest, img, seg, mov='aproxima': _arq(dest))
    monkeypatch.setitem(pv.P, 'montar', lambda dest, trechos, legenda=True: (setattr(fk, 'trechos', trechos), _arq(dest))[1])
    monkeypatch.setitem(pv.P, 'dur', lambda arq: 75.0 if str(arq).endswith('.mp4') else fk.dur_voz)
    monkeypatch.setitem(alertas.ENVIO, 'fn', lambda texto: fk.enviados.append(texto) or True)
    monkeypatch.setitem(al5.PUBLICAR, 'fn', lambda mp4, titulo: (fk.publicar_ok, 'id-123' if fk.publicar_ok else 'recusado'))
    monkeypatch.setitem(al5.MEDIR, 'fn', lambda ep, info: fk.metricas.get(ep))
    # relógio dos alertas parado às 14h: de noite (silêncio 23–7) os testes falhavam e paravam o install.sh
    dia = time.mktime((2026, 12, 3, 14, 0, 0, 0, 0, -1))
    monkeypatch.setattr(alertas, 'time', SimpleNamespace(time=lambda: dia, strftime=time.strftime, localtime=time.localtime))
    fk.tmp = tmp_path
    return fk


def serie_aprovada(sid='s1', estilo='ilustrado', episodios=3, config=None):
    from auto import ideias
    ideias.abrir(sid, 'herança de família')
    ideias.rodada(sid, 'quero uma herança com segredo')
    b = ideias.aprovar(sid, 'heranca')
    if estilo != 'ilustrado' or episodios != 3:
        b['estilo'], b['episodios'] = estilo, episodios
        base.gravar(base.pasta(sid) / 'biblia.json', b)
    if config:
        base.gravar(base.pasta(sid) / 'config.json', config)
    return sid
