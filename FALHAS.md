# FALHAS

| data | o que quebrou | menor correção | prompt \| infra |
|---|---|---|---|
| 2026-12-03 | ensaio real: serviço fora do ar saía como exceção crua; no ciclo automático não haveria alerta nem contagem de falha | executar() transforma a exceção em falha da fase + teste | prompt |
| 2026-12-03 | teste na VPS: `checar` dizia FALTA edge-tts logo depois do install.sh (`.venv/bin` fora do PATH) e "Claude logado" sem conferir login | `auto/base.py` põe o `.venv/bin` no PATH; rótulo diz só o que confere | infra |
| 2026-12-03 | teste na VPS: o install.sh podia atualizar pacote e reiniciar serviço alheio (docker pendente no needrestart); `npm -g` falharia como usuário comum (lido no código, não reproduzido) | `--no-upgrade` + `NEEDRESTART_SUSPEND=1`; `sudo npm` quando a pasta global é do root | infra |
| 2026-12-03 | ensaio real: edge-tts 7.2.8 leva 403 do serviço e derrubava a geração sem dizer por quê | 3 tentativas e erro que manda atualizar (7.4.2 funciona) + teste | infra |
| 2026-12-03 | ensaio real: um personagem saiu fotografia e os outros desenho (estilo em português no fim do pedido) | `visual_en` em inglês no começo do pedido de imagem + teste | prompt |
| 2026-12-03 | 2 testes falhavam entre 23h e 7h (silêncio dos alertas) e parariam o install.sh | relógio dos alertas fixo às 14h nos testes | infra |
| 2026-12-02 | ensaio real: 3 personagens femininas com a mesma voz e nome errado da 3ª voz (ThalitaNeural não existe) | voz única por personagem (voz + altura, contada por gênero) + nomes conferidos nos projetos que já rodaram + teste | prompt |
| 2026-12-02 | ensaio real: resposta da sala começava com `****` (sobra do **RESPOSTA:** em negrito) | limpar a marcação por regex | prompt |
| 2026-12-02 | alerta crítico gastava a cota diária dos avisos (teste dos filtros pegou) | o crítico não conta na cota | prompt |
