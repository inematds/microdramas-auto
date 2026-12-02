# FALHAS

| data | o que quebrou | menor correção | prompt \| infra |
|---|---|---|---|
| 2026-12-02 | ensaio real: 3 personagens femininas com a mesma voz e nome errado da 3ª voz (ThalitaNeural não existe) | voz única por personagem (voz + altura, contada por gênero) + nomes conferidos nos projetos que já rodaram + teste | prompt |
| 2026-12-02 | ensaio real: resposta da sala começava com `****` (sobra do **RESPOSTA:** em negrito) | limpar a marcação por regex | prompt |
| 2026-12-02 | alerta crítico gastava a cota diária dos avisos (teste dos filtros pegou) | o crítico não conta na cota | prompt |
