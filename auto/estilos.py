"""Os 3 estilos visuais. O estilo escolhido na bíblia decide o motor de cada plano e o custo.

  ilustrado  imagem parada + câmera em código (zoom, pan, tremor) — grátis, rosto nunca muda
  animado    imagem + animação curta nos planos-chave (Agnes vídeo, grátis) — o resto é câmera
  realista   vídeo realista nos planos-chave (Kling, pago por crédito) — o resto é câmera

Plano com FALA fica sempre com imagem parada + câmera: a voz é dublada e uma boca animada
não bateria com ela (medido no piloto do motor-microdramas, 30/11/2026).
"""

ESTILOS = {
    'ilustrado': {
        'nome': 'Ilustrado com câmera',
        'visual': 'ilustração digital de novela, traço limpo, cores fortes, luz de cinema',
        'visual_en': 'digital illustration, graphic novel look, clean line art, strong colors, cinematic light, not a photograph',
        'imagem': 'agnes',
        'video': None,
        'custo_ep': 'zero (Agnes grátis com chave própria)',
        'bom_para': 'começar, testar a série, publicar todo dia sem custo',
    },
    'animado': {
        'nome': 'Animação nos momentos-chave',
        'visual': 'animação 2D/3D estilizada, expressões exageradas, cores vivas',
        'visual_en': 'stylized 3D animated film character design, expressive faces, vivid colors, not a photograph',
        'imagem': 'agnes',
        'video': 'agnes',
        'custo_ep': 'zero (Agnes vídeo grátis); fila mais lenta',
        'bom_para': 'reação, susto e revelação ganharem movimento sem gastar',
    },
    'realista': {
        'nome': 'Vídeo realista nos momentos-chave',
        'visual': 'fotografia cinematográfica realista, lente 35 mm, pele e luz naturais',
        'visual_en': 'realistic cinematic photograph, 35mm lens, natural skin and light',
        'imagem': 'agnes',
        'video': 'kling',
        'custo_ep': 'Kling: ~30 créditos por clipe de 5 s sem som (720p); teto diário no config',
        'bom_para': 'série com cara de novela de verdade, quando o retorno paga os créditos',
    },
}

MOVIMENTOS = ['aproxima', 'afasta', 'pan-esquerda', 'pan-direita', 'tremor', 'parado']


def motor_do_plano(estilo, plano):
    """Qual motor faz o movimento deste plano: 'camera' (código) ou o motor de vídeo do estilo."""
    e = ESTILOS[estilo]
    if plano.get('falas') or not plano.get('chave') or not e['video']:
        return 'camera'
    return e['video']
