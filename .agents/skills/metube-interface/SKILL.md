---
name: metube-interface
description: Melhorar a interface web do MeTube em Angular e Bootstrap, com heurísticas de Nielsen, espaçamento consistente, acessibilidade e validação no serviço local em uso.
---

# Interface web do MeTube

## Identifique a aplicação em uso

Antes de editar, confirme qual processo atende o endereço fornecido pelo usuário.
A versão web local deste usuário fica em `/home/francisco/Projetos/metube` e é
servida em `http://127.0.0.1:8081` pelo serviço de usuário `metube.service`.
O projeto Expo em `Aplicarivo Metube/metube-client` é outro aplicativo.
Não considere uma alteração entregue até compilar o Angular, publicar os assets
no diretório servido, reiniciar o backend se ele mudou e verificar a resposta HTTP.
Preserve trabalhos em andamento e alterações locais do usuário. Não substitua o
serviço por um protótipo nem remova transcrição, fila, inscrições e opções existentes.

## Componentes e ritmo

Use Bootstrap 5 já instalado: navs, cards, forms, list groups, alerts e progress.
Use sua escala de 4, 8, 16, 24 e 48 px; controles relacionados ficam próximos,
seções têm 24 px de separação, cards 16 px no celular e 24 px em telas maiores.
Mantenha a largura de leitura e alinhe os novos painéis ao conteúdo existente.
Prefira tokens `--bs-*` para cores, bordas e superfícies que suportem claro/escuro.
Evite adicionar outro sistema de componentes ou efeitos decorativos concorrentes.

## Nielsen no fluxo de mídia

- Mostre envio, processamento, sucesso e erro; não invente percentuais de conversão.
- Use “Unir arquivos” e “Ordem de reprodução”, explicando MP4 e M4A junto à escolha.
- Permita mover, remover e limpar antes de executar; preserve a seleção após erros.
- Separe as tarefas por navegação clara, com uma ação primária por painel.
- Valide mínimo de dois arquivos e formatos; impeça submissões duplicadas.
- Mostre a sequência numerada, nome da saída e link para baixar o resultado.
- Aceite seleção múltipla e adição de mais arquivos sem reiniciar a lista.
- Escreva erros persistentes com um próximo passo útil.
- Preserve os originais e não sobrescreva resultados existentes.
- Mantenha ajuda breve perto dos controles e acessível por teclado.

Botões devem ter foco visível, nomes acessíveis e área de toque de pelo menos 44 px.
Teste nomes longos, celular, claro/escuro, vazio, envio, falha e sucesso.
Use OnPush com `markForCheck()` nos retornos assíncronos, conforme o projeto.
Rode lint, build, testes relevantes e verifique o serviço HTTP real. Declare com
precisão quando a validação visual ou de dispositivo não puder ocorrer.

## Referências

Inspiração de auditoria e refinamento: [unslop, Damir Sokolovsky](https://github.com/heydamir/unslop)
e [interface skills, Jakub Krehel](https://github.com/jakubkrehel/skills).
Texto próprio, sem copiar as skills desses repositórios.
[Bootstrap spacing](https://getbootstrap.com/docs/5.3/utilities/spacing/) e
[heurísticas de Nielsen](https://www.nngroup.com/articles/ten-usability-heuristics/).


## Cinco skills instaladas para esta interface

Para próximas revisões, carregue conforme a tarefa:
- `../ux-heuristics/SKILL.md`: Nielsen, orientação e recuperação.
- `../refactoring-ui/SKILL.md`: hierarquia, espaçamento e tipografia.
- `../web-design-guidelines/SKILL.md`: controles, foco, responsividade e acessibilidade.
- `../impeccable/SKILL.md`: modo Operate, layout, critique e clarify.
- `../ux-writing/SKILL.md`: português e microtextos de interface.

Mantenha Bootstrap: traduza exemplos de outros frameworks para a stack existente.
A evidência da revisão está em `docs/interface-review.md`. Não transforme testes
automáticos em alegação de validação visual, contraste ou conformidade WCAG.
