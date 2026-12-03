#!/usr/bin/env python3
"""microdramas-auto — série de microdrama que roda sozinha (AL4) e depois publica e aprende (AL5).

  Fase 2 · sala de ideias (você + chat):
    microauto.py ideias <serie> --tema "..."           abre a sala
    microauto.py ideias <serie> "sua mensagem"         uma rodada de conversa (propostas com nota)
    microauto.py biblia <serie> <proposta-id>          aprova: a proposta vira a bíblia
  Fases 3–7 · à mão, uma de cada vez (para testar):
    microauto.py fase <serie> <ep> elenco|roteiro|geracao|escolha|montagem
  AL4 · automático até a sua aprovação:
    microauto.py ciclo <serie>                         um passo (o timer chama)
    microauto.py aprovar <serie> <ep>
    microauto.py nota <serie> <ep> <plano> "texto"     | --escolha N
    microauto.py promocao <serie>                      já dá para ligar o AL5?
  AL5 · publica, mede e ajusta, chama você só na exceção:
    microauto.py al5 <serie> [--forcar]
  Operação:
    microauto.py status [<serie>]
    microauto.py telegram                              lê os comandos do celular (timer a cada minuto)
    microauto.py resumo <serie>                        manda o resumo do dia (alertas guardados)
    microauto.py checar                                confere o que a VPS precisa (sem gastar nada)
"""
import argparse, json, shutil, sys

from auto import base, ideias, fases, al4, al5, alertas, telegram, provedores


def checar():
    """Confere ferramentas e chaves sem chamar nenhum serviço. Não imprime valor de chave."""
    import os
    provedores.carregar_env()
    itens = [
        ('python3 ≥ 3.10', sys.version_info >= (3, 10)),
        ('ffmpeg', bool(shutil.which('ffmpeg'))),
        ('ffprobe', bool(shutil.which('ffprobe'))),
        ('claude instalado (o login você faz uma vez: rode claude)', bool(shutil.which(base.config()['llm']['comando']))),
        ('edge-tts (voz)', bool(shutil.which(base.config()['provedores']['voz']))),
        ('AGNES_API_KEY no .env', bool(os.environ.get('AGNES_API_KEY'))),
        ('Telegram (token e chat no .env)', bool(os.environ.get('MICROAUTO_TELEGRAM_TOKEN')
                                                and os.environ.get('MICROAUTO_TELEGRAM_CHAT'))),
        ('kling (só estilo realista)', bool(shutil.which(base.config()['provedores']['kling_cli']))),
    ]
    falta = 0
    for nome, ok in itens:
        print(f'  {"ok " if ok else "FALTA"}  {nome}')
        falta += (not ok) and 'kling' not in nome and 'Telegram' not in nome
    print('\nPronto para rodar.' if not falta else f'\nFaltam {falta} itens obrigatórios (veja VPS.md).')
    return 1 if falta else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='microdramas-auto')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('ideias'); p.add_argument('serie'); p.add_argument('mensagem', nargs='?'); p.add_argument('--tema')
    p = sub.add_parser('biblia'); p.add_argument('serie'); p.add_argument('proposta')
    p = sub.add_parser('fase'); p.add_argument('serie'); p.add_argument('ep', type=int); p.add_argument('nome')
    p = sub.add_parser('ciclo'); p.add_argument('serie')
    p = sub.add_parser('aprovar'); p.add_argument('serie'); p.add_argument('ep', type=int)
    p = sub.add_parser('nota'); p.add_argument('serie'); p.add_argument('ep', type=int); p.add_argument('plano')
    p.add_argument('texto', nargs='?', default=''); p.add_argument('--escolha', type=int)
    p = sub.add_parser('promocao'); p.add_argument('serie')
    p = sub.add_parser('al5'); p.add_argument('serie'); p.add_argument('--forcar', action='store_true')
    p = sub.add_parser('status'); p.add_argument('serie', nargs='?')
    sub.add_parser('telegram')
    p = sub.add_parser('resumo'); p.add_argument('serie')
    sub.add_parser('checar')
    a = ap.parse_args(argv)

    if a.cmd == 'ideias':
        if a.tema:
            print(f'sala aberta em {ideias.abrir(a.serie, a.tema)}')
        if a.mensagem:
            r = ideias.rodada(a.serie, a.mensagem)
            print(r['resposta'] + '\n')
            for p in r['propostas']:
                print(f"[{p['id']}] nota {p['nota']}/10 · {p.get('titulo')} · {p.get('estilo')}\n  gancho: {p.get('gancho')}"
                      + (f"\n  falta: {'; '.join(p['motivos'])}" if p['motivos'] else ''))
    elif a.cmd == 'biblia':
        print(json.dumps(ideias.aprovar(a.serie, a.proposta), ensure_ascii=False, indent=1))
    elif a.cmd == 'fase':
        nomes = {'elenco': fases.Elenco, 'roteiro': fases.Roteiro, 'geracao': fases.Geracao,
                 'escolha': fases.Escolha, 'montagem': fases.Montagem}
        ctx = fases.Ctx(a.serie, a.ep)
        try:
            fases.executar(nomes[a.nome](), ctx)
            print(f'{a.nome}: passou no teste')
        except fases.FaseFalhou as f:
            print(f'{a.nome}: NÃO passou — {f}')
            return 1
    elif a.cmd == 'ciclo':
        print(al5.ciclo(a.serie))
    elif a.cmd == 'aprovar':
        al4.aprovar(a.serie, a.ep); print('aprovado')
    elif a.cmd == 'nota':
        al4.nota(a.serie, a.ep, a.plano, a.texto, a.escolha); print('anotado: refaço no próximo ciclo')
    elif a.cmd == 'promocao':
        ok, motivos = al4.promocao(a.serie)
        print('pronto para o AL5' if ok else 'ainda não:\n  ' + '\n  '.join(motivos))
    elif a.cmd == 'al5':
        al5.ligar(a.serie, a.forcar); print('AL5 ligado')
    elif a.cmd == 'status':
        for sid in ([a.serie] if a.serie else telegram.series()):
            e = base.estado(sid)
            print(f'{sid}: {e.get("nivel")}{" PAUSADA" if e.get("pausado") else ""}')
            for n, x in sorted(e['episodios'].items(), key=lambda kv: int(kv[0])):
                print(f'  ep {n}: {x["status"]}' + (f'  {x.get("mp4")}' if x.get('mp4') else ''))
    elif a.cmd == 'telegram':
        print(f'{telegram.escutar_uma_vez()} comandos')
    elif a.cmd == 'resumo':
        print(f'{alertas.resumo_do_dia(a.serie)} itens no resumo')
    elif a.cmd == 'checar':
        return checar()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
