# Barra da aula — Study Quest

Este arquivo é a regra de texto. A trilha de Sistemas de Informação é a referência **depois** da revisão aula a aula. A base automática não chega sozinha nessa barra.

Leia isto antes de montar ou aprofundar qualquer estudo. O pipeline está em `AGENTS.md`.

## O que uma aula precisa ter

Cada folha tem `summary`, `learn`, `example`, `jobBridge`, `check`, `videos` e `reads`.

- `summary`: ensina o conceito em português, em 2 a 4 frases. A fonte livre ancora o fato. O resumo não cola o parágrafo da Wikipedia em inglês.
- `learn`: 3 ações observáveis daquele conceito.
- `example`: um caso concreto **desta** aula. Aulas vizinhas não abrem com a mesma frase.
- `jobBridge`: o que fazer na próxima tarefa real, específico do conceito.
- `check`: uma pergunta que só esta aula responde.
- `videos`: 1 ou 2 vídeos do tópico. Sem repetir vídeo entre aulas. O título precisa ensinar aquele conceito. Palavra igual em outro domínio não vale (sistema aberto de física, contrato de semáforo, armazenamento de bateria).
- Duração preferida: 3 a 25 minutos. Acima de 45 minutos, curso completo ou aula de várias horas sai. Entre 26 e 45 só fica se for o melhor vídeo livre daquele conceito.
- Busca de vídeo: a query nomeia o conceito e o uso. Não use só “{título} explained”, “{estudo} tutorial” nem “information systems tutorial”.
- `reads`: Wikipedia e/ou documentação gratuita que seja o conceito da aula. Página sem relação com o título sai. Não repita a mesma página-base da seção em todas as aulas.
- `officialLinks`: página oficial do conceito, da lei ou do mapa da trilha. Sem fonte oficial confiável, `officialLinksPending` registra a pendência. Não invente URL.
- Wikipedia: descarte página ausente, desambiguação e redirecionamento para outro conceito. Se existir página ou seção mais específica, use essa. Âncora de seção vale quando a seção é o conceito (custo de nuvem, modelo de implantação, retrospectiva). Depois de um redirecionamento do mesmo conceito, grave a URL canônica. Se o redirecionamento cai numa seção, guarde o fragmento na URL.
- A primeira leitura Wikipedia é a página do conceito da aula. Uma página vizinha (ETL numa aula de integração, ERP numa aula de cadeia) pode ficar depois; não abre a aula.
- O `extract` da fonte é o texto da página confirmada. Não invente URL nem cole um resumo da aula no lugar do extrato. Extrato que só parafraseia a aula, corta a frase no meio ou troca a segunda frase por um comentário da aula volta para o texto da fonte. O extrato fecha numa frase completa, sem reticências de corte, e não leva marcador de seção, See also nem References. Quando a leitura é uma seção, o extrato é o texto dessa seção, sem o marcador do título.
- Vídeo indisponível sai. Troque por outro vídeo livre do mesmo conceito, com duração preferida de 3 a 25 minutos.
- A URL da fonte é a mesma da primeira leitura Wikipedia, com o fragmento quando a leitura é uma seção. A fonte não fica no lead da página-base se a aula abre a seção.
- O cache `data/free-facts-cache.json` acompanha a fonte revisada: mesma URL, mesmo extrato. Cache velho não acrescenta segunda Wikipedia numa aula que já tem a leitura do conceito.
- Alias ou título curto que redireciona para outro conceito sai. Use a página do conceito da aula (construção de software na implementação, organização funcional nas funções de negócio, relação com fornecedor na gestão de fornecedor de TI).
- Ponte Grok Build: cada passo lê a aula correspondente do curso gratuito em `learn.grok.com`, não a página inicial do site. Setting Up lê `Open a codebase you know in Grok Build`, não a aula de introdução. O extrato do curso é um trecho contínuo da aula, sem juntar frases de parágrafos diferentes.
- desafio da seção: o cenário fica no caso. Não acrescente lista solta de termos da Wikipedia nem dica que manda usar “âncoras” genéricas.

## O que deixa a trilha genérica

A aula falha se o texto só troca o título dentro do mesmo molde.

Sinais de molde:

- a mesma cena se repete em todas as aulas da seção;
- o resumo, o exemplo e a ponte repetem a definição e o mesmo fechamento;
- `learn` começa igual em aulas diferentes, só muda o nome do tópico;
- `check` é a mesma pergunta com o título substituído;
- o quiz cola a definição no enunciado ou usa a definição como resposta;
- o quiz repete o exemplo da aula, ou o enunciado já fecha a conclusão que a pergunta cobra;
- o quiz do bloco repete a pergunta da aula, ou pergunta se a pessoa “fechou o bloco” em vez de cobrar o conteúdo;
- o desafio entrega a definição no `hint` ou o exemplo esperado no `placeholder`;
- a Wikipedia devolvida não é o conceito (People como povo, Data como binário, Constraints como matemática, Autonomous Systems como sistema autônomo da Internet, Service Contract como SLA, Capacity planning como capacidade de fábrica, Software configuration como configuração de computador, Dashboard como painel de carro, Retrospective como “olhar para trás” genérico).
- a leitura é a página-base da seção quando já existe página do conceito da aula.
- o extrato não é o texto da fonte: paráfrase da aula, frase cortada, ou título de seção colado no começo.
- a URL da fonte diverge da primeira leitura, inclusive quando a leitura tem âncora de seção.
- o vídeo tem a palavra do título, mas ensina outro domínio, curso longo ou lista de produto no lugar do conceito.

Um caso recorrente do estudo pode existir no **desafio da seção**. Ele não pode ser o corpo de todas as aulas.

## Quiz

A aula ensina o conceito. O quiz cobra o uso desse conceito num caso novo. Difícil o bastante para pedir raciocínio próprio; possível para quem estudou. Sem pegadinha e sem fato escondido fora do enunciado e da aula.

- Enunciado = situação nova daquele conceito. Não reutiliza o `example` da aula e não fecha a conclusão.
- A pergunta cobra aplicação ou distinção. Reconhecer a frase do resumo não basta.
- 4 opções. A certa não copia o `summary`, o `example` nem o `check`.
- Distratores plausíveis do mesmo `scenario`: misturar o conceito vizinho, ficar no rótulo, ou parar no dado sem a decisão. Comprimento parecido com a opção certa. Distratora de outro caso, outra empresa ou outra aula não passa.
- `explain` diz o acerto no caso e o erro de cada distratora nesse mesmo caso.
- Bloco: 3 perguntas novas, diferentes das perguntas das aulas. Pelo menos uma separa dois conceitos vizinhos do bloco. Acertar as 3.
- Se o sentido das perguntas mudar, subir `version` em `quizzes.json`.

## Desafio

- Caso novo da seção. O cenário descreve o problema e para antes da solução.
- `hint` e `placeholder` nomeiam o campo. Não entregam a definição nem o exemplo esperado.
- A pessoa classifica, ordena ou decide com o vocabulário da seção.
- Gabarito oculto, com sinônimos. Sem entrega de código.
- A troca de seção continua sendo o desafio. O quiz do bloco libera o próximo módulo.

## Grok e humanas

A ponte Grok segue a mesma barra: cada passo tem caso próprio, ação observável e quiz da ação.

Cidadania e Estudos Socioantropológicos já entram como seções da SI. O texto delas é o modelo de aula específica. O quiz dessas aulas cobra a ação do `check`, não a definição decorada.

## Como revisar um estudo novo

1. Gerar a base com `py -3 sync/ingest_study.py --url URL`, a partir de `roadmap-quest/`.
2. Ler `LESSON-QUALITY.md`.
3. Reescrever cada aula. Não marcar o estudo como padrão SI enquanto o texto ainda for molde.
4. Conferir vídeo, leitura, `officialLinks` ou `officialLinksPending`, quiz e desafio. O quiz da aula usa caso novo. Opções e `explain` ficam nesse caso. O quiz do bloco não repete a pergunta da aula. O desafio não entrega o gabarito no campo.
5. Comparar cada `extract` com o texto atual da fonte. Paráfrase, frase cortada e marcador de seção voltam para o texto da página ou da seção.
6. Conferir se a URL da fonte é a da primeira leitura, com o fragmento da seção, e se o cache guarda essa mesma fonte.
7. Validar o JSON do estudo. Rodar `py -3 sync\audit_rules.py` e `py -3 sync\audit_lesson_copy.py`.
8. Se a revisão achar algo abaixo da barra, corrigir na hora. Repetir a varredura até não restar fonte livre melhor.
9. Se o estudo for SI, conferir `data/grade-map.json` e `GRADE-SI.md`: cada disciplina só lista aula que cobre aquele conteúdo; o que faltar fica em `gap`.
10. Se o estudo for outra trilha, mantenha-a separada da SI e da Grade. A trilha nova não entra como aula da faculdade de SI.
11. Não rode `generate_quizzes.py --force` nem `build_projects.py --force` enquanto o banco estiver `reviewed: true`, salvo pedido explícito de rascunho novo.

A base automática já aplica o filtro de vídeo (`sync/video_quality.py`), recusa página Wikipedia ausente ou de desambiguação e grava query com o conceito da aula. Isso ainda é rascunho. A revisão aula a aula continua obrigatória.

SI (`information-systems`) não é sobrescrita por ingest de outro estudo. Correção da própria SI só acontece quando o pedido é aprofundar a trilha de referência. Não rode `curate_lessons.py` para “melhorar” a SI: aula sem `textCurated` volta ao molde. O boot avisa se o script estiver mais novo e não recura a SI já gravada.

## Grade e trilha nova

A Grade da faculdade não completa uma disciplina com aula de outro assunto. Cobertura parcial guarda só a parte que a SI ensina e registra o resto em `gap`. Sem cobertura, a disciplina fica como lacuna. A média usa só disciplinas com aulas ligadas.

A conferência da Grade está em `GRADE-SI.md`. Python, SQL, JavaScript, Git, estruturas de dados, Java, Docker, Kubernetes, MongoDB e AI Engineer são trilhas próprias do roadmap.sh, revisadas com esta barra, depois da Trilha 0. Elas preenchem o estudo técnico que a SI não ensina. Elas não viram aula dentro da SI e não entram na Grade da faculdade.

Antes de tratar uma lacuna como ausente no roadmap.sh, confira a API oficial. Estatística aparece em `data-analyst`, `bi-analyst`, `ai-data-scientist` e `machine-learning`. Escrita técnica aparece em `technical-writer`. Lógica formal e o texto da LGPD não têm roadmap oficial. Sem mapa oficial, o conteúdo local ainda passa por esta barra. A base sai de `sync/local_gap_curricula.py` e `sync/build_local_gap_studies.py`. A revisão confere página do conceito, seção com fragmento, extract da fonte e vídeo do tópico. Depois, `sync/merge_local_gaps_into_si.py` coloca Raciocínio Lógico, Leitura e Produção de Textos e LGPD — texto da lei como seções da SI, nesta ordem.

## Não fazer

- Não entregar lista de links no lugar da aula.
- Não usar material pago como caminho principal.
- Não inventar URL.
- Não gravar token, cookie ou e-mail em arquivo servido.
