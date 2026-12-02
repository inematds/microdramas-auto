"""Câmera e montagem com o ffmpeg de verdade (imagem e som gerados na hora; sem rede)."""
import shutil, subprocess, sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from auto import provedores as pv  # noqa: E402

pytestmark = pytest.mark.skipif(not shutil.which('ffmpeg'), reason='sem ffmpeg')


def _midia(tmp):
    img, wav = tmp / 'p.png', tmp / 'v.wav'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=736x1312', '-frames:v', '1', img],
                   check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'sine=d=2', wav], check=True)
    return img, wav


@pytest.mark.parametrize('mov', ['aproxima', 'pan-direita', 'tremor'])
def test_camera_gera_o_tempo_pedido(tmp_path, mov):
    img, _ = _midia(tmp_path)
    out = pv.camera(tmp_path / 'c.mp4', img, 1.5, mov)
    assert abs(pv.dur(out) - 1.5) < 0.2


def test_montagem_9x16_com_legenda(tmp_path):
    img, wav = _midia(tmp_path)
    cam = pv.camera(tmp_path / 'c.mp4', img, 2.3, 'aproxima')
    cam2 = pv.camera(tmp_path / 'c2.mp4', img, 1.0, 'parado')
    ep = pv.montar(tmp_path / 'ep.mp4', [{'video': cam, 'audio': wav, 'texto': 'Você não sabe quem eu sou.', 'seg': 2.3},
                                         {'video': cam2, 'audio': None, 'texto': None, 'seg': 1.0}])
    assert abs(pv.dur(ep) - 3.3) < 0.3
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height',
                        '-of', 'csv=p=0', ep], capture_output=True, text=True)
    assert r.stdout.strip() == '1080,1920'
    assert 'Você não sabe' in (tmp_path / 'ep.srt').read_text()


def test_voz_longa_demais():
    pv.P['dur'], antigo = (lambda a: 18.0), pv.P['dur']
    try:
        assert pv.longa_demais('x.wav', 'oito palavras que viraram dezoito segundos de voz')
        pv.P['dur'] = lambda a: 4.0
        assert not pv.longa_demais('x.wav', 'oito palavras que viraram dezoito segundos de voz')
    finally:
        pv.P['dur'] = antigo
