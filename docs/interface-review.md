# Revisão da interface web do MeTube

Escopo: entrada, download, transcrição local, união de arquivos, histórico e
inscrições em `http://127.0.0.1:8081`. Stack preservada: Angular 22 e Bootstrap 5.
Foram consultados o AGENTS.md e a skill local metube-interface. Não havia
PRODUCT.md ou DESIGN.md no projeto.

## Cinco skills aplicadas

| Skill | Origem | Aplicação concreta |
| --- | --- | --- |
| ux-heuristics | wondelai/skills | Tarefas separadas, estados visíveis, prevenção de erros e recuperação |
| refactoring-ui | wondelai/skills | Hierarquia, escala de espaçamento, largura de conteúdo e densidade |
| web-design-guidelines | vercel-labs/agent-skills | Nomes acessíveis, foco, controles nativos, URL de tarefa e movimento reduzido |
| impeccable | pbakaus/impeccable | Modo Operate, revisão de layout, clareza e análise mecânica |
| ux-writing | content-designer/ux-writing-skill | Português consistente, ações específicas e estados vazios úteis |

As cinco estão instaladas em `.agents/skills/`. As referências de critique,
clarify e layout fazem parte da versão atual de impeccable. Foram lidas como
orientações e a análise detect/layout foi executada com cache temporário.
O carregador context não executou inicialmente por permissão; o contexto foi
lido diretamente. Não foram habilitados hooks ou alteradas configurações globais.

Também foi lido better-interface, do repositório jakubkrehel/skills indicado pelo
usuário, como referência para exigir evidência e separar verificação de intenção.
Não se afirma ter executado sua suíte inteira de seis skills better-*.

## Achados priorizados e correções

| Gravidade | Antes | Correção e evidência |
| --- | --- | --- |
| Alta | Campos tinham apenas spans visuais, sem nome acessível | `ui/src/app/app.html`: nomes nos controles de formato, qualidade, destino, filtros e conversão; labels dos campos de entrada |
| Média | Um campo alternava entre URL e arquivo; transcrição era difícil de descobrir | `ui/src/app/app.html:93`: três tarefas; painel de transcrição com arquivo, idioma e ação explícita |
| Média | Muitos grupos com o mesmo peso, valores de espaçamento repetidos e estilos duplicados | `ui/src/app/app.sass`: folha consolidada, grupos de 8/16/24 px, navegação de tarefas, títulos e tabelas com níveis distintos |
| Média | Botões/ações e mensagens misturavam inglês e português | `ui/src/app/app.html`: nomes de ações, opções comuns, histórico, erros e inscrições em português |
| Média | Tabelas vazias não explicavam o próximo passo | `ui/src/app/app.html`: estados de primeira utilização para fila, histórico e inscrições |
| Média | Seleção de tarefa se perdia ao atualizar | `ui/src/app/app.ts:77`: estado em `?task=`, preservando outros parâmetros |
| Média | Resultado de união antigo continuava parecendo atual após mudar a sequência | `ui/src/app/components/merge-files.component.ts:65`: resultado invalidado após editar a lista |
| Média | Áudio em modo MP4 só falhava após envio | Mesmo componente: validação com instrução para escolher M4A; limites de tamanho/quantidade visíveis |
| Baixa | Arrows Unicode competiam com o sistema de ícones | Mesmo componente: Font Awesome existente para subir, descer e remover |
| Alta, risco prevenido | Foco dependia de estilos isolados e alguns textos clicáveis não tinham teclado nativo | `ui/src/styles.sass:81`: foco visível global, skip link, botões nativos de ajuda |

As ações de remoção preexistentes e os overlays completos não foram redesenhados
neste passe. A confirmação de suas consequências e uma auditoria de foco em
modal continuam sendo verificações específicas pendentes; não se afirma
conformidade WCAG completa.

## Verificação

- Angular build de produção: passou.
- Angular ESLint: passou.
- Testes frontend: 53 passaram, incluindo envio na ordem editada, bloqueio de
  envio duplicado, recomendação de M4A e preservação de parâmetros na navegação.
- Impeccable `detect --json --scope layout`: retornou `[]`.
- Publicação: assets com hash atualizados no diretório servido; resposta HTTP
  conferida em 8081. Sem alteração de backend e sem reinício desnecessário.
- Inspeção visual, contraste renderizado, 320 px e zoom 200%: **não verificados**.
  O conector do navegador identificou a aba, mas leitura de DOM e captura falharam
  com erro de timeoutMs. Não foi usado navegador alternativo para simular êxito.

A avaliação estrutural anterior era insuficiente nos diagnósticos de orientação,
nomes de controles, vocabulário e vazio. As correções cobrem esses pontos no
código e testes; a nota final de usabilidade/qualidade visual fica pendente da
verificação renderizada, em vez de declarar uma pontuação sem evidência.
