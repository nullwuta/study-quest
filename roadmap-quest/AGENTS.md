# Study Quest — montar um estudo

Leia isto quando o pedido for criar ou aprofundar uma trilha. O padrão é a SI já revisada. A barra de texto, vídeo, leitura, quiz e desafio está em `LESSON-QUALITY.md`. A documentação do app está em `../DOCUMENTACAO.md`.

Pasta do app: esta pasta. Servidor: `py -3 serve.py` em `http://localhost:8765/`.

## Pipeline

1. Leia `data/studies.json`. SI é `information-systems` e não é sobrescrita.
2. Baixe a árvore pela API pública: oficial `https://roadmap.sh/api/v1-official-roadmap/{slug}` ou personalizada `https://roadmap.sh/api/v1-get-ai-roadmap-by-slug/{slug}`. Atalho: `py -3 sync/ingest_study.py --url URL --title "Nome"`.
3. Grave `data/studies/{id}/` com `tree.json`, `topics.json`, `quizzes.json`, `projects.json` e `status.json`.
4. A base do ingest é rascunho. Revise aula a aula até `LESSON-QUALITY.md`. Só então marque `status: ready`.
5. XP, sequência e loja são globais. Aulas, quizzes e desafios ficam na fatia do estudo.
6. Estudo novo não ganha `grade: true` e não entra em `data/grade-map.json`.

## Revisão

- Cada aula: `summary`, `learn`, `example`, `jobBridge`, `check`, `videos`, `reads`. Molde que só troca o título não passa.
- `officialLinks` aponta a página oficial do conceito ou do mapa. Sem fonte oficial confiável, grave `officialLinksPending` com o motivo. Não invente URL e não cole o mapa de outra trilha.
- Quiz da aula: caso novo, sem repetir o exemplo e sem fechar a resposta no enunciado. As 4 opções e o `explain` ficam no mesmo `scenario`: a certa lê o caso, e cada distratora é um erro desse caso. `explain` diz o acerto e o erro das distratoras.
- Quiz do bloco: 3 perguntas novas. Precisa acertar as 3.
- Desafio: caso novo. `hint` e `placeholder` não entregam a definição nem o exemplo.
- Se o sentido das perguntas mudar, suba `version` em `quizzes.json`. Não rode `generate_quizzes.py --force` nem `build_projects.py --force` sobre banco `reviewed: true`, salvo pedido explícito de rascunho novo.
- Antes de marcar `status: ready`, valide o JSON e rode `py -3 sync\audit_rules.py` e `py -3 sync\audit_lesson_copy.py`.
- Corrija e varra de novo. Não use `deepen_si_lessons.py` nem `curate_lessons.py` para aprofundar a SI. O boot não recura `si-topics.json` já gravado.

## Grade

Conferência: `../GRADE-SI.md`, gerado de `data/grade-map.json` por `py -3 sync/build_grade_si.py`.

- Ligue só aula de SI cujo conteúdo é o da disciplina.
- Cobertura parcial: mantenha essa parte e grave `gap`.
- Sem cobertura: lista vazia e `gap`. Não empreste aula parecida.
- Não una disciplinas só porque o nome se repete, como Data mining e Data Mining, ou as duas Inteligência Artificial.
- A média usa só disciplinas com aulas ligadas.
- Se o mapa mudar, regenere `../GRADE-SI.md`.

## Lacuna e trilha nova

- Antes de dizer que uma lacuna não existe no roadmap.sh, consulte `https://roadmap.sh/api/v1-list-official-roadmaps`.
- Estatística aparece em `data-analyst`, `bi-analyst`, `ai-data-scientist` e `machine-learning`. Escrita técnica aparece em `technical-writer`. Lógica formal e o texto da LGPD não têm roadmap oficial.
- Sem mapa oficial, monte o rascunho com `py -3 sync/build_local_gap_studies.py`, revise, e só então use `py -3 sync/merge_local_gaps_into_si.py`.
- Lógica, Textos e LGPD entram como seções opcionais da SI, nessa ordem. A Grade liga essas aulas.
- Depois da Trilha 0, a próxima trilha segue as lacunas da Grade. A sugestão do catálogo é opcional. Clicar no mapa abre o pedido para colar no chat.
- O catálogo abre com a Trilha 0 completa, incluindo Grok. Seções opcionais não entram nessa conta e abrem em sequência.

## Não fazer

- Não commitar a menos que o usuário peça.
- Não colocar token, cookie ou e-mail em arquivo servido, log ou README.
- Não usar material pago como fonte principal.
- Não marcar Done só porque o roadmap.sh remoto diz Done.
- Não colocar Python, SQL, Git, Docker, Kubernetes ou outra trilha como aula dentro da SI.
- Não ligar aula de outra trilha na Grade da SI.
