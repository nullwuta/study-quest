# Gameficação

O app de estudo está em `roadmap-quest/`.

Quando o usuário pedir uma trilha nova, um roadmap ou material de estudo, siga `roadmap-quest/AGENTS.md`.

O padrão é a trilha de Sistemas de Informação: aulas com resumo, exemplo, ponte prática, vídeos e leituras gratuitas, quiz da aula, quiz do bloco, desafio por seção. A barra de texto está em `roadmap-quest/LESSON-QUALITY.md`: cada aula tem caso próprio; molde que só troca o título não passa. O quiz da aula usa caso novo e não repete o exemplo. O quiz do bloco usa perguntas novas. O desafio não entrega o gabarito no campo. Difícil o bastante para pedir raciocínio; possível para quem estudou. Vídeo fora do tópico, curso longo, query genérica e Wikipedia de outro conceito também não passam. A primeira leitura é a página do conceito, com URL canônica e extract da fonte. Redirecionamento para uma seção guarda o fragmento, e o extrato da seção sai sem o marcador do título. Paráfrase da aula, frase cortada, extrato com reticências e URL da fonte diferente da primeira leitura voltam para o texto e o endereço confirmados. Vídeo indisponível sai. Na ponte Grok, Setting Up lê a aula de abrir o codebase. A revisão corrige e varre de novo até não restar fonte livre melhor.

A URL pública do roadmap.sh basta para começar. A API é pública; baixe pelo Python local em `roadmap-quest/sync/`.

A Grade da faculdade só marca cobertura real da SI. A conferência está em `GRADE-SI.md`. Disciplina sem aula correspondente fica como lacuna, com o que falta. Cobertura parcial guarda só as aulas que batem com a disciplina. Não empreste aula parecida. A média usa só disciplinas com aulas ligadas.

Raciocínio Lógico, Leitura e Produção de Textos e o texto da LGPD entram na trilha de Sistemas de Informação, nesta ordem, cada um numa seção própria depois de Estudos Socioantropológicos. A Grade liga essas aulas de SI.

Trilha nova, como Python, SQL, Git, Docker ou Kubernetes, nasce da URL do roadmap.sh, passa pela mesma revisão e fica como estudo próprio depois da Trilha 0. Ela preenche o estudo técnico que a SI não ensina. Ela não entra como aula dentro da SI e não entra na Grade da faculdade.

Antes de dizer que uma lacuna não existe no roadmap.sh, consulte a API oficial. Estatística aparece em mapas como `data-analyst` e `bi-analyst`. Escrita técnica aparece em `technical-writer`. Lógica formal e o texto da LGPD não têm roadmap oficial.

Depois da Trilha 0, a próxima trilha segue o contexto do estudo e as lacunas da Grade. A sugestão no catálogo é opcional. Clicar na sugestão ou em outro mapa abre a janela para copiar o pedido e colar no chat. Se a API oficial não tiver o mapa de uma lacuna da Grade, o conteúdo é montado com a mesma barra e entra como seção da SI.
