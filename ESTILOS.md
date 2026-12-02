# Estilos e ferramentas

O estilo fica na bíblia (`"estilo"`) e decide só **como os planos-chave se mexem**. A história, as vozes,
a legenda e a montagem são as mesmas nos três.

| | Ilustrado | Animado | Realista |
|---|---|---|---|
| Visual | ilustração de novela, traço limpo, cores fortes | animação 2D/3D estilizada, expressão exagerada | fotografia de cinema, lente 35 mm, pele e luz naturais |
| Imagem de cada plano | Agnes imagem (grátis) | Agnes imagem | Agnes imagem |
| Plano com fala | imagem parada + câmera em código | imagem parada + câmera | imagem parada + câmera |
| Plano-chave sem fala (1 a 3) | câmera em código | **Agnes vídeo** (grátis, keyframe) | **Kling** (pago) |
| Custo por episódio | zero | zero | ~30 créditos por clipe de 5 s (720p, sem som, medido em 30/11/2026) |
| Tempo por episódio | rápido | a fila do Agnes vídeo é lenta (5 pedidos/min) | ~2–5 min por clipe |
| Quando usar | começar, testar a série, publicar todo dia | reação, susto e revelação com movimento sem gastar | série com cara de novela de verdade, quando o retorno paga |

## Por que fala nunca vira vídeo

A voz é dublada depois. Uma boca animada por IA não acompanha a voz, e o erro aparece na hora. No piloto
do motor-microdramas (30/11/2026), só os planos de reação sem fala ganharam vídeo; o resto ficou com a
câmera em código, que é grátis e não muda o rosto. Sincronizar a boca com a voz exige um modelo de
lip-sync com placa de vídeo grande (medido: 111 GB num DGX Spark), fora do alcance de uma VPS.

## Ferramentas, uma por papel

| Papel | Padrão do kit | Onde trocar | Custo |
|---|---|---|---|
| Ideias, elenco, roteiro, crítico, diretor | Claude Code (`claude -p`) pela sua assinatura | `config.json → llm` | o plano do Claude |
| Imagem | Agnes `agnes-image-2.1-flash` | `auto/provedores.py → P['imagem']` | grátis, chave própria |
| Animação | Agnes `agnes-video-2.5-flash` | `P['agnes']` | grátis |
| Vídeo realista | Kling `kling-video-v3_0` pela CLI oficial | `P['kling']` | crédito do Kling |
| Voz | edge-tts, vozes pt-BR | `config.json → provedores.voz` | grátis |
| Câmera e montagem | ffmpeg | `P['camera']`, `P['montar']` | grátis |
| Avisos e aprovação | bot de Telegram seu | `.env` | grátis |

## Armadilhas medidas (já tratadas no código)

- **Agnes imagem:** prompt em **inglês** (português cai no filtro e volta erro); tamanho em pixels;
  no máximo 2 referências; cerca de 1 pedido em 3 volta "ocupado" e o kit tenta de novo.
- **Agnes vídeo:** não aceita mais proporção (segue a imagem); 5 pedidos por minuto; erro 400 na
  consulta = trabalho morto, não adianta esperar.
- **Kling:** cobra no pedido; o kit grava a resposta crua antes de ler, para o id nunca se perder.
- **Voz:** às vezes repete e inventa palavras; fala longa demais para o texto é refeita.

## Criar um estilo novo

Uma entrada em `auto/estilos.py → ESTILOS` (nome, visual em inglês, motor de imagem e de vídeo, custo)
e, se o motor for novo, a função em `auto/provedores.py` registrada em `P`. O teste
`test_estilos_decidem_o_motor...` mostra o contrato.
