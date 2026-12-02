"""Alertas e filtros. O automático só chama você quando muda o que você faria.

Severidade: info < aviso < critico.
Filtros, nesta ordem (o crítico passa por todos, menos o de repetição):
  1. abaixo da severidade mínima       → só no resumo do dia
  2. a mesma chave há menos de N horas → descartado (não repete)
  3. horário de silêncio (23h–7h)       → resumo do dia
  4. passou do máximo por dia           → resumo do dia
Canal: Telegram (bot seu, token no .env) ou, sem token, o arquivo alertas.log da série.
"""
import json, os, time, urllib.parse, urllib.request

from .base import ler, gravar, pasta, config

NIVEL = {'info': 0, 'aviso': 1, 'critico': 2}

# Os alertas que o kit emite (chave → severidade e o que fazer). Documentação viva: README e FASES.md.
TIPOS = {
    'episodio_pronto': ('aviso', 'assista e responda /aprovar ou /nota'),
    'critico_inseguro': ('aviso', 'o crítico não teve certeza em alguns planos: escolha você'),
    'fase_falhou': ('aviso', 'uma fase não passou no teste depois das tentativas'),
    'falhas_seguidas': ('critico', 'o automático parou: várias falhas seguidas'),
    'teto_kling': ('info', 'o teto diário de créditos segurou um vídeo; o plano ficou com câmera'),
    'retencao_queda': ('critico', 'a retenção caiu em relação à média dos últimos episódios'),
    'publicacao_recusada': ('critico', 'a plataforma recusou o episódio'),
    'ajuste_barrado': ('aviso', 'o diretor de temporada propôs algo fora das regras da bíblia'),
    'fim_temporada': ('aviso', 'a temporada acabou: aprove a próxima na sala de ideias'),
    'aguardando_voce': ('info', 'episódio esperando aprovação há mais de 24 h'),
}

ENVIO = {'fn': None}     # os testes trocam por uma função falsa


def _telegram(texto):
    c = config()['telegram']
    from .provedores import carregar_env
    carregar_env()
    tok, chat = os.environ.get(c['token_env']), os.environ.get(c['chat_env'])
    if not (tok and chat):
        return False
    dados = urllib.parse.urlencode({'chat_id': chat, 'text': texto[:3900]}).encode()
    urllib.request.urlopen(f'https://api.telegram.org/bot{tok}/sendMessage', data=dados, timeout=30)
    return True


def _enviar(sid, texto):
    if ENVIO['fn']:
        return ENVIO['fn'](texto)
    try:
        if _telegram(texto):
            return True
    except Exception:
        pass
    with open(pasta(sid) / 'alertas.log', 'a') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M ') + texto + '\n')
    return True


def alertar(sid, chave, texto, severidade=None, agora=None):
    """Passa o alerta pelos filtros. Devolve 'enviado', 'resumo' ou 'repetido'."""
    agora = agora or time.time()
    cfg = config(sid)['alertas']
    sev = severidade or TIPOS.get(chave, ('aviso',))[0]
    est = ler(pasta(sid) / 'alertas.json', {'ultimo': {}, 'hoje': {}, 'resumo': []})
    dia = time.strftime('%Y-%m-%d', time.localtime(agora))
    hora = time.localtime(agora).tm_hour
    item = {'quando': time.strftime('%Y-%m-%d %H:%M', time.localtime(agora)), 'chave': chave, 'sev': sev,
            'texto': texto}

    def guardar(destino):
        gravar(pasta(sid) / 'alertas.json', est)
        return destino

    ultimo = est['ultimo'].get(chave + '|' + texto[:60])
    if ultimo and agora - ultimo < cfg['repetir_depois_h'] * 3600:
        return guardar('repetido')
    est['ultimo'][chave + '|' + texto[:60]] = agora
    critico = sev == 'critico'
    ini, fim = cfg['silencio']
    silencio = (hora >= ini or hora < fim) if ini > fim else (ini <= hora < fim)
    enviados = est['hoje'].get(dia, 0)
    if (NIVEL[sev] < NIVEL[cfg['severidade_minima']]
            or (not critico and silencio)
            or (not critico and enviados >= cfg['max_por_dia'])):
        est['resumo'].append(item)
        return guardar('resumo')
    if not critico:
        est['hoje'] = {dia: enviados + 1}        # o crítico não gasta a cota dos outros
    marca = {'info': 'ℹ️', 'aviso': '⚠️', 'critico': '🚨'}[sev]
    _enviar(sid, f'{marca} [{sid}] {texto}\n→ {TIPOS.get(chave, ("", ""))[1]}')
    return guardar('enviado')


def resumo_do_dia(sid):
    """Manda de uma vez o que ficou guardado pelos filtros (rodar 1x por dia, de manhã)."""
    est = ler(pasta(sid) / 'alertas.json', {'ultimo': {}, 'hoje': {}, 'resumo': []})
    if not est['resumo']:
        return 0
    linhas = [f"· {i['quando'][11:]} {i['chave']}: {i['texto']}" for i in est['resumo'][-30:]]
    _enviar(sid, f'📋 [{sid}] resumo ({len(est["resumo"])} itens)\n' + '\n'.join(linhas))
    n = len(est['resumo'])
    est['resumo'] = []
    gravar(pasta(sid) / 'alertas.json', est)
    return n
