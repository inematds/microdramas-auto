# CLAUDE.md — microdramas-auto

- Conta/autor dos commits: `inematds <inematds@gmail.com>`. Repo `inematds/microdramas-auto`.
- Núcleo só com biblioteca padrão do Python + ffmpeg + edge-tts. Teste antes de commitar: `python3 -m pytest tests -q`
  (sem rede, sem placa, sem crédito). Fase nova = classe com `nome`, `rodar`, `testar` em `auto/fases.py` + teste.
- Nada chama serviço de verdade nos testes: LLM, imagem, voz, publicação, medição e Telegram são trocáveis
  (`base.LLM`, `provedores.P`, `alertas.ENVIO`, `al5.PUBLICAR`, `al5.MEDIR`, `telegram.API`).
- LLM só pela assinatura (`claude -p`), nunca API. Chaves só no `.env` (fora do git), nunca no código nem impressas.
- Kling cobra crédito: só dentro de `tetos.creditos_kling_dia` (padrão 0). AL5 só depois da promoção ou com `--forcar`.
- README tem "O processo, do início ao fim": mudou o fluxo, atualize no mesmo commit. Falha corrigida → linha no `FALHAS.md`.
