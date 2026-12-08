# Aceleração de downloads: análise do XDM e aplicação no MeTube

## O que foi analisado

O XDM está instalado em `/opt/xdman` e seu launcher usa um JAR Java. A análise de
implementação foi feita no código público atual, em Kotlin, sem presumir que a
versão instalada seja idêntica à atual.

Fontes primárias:
- [HttpDownloader.kt](https://github.com/subhra74/xdm/blob/master/xdm-core/src/main/java/xdm/core/downloaders/web/http/HttpDownloader.kt)
- [HttpChunkRetriever.kt](https://github.com/subhra74/xdm/blob/master/xdm-core/src/main/java/xdm/core/downloaders/web/http/HttpChunkRetriever.kt)
- [Teste de redistribuição de segmentos](https://github.com/subhra74/xdm/blob/master/xdm-core/src/test/java/xdm/core/TestHttpSegmentStealing.kt)
- [FragmentFD do yt-dlp](https://github.com/yt-dlp/yt-dlp/blob/master/yt_dlp/downloader/fragment.py)
- [HttpFD do yt-dlp](https://github.com/yt-dlp/yt-dlp/blob/master/yt_dlp/downloader/http.py)

O XDM usa requisições Range para obter intervalos do mesmo arquivo em paralelo.
Confere se o servidor respeita os intervalos, mantém estado para retomada e
redistribui trabalho de segmentos lentos para conexões disponíveis. Seus testes
incluem integridade, conexões recusadas, retomada e servidores que ignoram Range.
Não basta dividir bytes e concatenar respostas: uma resposta HTTP 200 ao pedido
de um intervalo pode conter o arquivo completo e precisa ser tratada corretamente.

## Diferenças relevantes

| Caso | Como acelerar | Implementação neste passe |
| --- | --- | --- |
| Vários vídeos | Aumentar trabalhos simultâneos | Mantido o limite existente de 3; não foi aumentado |
| Um vídeo HLS/DASH com downloader nativo | Transferir fragmentos em paralelo | 4 fragmentos simultâneos por padrão |
| MP4/arquivo HTTP progressivo | Segmentação por intervalos, como XDM | Continua com o downloader HTTP nativo; não foi implementada segmentação paralela |
| Lives, FFmpeg e protocolos especiais | Depende do protocolo/downloader | Preservadas as decisões do yt-dlp |

`http_chunk_size` não é sinônimo de várias conexões simultâneas: o downloader
HTTP nativo pode buscar blocos sequencialmente. Não foi usado para prometer um
ganho que ele não oferece.

## Mudança aplicada

`app/transfer_options.py` aplica os padrões no ponto em que o download real cria
o YoutubeDL, em `Download._make_youtube_dl`. Isso também abrange trabalhos
restaurados da fila após reinício, sem ampliar o estado persistido.

- `concurrent_fragment_downloads`: 4.
- `retries`: 10; `fragment_retries`: 10; `file_access_retries`: 3.
- `continuedl`: true, preservando a retomada nativa quando suportada.
- `skip_unavailable_fragments`: false: após esgotar as tentativas, falha em vez de
  marcar como completo um arquivo com partes ausentes.

Opções explícitas existentes têm prioridade, incluindo presets e overrides.
Cookies, Referer, proxy, limite de velocidade e motores escolhidos pelo usuário
não são substituídos. Não foi instalado aria2, copiado código do XDM, alterado o
extrator de sites nem contornada a proteção de endereços privados.

Para voltar ao comportamento de uma conexão por vídeo fragmentado, configure
pela opção global ou preset já existente do yt-dlp:

```json
{"concurrent_fragment_downloads": 1}
```

Quatro fragmentos por download não significam quatro conexões globais: a fila
permite três trabalhos e cada vídeo pode envolver mais de um fluxo. Se um site
limitar conexões ou responder com bloqueios, reduza o paralelismo. A velocidade
continua limitada pela rede, disco e política do servidor. Esta versão não inclui
ajuste adaptativo de concorrência nem redistribuição de intervalos HTTP do XDM.

## Validação

381 testes de backend passaram. Cinco novos testes foram adicionados; quatro usam um servidor HTTP local:
paralelismo limitado a quatro, integridade e ordem exatas dos dados, override de
uma conexão, recuperação de HTTP 503 transitório e falha sem arquivo final quando
um fragmento permanece ausente. Configurações explícitas também são preservadas.

Medição controlada: oito fragmentos com 60 ms de latência artificial cada.
Uma conexão: 0,671 s. Quatro: 0,277 s. Ganho de 2,42 vezes nesse cenário, com
conteúdo idêntico. Não é benchmark de YouTube/Blogger ou promessa de ganho real.

O backend precisa reiniciar para carregar o código. A publicação foi feita no
projeto web em `/home/francisco/Projetos/metube`, atendendo `127.0.0.1:8081`.
Nenhuma mudança de frontend foi necessária.
