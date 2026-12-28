# Study Quest — documentação do projeto

Study Quest é um aplicativo local de estudo gamificado. Ele organiza uma trilha em seções, blocos e aulas. Cada aula traz texto próprio, vídeo, leitura gratuita e uma checagem. O avanço depende de concluir a aula e acertar o quiz. No fim de cada seção há um desafio.

A trilha de referência é **SI + Grok**: Sistemas de Informação, o curso da faculdade, junto com a ponte **Grok Build**.

Pasta do app: `roadmap-quest/`. Endereço local: **http://localhost:8765/**.

---

## 1. Por que SI + Grok

### Por que começar por Sistemas de Informação

Sistemas de Informação é o curso da faculdade. Começar por essa trilha coloca o estudo no assunto que já faz parte da formação: dados, sistemas, processos, análise, projeto, desenvolvimento, infraestrutura, segurança, gestão e o uso da tecnologia dentro de uma organização.

A ordem não é a grade da universidade. A ordem é o roadmap de Information Systems do roadmap.sh: [Information Systems](https://roadmap.sh/ai/roadmap/information-systems-m21g9). Esse mapa vai dos conceitos básicos até temas avançados, numa sequência de aprendizado. A grade da faculdade continua visível na aba **Grade**, como checklist de cobertura. Ela mostra quais disciplinas do curso já foram cobertas. Ela não decide qual aula vem depois.

### Por que não estudar pelo material da universidade

O material da universidade é antigo e o PDF é chato. Um PDF longo entrega o conteúdo de uma vez, sem dizer o que fazer agora, sem vídeo curto do conceito e sem uma checagem logo depois da leitura. Fica fácil abrir, folhear e perder o ponto em que o estudo parou.

O Study Quest troca esse formato por uma aula por vez. Cada aula tem um caso concreto, um vídeo do tópico, uma leitura gratuita e uma pergunta de aplicação. A próxima aula só libera depois do quiz. O app lembra a aula em que a pessoa estava. O objetivo é estudar o mesmo curso de Sistemas de Informação de um jeito mais direto e utilizável.

A faculdade não foi descartada. As disciplinas da grade continuam no checklist **Grade**. Cidadania e Responsabilidade Social, Estudos Socioantropológicos, Raciocínio Lógico, Leitura e Produção de Textos e LGPD — texto da lei entram como seções da própria trilha de SI.

### Por que Grok junto com SI

Grok Build entra como ferramenta de trabalho, logo depois de Foundations. A ideia é usar um agent no ciclo de ponta a ponta: conversar, entender o problema, propor, construir, testar, ajustar requisitos, colocar em produção, receber feedback e dar suporte.

O diagnóstico de Sistemas de Informação continua com quem estuda. O agent ajuda a ler o código, mapear um fluxo e propor um incremento. A ponte Grok ensina a usar essa ferramenta sem entregar o problema inteiro a ela.

Por isso cada aula de SI tem o bloco **No seu trabalho**: uma ação prática daquele conceito, para levar o conteúdo para uma tarefa real.

### O que o projeto quer ser

O Study Quest é uma base reutilizável. A SI + Grok é a primeira trilha e o padrão de qualidade. Outros roadmaps podem entrar depois, com a mesma organização de aulas, vídeos, quizzes e desafios.

---

## 2. Como abrir o app

```powershell
cd roadmap-quest
.\abrir-study-quest.bat
```

Também dá para rodar `python serve.py` dentro de `roadmap-quest/`. Depois abra **http://localhost:8765/**.

`Ctrl+C` na janela do servidor fecha o app e libera a porta 8765.

Dependência: Python 3. A busca de vídeos usa `yt-dlp`, instalado pelo boot se faltar. Ver `requirements.txt`.

No início, `serve.py` prepara o ambiente e protege a conexão com o roadmap.sh. Quiz e desafio já revisados não são regenerados no start.

Se a interface parecer antiga depois de uma mudança, use **Ctrl+F5**.

---

## 3. A trilha SI + Grok

A trilha tem **379 aulas**. Dessas, 374 vêm da árvore de Sistemas de Informação, incluindo as seções de humanas, Lógica, Textos e LGPD, e 5 formam a ponte Grok Build.

A sequência de estudo é:

1. Foundations
2. Grok Build
3. Organizational Context
4. Data Management
5. Systems Analysis
6. System Design
7. Software Development
8. Infrastructure
9. Security and Privacy
10. Enterprise Systems
11. Analytics and Decision Support
12. Project and Service Management
13. Implementation and Operations
14. Governance and Strategy
15. Advanced Topics
16. Cidadania e Responsabilidade Social
17. Estudos Socioantropológicos
18. Raciocínio Lógico
19. Leitura e Produção de Textos
20. LGPD — texto da lei

Cidadania, Estudos Socioantropológicos, Raciocínio Lógico, Leitura e Produção de Textos e LGPD ficam dentro da SI e são opcionais: não travam a sequência principal.

### Seções de Sistemas de Informação

| Seção | Blocos |
|-------|--------|
| Foundations | Core Concepts, System Types, Information System Components |
| Organizational Context | Business Fundamentals, Process Analysis, Requirements Discovery |
| Data Management | Data Fundamentals, Database Concepts, Data Architecture |
| Systems Analysis | Analysis Techniques, Requirements Engineering, Systems Modeling |
| System Design | Design Principles, Architecture Patterns, User Experience |
| Software Development | Development Lifecycle, Development Practices, Application Integration |
| Infrastructure | Computing Platforms, Networks, Cloud Services |
| Security and Privacy | Security Fundamentals, Risk Management, Privacy and Compliance |
| Enterprise Systems | Enterprise Applications, Enterprise Architecture, Enterprise Integration |
| Analytics and Decision Support | Business Intelligence, Decision Support, Artificial Intelligence |
| Project and Service Management | Project Management, Agile Delivery, IT Service Management |
| Implementation and Operations | System Implementation, System Operations, Reliability Engineering |
| Governance and Strategy | IT Governance, Digital Strategy, Ethics and Sustainability |
| Advanced Topics | Research and Evaluation, Emerging Systems, Capstone Practice |
| Cidadania e Responsabilidade Social | Cidadania, Direitos e convivência, Ética e responsabilidade, Trabalho e organização, Tecnologia e sociedade |
| Estudos Socioantropológicos | Olhar das ciências sociais, Cultura, Diversidade, Desigualdade e vida social, Pessoas e sistemas |
| Raciocínio Lógico | Frase e valor, Premissa e conclusão, Todo e algum |
| Leitura e Produção de Textos | Ler com critério, Escrever com eixo, Formas de entrega |
| LGPD — texto da lei | O que a lei protege, Quando o tratamento cabe, Cuidado e resposta |

A maior parte dos blocos técnicos tem 7 aulas. Capstone Practice tem 11. Os blocos de humanas têm 4.

### Ponte Grok Build

A ponte entra depois de Foundations:

1. Introduction
2. Setting Up
3. First task
4. Requirements prompt
5. Test → feedback → iterate

Cada passo lê a aula correspondente do curso gratuito em [learn.grok.com](https://learn.grok.com). Setting Up lê a aula de abrir um codebase conhecido no Grok Build.

---

## 4. Como estudar uma aula

Cada aula tem:

| Parte | O que é |
|-------|---------|
| Resumo | O conceito explicado em português |
| O que dominar | Três ações observáveis daquele conceito |
| Exemplo | Um caso concreto desta aula |
| No seu trabalho | Uma ação prática para a próxima tarefa real. Não é o gabarito do Auto-check |
| Auto-check | Uma pergunta que só esta aula responde |
| Vídeos | Um ou dois vídeos do YouTube sobre o tópico |
| Leituras | Wikipedia, documentação gratuita e o roadmap |

Vídeos abrem no YouTube, em outra aba. A duração preferida é de 3 a 25 minutos. Curso acima de 45 minutos não entra.

Dá para marcar vídeo e leitura como vistos.

### Fluxo de uma aula

1. Abrir a aula. Ela fica **em progresso** sozinha.
2. Estudar resumo, exemplo, vídeo e leitura.
3. Clicar em **Concluir**. A aula vira concluída e dá XP igual aos minutos da aula.
4. Responder o quiz da aula.
5. Se acertar, **Seguir** abre a aula de baixo, já em progresso.

**Pular** marca a aula como pulada. Não dá XP e não libera a próxima aula.

Não existe botão **Em progresso**. Abrir uma aula ainda não concluída já a coloca em progresso. O app grava qual aula estava aberta e volta para ela quando o site é fechado e aberto de novo.

---

## 5. Regras de avanço

```text
Aula concluída
  → quiz da aula certo
  → próxima aula
Blocos da seção
  → quiz do bloco (3 perguntas, precisa acertar as 3)
  → próximo bloco
Seção validada
  → desafio da seção
  → próxima seção
Trilha 0 completa
  → catálogo oficial roadmap.sh
```

- O quiz da aula é obrigatório para liberar a aula seguinte. Ele usa um caso novo e pede aplicação do conceito.
- O quiz do bloco tem 3 perguntas novas e exige as 3 certas. Ele não repete o quiz da aula.
- O desafio da seção é um mini-projeto. A entrada vem dada. A pessoa monta a estrutura. O campo não entrega a definição nem o exemplo esperado. O gabarito fica oculto. Não é preciso entregar código. O desafio passa quando todos os campos estão certos.
- As seções opcionais da faculdade — Cidadania, Estudos Socioantropológicos, Raciocínio Lógico, Leitura e Produção de Textos e LGPD — ficam depois de Advanced Topics, nesta ordem, e seguem o mesmo unlock da seção anterior.
- A Trilha 0 e o anel de progresso contam só as seções obrigatórias. Uma aula entra na conta depois de concluída e com o quiz da aula certo.
- A aba **Quiz** revisa aulas cujo quiz do gate já foi acertado. A revisão não libera o gate e errar nela não volta a travar a trilha.

---

## 6. Telas do app

| Tela | Função |
|------|--------|
| Estudos | Lista as trilhas e permite montar um estudo novo a partir de uma URL do roadmap.sh |
| Estudar | Jornada: seções, blocos, aulas e o painel da aula |
| Desafio | Desafios de cada seção |
| Quiz | Revisão das aulas cujo quiz do gate já foi acertado |
| Grade | Checklist da grade da faculdade de Sistemas de Informação |
| Loja | Saldo de XP, recompensas, descanso, escudo, backup e conexões |
| Foco | Cronômetro de estudo |

A aula aberta fica marcada como **em progresso** na lista da trilha.

---

## 7. Gamificação

**1 XP = 1 minuto** de aula ou de estudo.

| Evento | XP |
|--------|----|
| Concluir uma aula | Minutos estimados da aula |
| Quiz da aula certo | 15 XP |
| Quiz do bloco gabaritado | 45 XP |
| Bloco completo | +30 XP |
| Seção completa | +100 XP |
| Desafio da seção | 120 XP |

Gastar XP na loja não rebaixa o nível.

### Níveis

| Nível | XP |
|-------|----|
| Estagiário | 0 |
| Júnior | 1.200 |
| Pleno | 3.500 |
| Sênior | 7.000 |
| Especialista | 12.000 |
| Staff | 20.000 |
| Principal | 32.000 |
| Analista SI | 48.000 |

### Loja

- Um episódio de anime: 60 XP, depois de 60 min de estudo no dia
- 1h de videogame: 120 XP, depois de 120 min de estudo no dia
- Dormir até tarde no fim de semana: 240 XP, só sábado e domingo
- Pedir delivery: 480 XP
- Filme no cinema: 600 XP
- Escudo de sequência: 180 XP, congela 1 dia
- Upgrade do setup: 12.000 XP

Há sequência de dias estudados, mapa de atividade e um ritmo de referência de cerca de 2 horas por dia.

O **Foco** conta minutos de estudo. Esses minutos entram no XP da aula.

---

## 8. Desafios da trilha SI + Grok

São 26 desafios. A maior parte das seções tem um. Lógica, Textos e LGPD guardam os três casos de cada tema.

| Seção | Desafio |
|-------|---------|
| Foundations | Mapa do sistema no balcão |
| Grok Build | Brief do agent (sem código) |
| Organizational Context | Quem mexe no quê |
| Data Management | Do caderno ao modelo |
| Systems Analysis | Requisitos do pedido digital |
| System Design | Desenho lógico do balcão |
| Software Development | Incremento pronto pra testar |
| Infrastructure | Onde roda o pedido |
| Security and Privacy | Acesso e dado do cliente |
| Enterprise Systems | Integrar ou não o estoque |
| Analytics and Decision Support | Pergunta que o dono precisa |
| Project and Service Management | Plano da semana |
| Implementation and Operations | Subir sem derrubar o rush |
| Governance and Strategy | Governança mínima |
| Advanced Topics | Próximo passo com IA no ciclo |
| Cidadania e Responsabilidade Social | Caso · Cidadania e Responsabilidade Social |
| Estudos Socioantropológicos | Caso · Estudos Socioantropológicos |
| Raciocínio Lógico | Casos de proposição, argumento e quantificador |
| Leitura e Produção de Textos | Casos de leitura, produção e textos do trabalho |
| LGPD — texto da lei | Casos de dado pessoal, base legal e deveres |

---

## 9. Grade da faculdade

A aba **Grade** lista os módulos da faculdade e mostra a cobertura em relação às aulas de SI daquela disciplina. A porcentagem sobe conforme essas aulas são concluídas com o quiz. Clique numa disciplina para ver as aulas ligadas. Se a trilha não cobre a disciplina, ela aparece como lacuna. Cobertura parcial mostra as aulas ligadas e o que falta. A média usa só as disciplinas que têm aulas ligadas. A Grade não muda a ordem de estudo. A conferência está em `GRADE-SI.md`. Programação, SQL, Git, Docker e Kubernetes ficam para trilhas futuras do roadmap.sh, como estudo próprio.

Módulos registrados:

- Arquitetura Tech e Soft Skills
- Lógica de Programação Aplicada e Resolução de Problemas
- Sistemas Operacionais, Modelagem de Dados e Web
- Programação, Banco de Dados e Segurança
- Estruturas de Dados e Orientação a Objetos
- Cloud Computing e Inovação
- Engenharia de Software e Paradigmas
- Administração de Dados e Serviços
- Qualidade de Software e Dados Não Relacionais
- Sistemas Distribuídos, Cidadania e Responsabilidade Social
- Infraestrutura Avançada e Governança de TI
- Inteligência Analítica
- Gestão de Projetos e Negócios Digitais
- Big Data e Iot
- Empreendedorismo Tech, Startups e IA
- Estratégia, Ética e Redes/TI

---

## 10. Depois da Trilha 0

Quando a Trilha 0 está completa, o **Catálogo roadmap.sh** libera cerca de 98 roadmaps oficiais, em ordem de evolução: fundamentos de computação, web, git e SQL, backend, dados, IA, arquitetura, papéis e especializações.

O catálogo não é preenchido automaticamente. Depois da Trilha 0, o app pode sugerir o mapa oficial que fecha a próxima lacuna da Grade. A sugestão é opcional. Clicar na sugestão ou em qualquer mapa abre a janela para copiar o pedido e colar no chat. O agente monta o estudo no nível da SI. **Ver o mapa** continua disponível.

---

## 11. Onde o progresso fica

O progresso fica no navegador, em `localStorage`, na chave `studyquest.progress`.

Estados de uma aula:

- **a fazer**
- **em progresso**
- **concluída**
- **pulada**

A aula aberta fica em progresso automaticamente. O campo `resumeLessonId` guarda a aula de retomada.

Opcionalmente:

- **Google Drive** guarda uma cópia do progresso.
- **roadmap.sh** espelha o estado da aula na conta do site. Concluir marca **done**. A aula em progresso marca **learning**. O token fica em `%USERPROFILE%\.studyquest\roadmap-token`, fora da pasta servida. XP, quizzes e desafios continuam locais.
- **Backup JSON** exporta e importa o progresso.

XP, sequência e loja são compartilhados entre estudos. Aulas, quizzes e desafios ficam separados por trilha.

---

## 12. Como o projeto está organizado

```text
Gameficação/
  README.md
  AGENTS.md
  DOCUMENTACAO.md
  roadmap-quest/
    index.html
    serve.py
    abrir-study-quest.bat
    AGENTS.md
    LESSON-QUALITY.md
    STRATEGY.md
    README.md
    css/app.css
    js/
    data/
    sync/
```

### Interface

| Arquivo | Função |
|---------|--------|
| `index.html` | Estrutura da página |
| `css/app.css` | Visual |
| `js/app.js` | Jornada, aula, quiz, loja e progresso |
| `js/gates.js` | Regras de liberação |
| `js/gamification.js` | XP, níveis, sequência e loja |
| `js/roadmap.js` | Leitura da árvore e inserção da ponte Grok |
| `js/studies.js` | Registro de estudos e fatia de progresso de cada trilha |
| `js/projects.js` | Validação dos desafios |
| `js/quiz-ui.js` | Aba de revisão |
| `js/catalog-ui.js` | Catálogo oficial |
| `js/roadmap-sync.js` | Cliente da ponte com o roadmap.sh |
| `js/drive.js` | Cópia opcional no Google Drive |
| `js/progress-io.js` | Exportar e importar progresso |

### Dados

| Arquivo | Função |
|---------|--------|
| `data/studies.json` | Menu de trilhas |
| `data/roadmaps/information-systems-m21g9.json` | Árvore de Sistemas de Informação |
| `data/si-topics.json` | Aulas da SI + Grok |
| `data/si-quizzes.json` | Quizzes da aula e do bloco |
| `data/projects.json` | Desafios |
| `data/grok-bridge.json` | Ponte Grok Build |
| `data/grade-map.json` | Grade da faculdade |
| `GRADE-SI.md` | Conferência da Grade: aulas ligadas, lacunas e trilhas futuras |
| `data/si-lesson-copy/` | Textos revisados das aulas |
| `data/free-facts-cache.json` | Cache das leituras |
| `data/roadmap-id-map.json` | Ligação entre aula do Study Quest e tópico do roadmap.sh |
| `data/roadmap-catalog.json` | Catálogo oficial |
| `data/career-order.json` | Ordem dos roadmaps depois da Trilha 0 |
| `data/studies/{id}/` | Estudos novos |

### Servidor e pipeline

| Arquivo | Função |
|---------|--------|
| `serve.py` | Servidor local e ponte de progresso |
| `sync/ingest_study.py` | Monta o rascunho de um estudo novo |
| `sync/build_local_gap_studies.py` | Monta o rascunho local quando a API oficial não tem o mapa |
| `sync/merge_local_gaps_into_si.py` | Coloca Lógica, Textos e LGPD como seções da SI |
| `sync/build_grade_si.py` | Regenera `GRADE-SI.md` |
| `sync/search_videos.py` | Busca vídeos |
| `sync/video_quality.py` | Filtra vídeos |
| `sync/fetch_free_facts.py` | Busca e limpa leituras |
| `sync/roadmap_bridge.py` | Espelha progresso no roadmap.sh |
| `sync/sync_roadmap.py` | Atualiza a árvore |
| `sync/sync_catalog.py` | Atualiza o catálogo |

---

## 13. Qualidade das aulas

A barra está em `roadmap-quest/LESSON-QUALITY.md`.

Cada aula precisa ser específica daquele conceito. Um texto que só troca o título do tópico não passa.

Vídeos:

- O vídeo ensina o conceito da aula.
- Não se repete o mesmo vídeo em aulas diferentes.
- Preferência de 3 a 25 minutos.
- Vídeo indisponível sai.

Leituras:

- A primeira leitura é a página do conceito.
- O extrato é o texto da fonte, fechado numa frase completa.
- Se o conceito está numa seção, a URL guarda essa âncora.

Quizzes:

- O enunciado é uma situação nova daquele conceito. Não repete o exemplo da aula e não fecha a conclusão.
- A pergunta cobra aplicação ou distinção.
- Há 4 opções. Os distratores são erros plausíveis do mesmo bloco.
- A opção certa não copia o resumo da aula.
- A explicação diz por que a leitura do caso pede aquele conceito.
- O quiz do bloco usa 3 perguntas novas.

---

## 14. Criar outra trilha

Cole a URL de um roadmap.sh em **Estudos → Montar estudo**, ou rode:

```powershell
py -3 sync\ingest_study.py --url "https://roadmap.sh/ai/roadmap/SEU-SLUG" --title "Nome"
```

Isso gera um rascunho. Depois é preciso revisar aula por aula até o padrão da SI. O pipeline está em `roadmap-quest/AGENTS.md`.

A trilha `information-systems` é a referência e não deve ser sobrescrita por outro estudo. A trilha nova fica separada da SI e da Grade da faculdade. A Grade continua medindo só a cobertura da SI, conforme `GRADE-SI.md`.

---

## 15. Como usar no dia a dia

1. Abrir o servidor e entrar em **http://localhost:8765/**.
2. Escolher o estudo **Sistemas de Informação**.
3. Estudar a aula aberta.
4. Concluir a aula e acertar o quiz.
5. Seguir para a aula de baixo.
6. No fim do bloco, fazer o quiz do bloco.
7. No fim da seção, fazer o desafio.
8. Usar **Grade** só para ver a cobertura da faculdade.

---

## 16. Documentos relacionados

- `roadmap-quest/README.md` — como rodar e estudar
- `roadmap-quest/STRATEGY.md` — estratégia da trilha
- `roadmap-quest/AGENTS.md` — pipeline de um estudo novo
- `roadmap-quest/LESSON-QUALITY.md` — barra de qualidade das aulas
- `GRADE-SI.md` — conferência da Grade da faculdade com as aulas de SI, as lacunas e as trilhas futuras
