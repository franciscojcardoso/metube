# Nome do arquivo final

Use **Renomear** na lista de downloads ou no histórico, escreva o nome e clique
em **Salvar nome**. Durante a transferência o nome fica guardado; fragmentos e
arquivos temporários não mudam. O nome mais recente é aplicado pelo processo
principal depois que yt-dlp e FFmpeg terminam, antes da transcrição opcional.

A extensão real é preservada. Informar “Aula.mp4” para um MP4 resulta em
“Aula.mp4”, sem duplicar a extensão. Nomes que coincidam com arquivos existentes
recebem “ (2)”, “ (3)” etc. Arquivos existentes não são sobrescritos.

O nome escolhido é persistido na fila e mantido ao tentar novamente um download
que falhou. Filas antigas continuam carregando sem precisar desse novo campo.
No histórico, o arquivo de mídia é renomeado imediatamente e o link é atualizado.
O título e metadados da fonte continuam preservados internamente.

Somente o arquivo principal de áudio/vídeo é renomeado: capítulos, legendas e
transcrições já existentes conservam seus próprios nomes e links. Durante a
transcrição ou conversão a edição é bloqueada; aguarde e use o histórico.

Se o sistema de arquivos não permitir a operação ou o arquivo estiver ausente,
o MeTube mantém o nome original e apresenta o erro. Não é criado um novo download
nem feita uma nova conversão de vídeo apenas para alterar o nome.

Implementação: `final_name` e `rename_error` em DownloadInfo; POST `/rename`;
finalização em DownloadQueue; editor inline em RenameDownloadComponent.

Validação: 394 testes de backend, incluindo a rota, persistência, troca de nome
com transferência em andamento, colisões, nomes inválidos, caminhos externos e
renomeação após reinício; 55 testes de frontend. Build e lint Angular passaram.
