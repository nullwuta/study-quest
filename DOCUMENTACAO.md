# Study Quest — documentação do projeto

Study Quest é um aplicativo local de estudo gamificado. Ele organiza uma trilha em seções, blocos e aulas. Cada aula traz texto próprio, vídeo, leitura gratuita e um quiz. O avanço depende de concluir a aula e acertar o quiz. No fim de cada seção há um desafio.

A trilha de referência é **SI + Grok**: Sistemas de Informação, o curso da faculdade, junto com a ponte **Grok Build**.

Pasta do app: `roadmap-quest/`. Endereço local padrão: **http://localhost:8765/**.

Neste Windows, `DOCUMENTACAO.md` e `documentacao.md` são o mesmo ficheiro. Não existe `README_3.md` neste repositório. O guia curto de uso está em `README.md`.

---

## 1. Visão geral

### O que o site faz

O Study Quest troca o estudo por PDF longo por uma aula de cada vez. A pessoa lê o conceito, vê um caso, assiste a um vídeo curto, abre uma leitura gratuita e responde o quiz. A próxima aula só libera depois desse acerto.

A ordem de estudo não é a grade da faculdade. A ordem é o roadmap de Information Systems do roadmap.sh, com a ponte Grok logo depois de Foundations. A grade continua visível na aba **Grade**, como checklist de cobertura.

### Como rodar

1. Instale o Python 3.
2. Entre em `roadmap-quest/` e inicie o servidor:

```powershell
cd roadmap-quest
.\abrir-study-quest.bat
```

O `.bat` chama `py -3 -u serve.py`. Também dá para rodar `py -3 serve.py` nessa pasta.

3. Abra **http://localhost:8765/**.
4. **Ctrl+C** na janela do servidor fecha o app e libera a porta.

Se a porta 8765 estiver ocupada, `serve.py` tenta a porta seguinte, até 30 acima, e imprime a URL nova. O endereço combinado do projeto continua sendo 8765.

No start, `serve.py` cria `config.js` se faltar, instala `yt-dlp` se precisar e atualiza o catálogo quando estiver velho. Quiz e desafio já revisados não são regenerados.

Se a interface parecer antiga depois de uma mudança, use **Ctrl+F5**.

### Pastas e ficheiros principais

```text
Gameficação/
  README.md                 como abrir e estudar
  DOCUMENTACAO.md           este guia
  GRADE-SI.md               conferência da Grade da faculdade
  AGENTS.md                 regras curtas para montar estudo
  roadmap-quest/
    index.html              estrutura da página
    abrir-study-quest.bat   atalho do servidor no Windows
    serve.py                servidor local, boot e pontes opcionais
    config.example.js       modelo do Client ID do Drive
    config.js               Client ID local; não vai para o git
    css/app.css
    js/
    data/
    sync/
```

| Ficheiro | Função |
|----------|--------|
| `js/app.js` | Jornada, aula, quiz, loja e progresso |
| `js/gates.js` | Regras de desbloqueio |
| `js/gamification.js` | XP, níveis, sequência e loja |
| `js/roadmap.js` | Árvore da SI e inserção da ponte Grok |
| `js/studies.js` | Registro de estudos e fatia de progresso de cada trilha |
| `js/projects.js` | Validação dos desafios |
| `js/quiz-ui.js` | Aba de revisão |
| `js/quiz-priority.js` | Ordem opcional da revisão |
| `js/catalog-ui.js` | Catálogo oficial |
| `js/roadmap-sync.js` | Cliente da ponte com o roadmap.sh |
| `js/drive.js` | Cópia opcional no Google Drive |
| `js/progress-io.js` | Exportar e importar progresso |
| `data/studies.json` | Menu de trilhas |
| `data/roadmaps/information-systems-m21g9.json` | Árvore de Sistemas de Informação |
| `data/si-topics.json` | Aulas da SI, da ponte Grok e das seções locais |
| `data/si-quizzes.json` | Quiz da aula e quiz do bloco |
| `data/projects.json` | Desafios |
| `data/grok-bridge.json` | Passos da ponte Grok |
| `data/grade-map.json` | Grade da faculdade |
| `data/roadmap-catalog.json` | Catálogo oficial |
| `data/career-order.json` | Ordem do catálogo |
| `data/studies/{id}/` | Estudos novos |

`config.js`, token do roadmap.sh, cookie e e-mail ficam fora do git.

---

## 2. Arquitetura e fluxo do usuário

### Telas

| Tela | Função |
|------|--------|
| Estudos | Lista as trilhas e monta um estudo novo a partir de uma URL do roadmap.sh |
| Estudar | Jornada: seções, blocos, aulas e o painel da aula |
| Desafio | Desafios de cada seção |
| Quiz | Revisão das aulas cujo quiz do gate já foi acertado |
| Grade | Checklist da faculdade |
| Loja | XP, recompensas, descanso, escudo, backup e conexões |
| Foco | Cronômetro de estudo |

### Trilha 0

A Trilha 0 é o caminho obrigatório:

1. Foundations
2. Grok Build
3. Organizational Context até Advanced Topics

São 14 seções obrigatórias da SI mais a ponte Grok. A Trilha 0 conta **303 aulas**: 298 da SI obrigatória e 5 da ponte. A trilha inteira tem **379 aulas**: 374 da árvore de SI e 5 da ponte.

Depois de Advanced Topics vêm as seções opcionais da faculdade, nesta ordem:

- Cidadania e Responsabilidade Social
- Estudos Socioantropológicos
- Raciocínio Lógico
- Leitura e Produção de Textos
- LGPD — texto da lei

Essas seções têm **76 aulas**. Elas cobrem a Grade. Elas não entram na conta da Trilha 0 nem no anel de progresso. Elas abrem em sequência: cada uma espera aulas, quizzes e desafio da seção anterior.

O catálogo oficial, com 98 roadmaps, abre só quando a Trilha 0 está completa, incluindo aulas, quizzes e desafios das seções obrigatórias. A lista do catálogo segue a ordem do catálogo. A sugestão segue as lacunas da Grade.

### Desbloqueio

```text
Aula concluída (Done)
  → quiz da aula certo
  → próxima aula

Todas as aulas do bloco concluídas e com quiz certo
  → quiz do bloco (3 perguntas, as 3 certas)
  → próximo bloco

Seção com aulas, quizzes de aula e quizzes de bloco certos
  → desafio da seção, com todos os campos certos
  → próxima seção

Trilha 0 completa
  → catálogo do roadmap.sh
```

- Abrir uma aula ainda não concluída coloca a aula **em progresso**.
- **Concluir** marca Done e pede o quiz da aula.
- **Pular** não dá XP e não libera a próxima aula.
- O quiz da aula usa um caso novo. O quiz do bloco tem perguntas próprias.
- A aba **Quiz** revisa aulas cujo quiz do gate já foi acertado. Errar na revisão não trava a trilha. **Priorizar revisão** é opcional e só muda a ordem dessa aba: erro recente primeiro, depois o mesmo bloco.
- O anel de progresso conta aulas obrigatórias concluídas e com o quiz da aula certo.
- A Grade conta a aula do mesmo jeito: Done e quiz da aula certo.

A versão do banco de quizzes entra no gate. Se `si-quizzes.json` subir de `version`, a próxima abertura do app invalida acertos gravados na versão anterior. Não suba a versão sem necessidade.

### XP

**1 XP = 1 minuto.**

| Evento | XP | Campo |
|--------|----|--------|
| Concluir uma aula | Minutos da aula ainda não creditados pelo Foco | minutos da aula |
| Quiz da aula certo, na primeira vez | 15 | `xpPerCorrect` |
| Quiz do bloco gabaritado, na primeira vez | 45 | `xpTopicPass` |
| Revisão com 3 ou mais perguntas e gabarito, uma vez por dia | 40 | `xpPerfectBonus` |
| Última aula do bloco marcada Done | +30 | bônus de bloco em `gamification.js` |
| Última aula da seção marcada Done | +100 | bônus de seção em `gamification.js` |
| Desafio da seção | 120 | `xpPass` em `projects.json` |

O quiz da aula tem uma pergunta, então o bônus perfeito vale na rodada de revisão, não no gate de uma aula só. Gastar XP na loja não rebaixa o nível.

Níveis: Estagiário 0, Júnior 1.200, Pleno 3.500, Sênior 7.000, Especialista 12.000, Staff 20.000, Principal 32.000, Analista SI 48.000.

Loja: com o bloqueio de estudo ligado, qualquer compra pede 30 min no dia. Anime pede 60 min. Videogame pede 120 min. Os demais valores estão na própria Loja.

### Persistência

O progresso fica no navegador, em `localStorage`, na chave `studyquest.progress`.

Estados de uma aula: **a fazer**, **em progresso**, **concluída**, **pulada**.

XP, sequência e loja são globais. Aulas, quizzes, desafios e a versão do banco ficam na fatia do estudo ativo: `nodes`, `projects`, `quizAnswered`, `topicQuizzes`, `resourceChecks`, `remoteDone`, `lessonFocusMin`, `quizBankVersion`, `resumeLessonId`.

A Loja exporta e importa esse progresso em JSON. Trocar de navegador sem backup perde o progresso local.

---

## 3. Esquema dos dados

### `si-quizzes.json`

```json
{
  "version": 13,
  "reviewed": true,
  "xpPerCorrect": 15,
  "xpPerfectBonus": 40,
  "xpTopicPass": 45,
  "note": "texto curto da revisão",
  "questions": {
    "id-da-aula": {
      "scenario": "caso novo",
      "prompt": "pergunta",
      "options": ["...", "...", "...", "..."],
      "answer": 0,
      "explain": "por que a opção certa lê o caso"
    }
  },
  "topics": {
    "id-do-bloco": {
      "title": "Nome do bloco",
      "questions": [
        {
          "id": "id-do-bloco::c0",
          "scenario": "caso novo",
          "prompt": "pergunta",
          "options": ["...", "...", "...", "..."],
          "answer": 1,
          "explain": "por que a opção certa lê o caso"
        }
      ]
    }
  }
}
```

Regras:

- `questions` tem uma entrada por aula. A chave é o id da aula em `si-topics.json`.
- `topics` tem um bloco por módulo. Cada bloco tem 3 perguntas, com id `bloco::c0`, `bloco::c1`, `bloco::c2`.
- `answer` é o índice, começando em 0, da opção certa em `options`.
- Há sempre 4 opções.
- O cenário não repete o exemplo da aula e não entrega a resposta.
- `explain` justifica a opção certa e diz por que as distratoras principais não leem o caso.
- Não renomeie ids existentes. O progresso salvo usa esses ids.
- `reviewed: true` impede o gerador e o boot de reescreverem o banco.
- Subir `version` invalida acertos da versão anterior na próxima abertura.

O banco atual está na versão 13, com 379 quizzes de aula e 62 blocos.

### `si-topics.json`

Cada aula em `nodes` usa o mesmo id do quiz. Campos principais: `title`, `sectionId`, `topicId`, `summary`, `learn`, `example`, `jobBridge`, `check`, `videos`, `reads`. A barra de texto está em `roadmap-quest/LESSON-QUALITY.md`.

### Árvore da SI

`data/roadmaps/information-systems-m21g9.json` tem seções, tópicos e folhas. A folha é a aula. Seções com `optional: true` são as da faculdade. A ponte Grok não está nessa árvore: `roadmap.js` insere a seção `grok-bridge` depois de Foundations, com o bloco `grok-bridge-core` e os ids `grok-bridge/...`.

### `projects.json`

```json
{
  "version": 6,
  "xpPass": 120,
  "passRatio": 1,
  "reviewed": true,
  "projects": [
    {
      "id": "proj-foundations",
      "afterSectionId": "foundations",
      "title": "nome do desafio",
      "scenario": "caso",
      "fields": [{ "id": "inputs", "label": "...", "type": "tokens" }],
      "answer": { "inputs": { "anyOf": ["..."] } }
    }
  ]
}
```

`passRatio: 1` exige todos os campos certos. O gabarito fica em `answer` e não aparece na tela. Há 26 desafios. Lógica, Textos e LGPD guardam os três casos de cada seção.

### `studies.json`

Cada estudo aponta para a árvore, as aulas, os quizzes e os desafios. A SI é `information-systems`, `kind: "si"`, `grade: true`. Estudo novo não recebe Grade.

### `grade-map.json`

Módulos da faculdade e disciplinas. Cada disciplina lista aulas de SI que cobrem aquele conteúdo. Cobertura parcial guarda `gap`. Sem cobertura, a lista fica vazia e `gap` diz o que falta. `GRADE-SI.md` é gerado a partir desse mapa. Data mining e Data Mining são disciplinas distintas. As duas Inteligência Artificial também.

### Progresso salvo

`quizAnswered[id]` guarda `correct`, `gatePassed`, `at` e `v`. `topicQuizzes[id]` guarda `passed`, `score`, `at` e `v`. `v` é a versão do banco no momento do acerto. Apagar ou renomear um id deixa o progresso órfão.

---

## 4. Automação e `sync/`

Rode os comandos a partir de `roadmap-quest/`.

| Comando | Quando usar |
|---------|-------------|
| `py -3 sync\ingest_study.py --url URL --title "Nome"` | Rascunho de um estudo novo a partir do roadmap.sh |
| `py -3 sync\generate_quizzes.py` | Gera quiz só se o banco revisado não existir |
| `py -3 sync\generate_quizzes.py --force` | Recria o rascunho e apaga a revisão atual |
| `py -3 sync\build_projects.py` | Gera desafios só se o banco revisado não existir |
| `py -3 sync\build_projects.py --force` | Recria os desafios e apaga a revisão atual |
| `py -3 sync\sync_roadmap.py` | Atualiza a árvore da SI em `data/roadmaps/` |
| `py -3 sync\sync_catalog.py` | Atualiza `data/roadmap-catalog.json` |
| `py -3 sync\build_roadmap_id_map.py` | Religa aula do Quest ao tópico do roadmap.sh |
| `py -3 sync\enrich_official_links.py` | Completa link oficial só onde ainda falta; não troca link já gravado |
| `py -3 sync\search_videos.py` | Busca vídeos com yt-dlp |
| `py -3 sync\build_video_bank.py` | Monta o banco de vídeos |
| `py -3 sync\fetch_free_facts.py` | Busca leituras gratuitas |
| `py -3 sync\build_grade_si.py` | Regenera `GRADE-SI.md` |
| `py -3 sync\audit_rules.py` | Confere regras, quizzes e desafios |
| `py -3 sync\build_local_gap_studies.py` | Rascunho local quando não há mapa oficial |
| `py -3 sync\merge_local_gaps_into_si.py` | Coloca Lógica, Textos e LGPD como seções da SI |
| `py -3 sync\audit_lesson_copy.py` | Confere o texto das aulas |

`--force` serve para rascunho novo. Não use `--force` em `generate_quizzes.py` nem em `build_projects.py` enquanto o banco estiver `reviewed: true`, salvo pedido explícito de regenerar. O boot também preserva banco revisado.

`curate_lessons.py` e `deepen_si_lessons.py` não são o caminho para aprofundar a SI. Aula sem `textCurated` pode voltar ao molde. O boot avisa se `curate_lessons.py` estiver mais novo que `si-topics.json` e não recura a SI já gravada.

A base automática ainda é rascunho. Estudo novo via `ingest_study.py` só fecha a revisão com opções e `explain` no mesmo `scenario`, `officialLinks` ou pendência explícita, JSON válido, `audit_rules.py` e `audit_lesson_copy.py`. Não use `--force` em banco `reviewed: true` por padrão. A SI `information-systems` não é sobrescrita por um estudo novo.

---

## 5. Integrações opcionais

Tudo abaixo é local e opcional. O estudo funciona sem essas conexões.

**roadmap.sh.** Na Loja, cole o cookie da sessão só no localhost. O token fica em `%USERPROFILE%\.studyquest\roadmap-token`, fora da pasta do projeto. O sync espelha Done e learning. XP, quizzes e desafios continuam locais. Não coloque token, cookie ou e-mail em ficheiro do repositório, README ou conversa.

**Google Drive.** Crie um cliente OAuth, use a origem `http://localhost:8765` e grave o Client ID em `roadmap-quest/config.js`. O modelo está em `config.example.js`. `config.js` não vai para o git. O Drive guarda uma cópia do progresso na pasta `StudyQuest`.

**Backup.** A Loja exporta e importa o progresso em JSON.

Nunca versione `config.js`, `.roadmap-token`, `.env` nem o token em `%USERPROFILE%\.studyquest\`.

---

## 6. Manutenção e checklist

### Editar uma aula

1. Altere a aula em `data/si-topics.json`, sem mudar o id.
2. Se o caso ou o conceito mudou, revise o quiz da mesma chave em `data/si-quizzes.json`.
3. Mantenha `scenario`, `prompt`, 4 `options`, `answer` e `explain`.
4. Não suba `version` se só corrigiu distratora ou explicação e o sentido do gate continua o mesmo. Suba `version` quando a pergunta certa mudar para quem já tinha acertado.
5. Valide o JSON antes de abrir o app.

### Editar uma pergunta

1. Não mude o id da aula nem o id `bloco::c0`.
2. Confira se `answer` aponta para a opção certa.
3. Confira se o cenário sustenta essa opção e se as outras três são erros plausíveis do mesmo `scenario`.
4. Escreva `explain` com o acerto no caso e o erro das distratoras nesse caso.
5. Grave UTF-8, com o ficheiro JSON completo.

### Validar antes de abrir o app

```powershell
cd roadmap-quest
py -3 -c "import json; json.load(open('data/si-quizzes.json', encoding='utf-8')); json.load(open('data/si-topics.json', encoding='utf-8')); json.load(open('data/projects.json', encoding='utf-8')); print('json ok')"
py -3 sync\audit_rules.py
py -3 sync\audit_lesson_copy.py
node --test tests
```

`audit_rules.py` confere índice de resposta, cenário, banco revisado, unlock, desafios e `officialLinks` ou `officialLinksPending`. Ele grava `data/audit-report.json`. `audit_lesson_copy.py` confere molde e texto das aulas cobertas pelo pacote de copy.

### Problemas comuns

| Sintoma | O que fazer |
|---------|-------------|
| A página não abre | Confira se a janela do servidor está aberta e se a porta impressa é a da URL |
| Porta 8765 ocupada | Feche o servidor antigo com Ctrl+C, ou use a porta nova que o `serve.py` imprimiu |
| UI antiga | Ctrl+F5 |
| JSON inválido | O app não carrega o banco. Corrija vírgula, aspas ou chave e valide de novo |
| Quiz pede para refazer | A `version` do banco mudou. Isso é o gate, não um apagamento manual do progresso |
| Próxima aula continua travada | Falta Done, quiz da aula, quiz do bloco ou desafio da seção anterior |
| Catálogo continua bloqueado | A Trilha 0 ainda não está completa. Seção opcional não entra nessa conta |
| Estudo novo não aparece na Grade | A Grade é só da SI |
| `generate_quizzes.py` não grava | O banco está `reviewed`. Edite o JSON revisado; não use `--force` para um ajuste pontual |
| Drive não conecta | `config.js` precisa do Client ID e da origem `http://localhost:8765` |
| Sync do roadmap.sh falha | O Quest segue local. Recoloque o token só na Loja, no localhost |

### Criar outra trilha

Cole a URL do roadmap.sh em **Estudos → Montar estudo**, ou rode, a partir de `roadmap-quest/`:

```powershell
py -3 sync\ingest_study.py --url "https://roadmap.sh/python" --title "Python"
```

Isso gera um rascunho. A revisão exige opções e `explain` ancorados no `scenario`, `officialLinks` ou `officialLinksPending`, validação de JSON, `py -3 sync\audit_rules.py` e `py -3 sync\audit_lesson_copy.py`. Não use `--force` em `generate_quizzes.py` nem em `build_projects.py` enquanto o banco estiver `reviewed: true`, salvo pedido explícito. A trilha nova fica separada da SI e da Grade.

---

## 7. Documentos relacionados

- `README.md` — como abrir e estudar
- `roadmap-quest/README.md` — operação dentro da pasta do app
- `roadmap-quest/STRATEGY.md` — estratégia da trilha
- `roadmap-quest/AGENTS.md` — pipeline de um estudo novo
- `roadmap-quest/LESSON-QUALITY.md` — barra de qualidade das aulas
- `GRADE-SI.md` — conferência da Grade
