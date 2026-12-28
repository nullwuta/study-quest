# Study Quest — como montar um estudo novo

Leia isto quando o usuário pedir para criar uma trilha. O padrão de qualidade é a trilha **Sistemas de Informação** já existente. Não entregue só uma lista de links.

Antes de escrever aula, leia `LESSON-QUALITY.md`. A barra de SI é aula específica, com caso próprio. Molde que só troca o título do tópico não passa.

Pasta do app: `roadmap-quest/`. Servidor: `python serve.py` em `http://localhost:8765/`.

## O que o usuário faz

1. Gera ou escolhe um roadmap em https://roadmap.sh (oficial ou personalizado em `/ai/roadmap/...`).
2. Cola a URL. A API do site é pública; o browser pode falhar por CORS, então o download roda no Python local.
3. Pode pedir para você montar o material, ou usar **Estudos → Montar estudo** para a base automática.
4. Se a disciplina da Grade não tem mapa oficial, monte o conteúdo local e coloque cada tema numa seção da SI. Raciocínio Lógico, Leitura e Produção de Textos e o texto da LGPD já entram assim, nesta ordem.

## Pedido típico

“Monta o estudo deste roadmap: URL”

Faça o pipeline inteiro. Não pare na árvore.

## Pipeline

1. Ler `data/studies.json`. SI já existe como `information-systems` e não deve ser sobrescrito.
2. Baixar a árvore:
   - personalizado: `https://roadmap.sh/api/v1-get-ai-roadmap-by-slug/{slug}`
   - oficial: `https://roadmap.sh/api/v1-official-roadmap/{slug}`
   - atalho: `python sync/ingest_study.py --url URL --title "Nome"`
3. Gravar o estudo em `data/studies/{id}/`:
   - `tree.json` — seções → tópicos → aulas
   - `topics.json` — uma aula por folha
   - `quizzes.json` — quiz da aula + 3 perguntas por bloco
   - `projects.json` — um desafio por seção
   - `status.json`
4. Registrar em `data/studies.json` com `status: ready` só quando o material passar na barra abaixo.
5. Não misturar o progresso de um estudo com outro. XP, sequência e loja são globais; aulas, quizzes e desafios ficam na fatia do estudo.
6. A Grade da faculdade continua sendo só da SI. Estudo novo não ganha `grade: true` e não entra em `data/grade-map.json`.

## Barra de qualidade (igual SI)

A regra completa está em `LESSON-QUALITY.md`. Cada aula em `topics.json` precisa de:

- `summary`: o conceito em português, não o rótulo do mapa e não o parágrafo da Wikipedia colado. Ancore em fonte livre.
- `learn`: 3 ações observáveis daquele conceito.
- `example`: situação concreta **desta** aula. Aulas vizinhas não repetem a mesma cena nem a mesma frase de abertura.
- `jobBridge`: o que fazer na próxima tarefa real, específico do conceito.
- `check`: uma pergunta que só esta aula responde.
- `videos`: 1 ou 2 vídeos do YouTube **sobre aquele tópico**. Busca local com `sync/search_videos.py` / yt-dlp e o filtro `sync/video_quality.py`. Sem vídeo repetido entre aulas. Rejeite vídeo de outro assunto, clipe musical ou título que não ensina o tópico. Prefira 3 a 25 minutos; acima de 45 minutos ou curso completo sai.
- A query de busca nomeia o conceito. Não use só “explained”, “tutorial” ou “information systems tutorial”.
- `reads`: Wikipedia e/ou documentação gratuita + o roadmap. Nada pago como caminho principal. Página ausente, desambiguação ou redirecionamento para outro conceito sai. Se houver página ou seção mais específica, use essa. Grave a URL canônica depois do redirecionamento do mesmo conceito. Se o redirecionamento cai numa seção, a URL guarda o fragmento e o `extract` é o texto dessa seção, sem o marcador do título. A primeira Wikipedia é a do conceito da aula. O `extract` é o texto da fonte, não um resumo da aula, e fecha numa frase completa, sem marcador de seção. Vídeo indisponível sai. Na ponte Grok, a leitura é a aula do curso gratuito, não a home de `learn.grok.com`. Setting Up lê a aula de abrir o codebase.

Quizzes (`quizzes.json`):

- A aula ensina o conceito. O quiz cobra o uso num caso novo. Difícil e possível: sem pegadinha, sem fato fora do enunciado e da aula.
- Enunciado é uma situação nova. Não reutiliza o `example` da aula e não fecha a conclusão. A pergunta não copia a resposta. A opção certa não copia o `summary`, o `example` nem o `check`.
- 4 opções. Distratores plausíveis do mesmo bloco, com comprimento parecido.
- `explain` ensina o porquê.
- Bloco: 3 perguntas novas, diferentes das perguntas das aulas. Pelo menos uma separa dois conceitos vizinhos. Precisa acertar as 3.
- Versão do banco no arquivo. Se mudar o sentido das perguntas, suba `version`.
- O gerador e o boot não reescrevem um banco já revisado.

Desafios (`projects.json`):

- Um por seção. Lógica, Textos e LGPD guardam os três casos de cada seção.
- Caso novo. O cenário descreve o problema e para antes da solução. A pessoa monta a estrutura. Sem exigir entrega de código.
- `hint` e `placeholder` nomeiam o campo. Não entregam a definição nem o exemplo esperado.
- Campos `tokens`, `choice` ou pares, com `answer` oculto compatível com `js/projects.js`.
- Gabarito aceita sinônimos em português e inglês quando fizer sentido.
- O boot não regenera desafio já revisado.

Fontes, nesta ordem: roadmap público, documentação oficial gratuita, Wikipedia, YouTube gratuito, MDN/docs do projeto quando for software. Não invente URL. Se a Wikipedia devolver página sem relação com o título, descarte.

## Base automática

`ingest_study.py` baixa o mapa e gera um rascunho de aula, quiz, desafio e vídeo. O gerador já recusa vídeo longo, curso completo, lixo e página Wikipedia de desambiguação, busca com o conceito da aula e, quando o redirecionamento cai numa seção, grava a URL com o fragmento e o texto dessa seção. Isso ainda não é a barra SI. O estudo permanece `partial` até a revisão aula a aula. Revise:

- texto genérico ou molde (ver `LESSON-QUALITY.md`);
- vídeo fraco, longo ou fora do tópico;
- página da Wikipedia que não é o conceito da aula, inclusive quando existe página mais específica;
- redirecionamento que cai numa seção e perde o fragmento, ou extrato de seção que começa pelo marcador do título;
- `extract` que parafraseia a aula, corta a frase da fonte, termina em reticências ou diverge do texto atual da página;
- vídeo indisponível;
- URL da fonte diferente da primeira leitura Wikipedia, ou cache com URL e extrato velhos;
- query genérica que não nomeia o conceito;
- quiz que cola a definição, repete o exemplo da aula, ou cobra só o nome do bloco;
- quiz do bloco que repete a pergunta da aula;
- desafio que ainda não cita o caso real daquele estudo, ou que entrega a definição no `hint` ou no `placeholder`;
- no estudo novo, aula copiada para a SI ou para a Grade da faculdade;
- na SI, disciplina da Grade ligada a aula de outro assunto.

Se algo falhar nessa revisão, corrija antes de considerar a trilha no nível SI. Não pare na primeira falha: corrija e varra de novo até não restar melhoria livre. Não use `deepen_si_lessons.py` nem `curate_lessons.py` para “aprofundar” texto: esses scripts preservam aula com `textCurated` e, nas outras, o molde antigo volta.

## Grade da faculdade

A Grade é o checklist da faculdade de Sistemas de Informação. A conferência fica em `GRADE-SI.md`, gerado a partir de `data/grade-map.json`. A ordem de estudo continua sendo a Trilha 0.

Quando o pedido for SI ou a Grade:

- Ligue só aula de SI cujo conteúdo é o da disciplina.
- Se a SI cobre só uma parte, mantenha essa parte e grave o que falta no campo `gap`. A disciplina aparece como parcial.
- Se a SI não cobre a disciplina, deixe a lista de aulas vazia e grave `gap`. A linha aparece como lacuna. Mapeamento vazio não cai nas seções inteiras.
- Não empreste aula parecida para inflar a cobertura. Ciclo de desenvolvimento não é Algoritmos e Programação. Chave e índice de banco não são Estrutura de Dados. Levantamento de requisitos não é Leitura e Produção de Textos. Coesão e acoplamento não são Programação Orientada a Objetos.
- Ligue aula órfã só quando o conteúdo for o da disciplina. Pesquisa, sistemas emergentes e capstone ficam na trilha, sem forçar uma disciplina.
- Não una disciplinas com o mesmo nome, como Data mining e Data Mining, ou as duas Inteligência Artificial, só porque o nome se repete. Isso só muda se a ementa mostrar que são a mesma disciplina.
- A média da Grade usa só disciplinas com aulas ligadas. Lacuna fica à parte.
- Se o mapa mudar, regenere `GRADE-SI.md` com aulas ligadas, lacunas e trilhas futuras.

Quando o pedido for uma trilha nova do roadmap.sh:

- Monte o estudo próprio a partir da URL, com a barra de `LESSON-QUALITY.md`. Não coloque essas aulas dentro da SI.
- A trilha nova preenche o estudo que a SI não ensina. A Grade da SI continua mostrando a lacuna da trilha de SI.
- As trilhas que a Grade já aponta ficam em `GRADE-SI.md`: Python, SQL, JavaScript, Git e GitHub, estruturas de dados e algoritmos, Java, Docker, Kubernetes, MongoDB e AI Engineer. O catálogo oficial só abre depois da Trilha 0 completa.
- Antes de dizer que uma lacuna não existe no roadmap.sh, consulte a API oficial `https://roadmap.sh/api/v1-list-official-roadmaps` e a árvore `https://roadmap.sh/api/v1-official-roadmap/{slug}`.
- A API oficial também tem mapa para outras lacunas da Grade: `computer-science` para CPU, memória e probabilidade; `linux` para processos de sistema operacional; `qa` para teste; `cyber-security` para segurança; `terraform` para infraestrutura como código; `data-analyst`, `bi-analyst`, `ai-data-scientist` e `machine-learning` para probabilidade, distribuição, inferência e regressão; `technical-writer` para escrita técnica.
- `technical-writer` cobre escrita técnica, não a disciplina inteira de Leitura e Produção de Textos. GDPR e compliance em `bi-analyst` ou `cyber-security` não são o texto da LGPD. Raciocínio Lógico formal e o texto jurídico da LGPD não aparecem como roadmap oficial.
- Depois da Trilha 0, a próxima trilha sai do contexto do estudo: primeiro as lacunas da Grade que a SI não cobre, depois o mapa oficial que melhor fecha essa lacuna. A ordem genérica do catálogo (`career-order.json`) não decide sozinha.
- Se a API oficial não tiver o mapa, monte o conteúdo local mesmo assim, com a mesma barra. A árvore nasce do conteúdo da disciplina, com fonte livre. Não espere uma URL oficial para Raciocínio Lógico, Leitura e Produção de Textos ou o texto da LGPD.
- Estudo local: `python sync/build_local_gap_studies.py` monta `data/studies/{id}/` a partir de `sync/local_gap_curricula.py`. Isso ainda é rascunho. Revise Wikipedia, vídeo, quiz e desafio aula a aula. Página de desambiguação, 429 da Wikipedia e vídeo longo ou fora do tópico voltam para a fonte certa. `status: ready` só depois dessa revisão. Depois, `python sync/merge_local_gaps_into_si.py` coloca cada tema numa seção opcional da SI, nesta ordem: Raciocínio Lógico, Leitura e Produção de Textos, LGPD — texto da lei. A Grade liga essas aulas de SI. Elas não ficam como trilha separada em **Estudos**.

## UI

Menu **Estudos** lista as trilhas. A trilha ativa aparece em Estudar, Desafio e Quiz. **Grade** é da faculdade de Sistemas de Informação. Cidadania e Responsabilidade Social, Estudos Socioantropológicos, Raciocínio Lógico, Leitura e Produção de Textos e LGPD — texto da lei ficam como seções da trilha de SI. O catálogo oficial continua bloqueado até SI completo.

A regra completa da Grade está na seção **Grade da faculdade**. Estudo novo não herda a Grade da SI.

Catálogo oficial (`roadmap.sh/{slug}`): o catálogo continua bloqueado até a Trilha 0 completa. Depois disso, a UI pode sugerir o mapa oficial que fecha a próxima lacuna da Grade. A sugestão é opcional. Clicar na sugestão ou em qualquer outro mapa abre uma janela com o pedido para copiar e colar no chat: `Monta o estudo deste roadmap oficial e confere se está atualizado: https://roadmap.sh/{slug}`. O agente monta vídeos, Wikipedia, texto, quizzes, desafios e projetos no nível da SI. **Ver o mapa** continua disponível. O `serve.py` não gera aula nem completa vídeo sozinho. `/api/catalog/freshness` compara a árvore ao vivo com `data/catalog-content/{slug}.json`. Estudos gerados pelo usuário não entram nesse detector. Lógica, Textos e LGPD já estão na SI e não viram sugestão de mapa oficial.

## Não fazer

- Não commitar a menos que o usuário peça.
- Não colocar token, cookie ou e-mail em arquivo servido, log de chat ou README.
- Não usar material pago como fonte principal.
- Não marcar aula como Done só porque o roadmap.sh remoto diz Done.
- Não ligar aula de outra trilha na Grade da SI, nem completar disciplina com aula de outro assunto.
- Não colocar Python, SQL, Git, Docker, Kubernetes ou outra trilha do roadmap.sh como aula dentro da SI.
