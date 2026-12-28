# Study Quest

App local gamificado para estudar por trilhas. A trilha de referência é **Sistemas de Informação** (14 seções obrigatórias) + ponte **Grok Build**. Depois de Advanced Topics vêm as seções opcionais da faculdade. Outros estudos entram pelo menu **Estudos**.

**1 XP = 1 minuto.** Os vídeos abrem no YouTube. A busca usa yt-dlp, sem token OAuth.

Para montar uma trilha nova no padrão SI, siga `AGENTS.md` e `LESSON-QUALITY.md`. A base automática já filtra vídeo longo, curso completo e Wikipedia de desambiguação; a revisão aula a aula continua obrigatória.

A documentação do projeto está em `../DOCUMENTACAO.md`. A Grade está em `../GRADE-SI.md`.

## Rodar

```powershell
cd roadmap-quest
.\abrir-study-quest.bat
```

Abra **http://localhost:8765/**. **Ctrl+C** no CMD fecha o servidor e libera a porta.

No start, `serve.py` faz o boot sozinho: cria `config.js` se faltar, instala `yt-dlp` se precisar, atualiza o catálogo quando estiver velho, preserva quiz, desafio e aulas já gravados, e protege o token fora da pasta HTTP.

## Como estudar

### Estudos

O menu **Estudos** separa o que você está aprendendo. XP, sequência e loja são compartilhados; aulas, quizzes e desafios ficam em cada trilha.

Novo estudo: cole a URL do roadmap.sh em **Estudos → Montar estudo**, ou peça ao agente com a URL. A base automática usa a API pública, Wikipedia e YouTube. O padrão completo está em `AGENTS.md`.

Disciplina da Grade sem mapa oficial, como Raciocínio Lógico, Leitura e Produção de Textos e o texto da LGPD, entra na trilha de Sistemas de Informação, nesta ordem, cada uma numa seção. A Grade liga essas aulas de SI.

```powershell
py -3 sync\ingest_study.py --url "https://roadmap.sh/ai/roadmap/SEU-SLUG" --title "Nome"
```

### Trilha 0 (comece aqui)

1. **Trilha 0 · SI + Grok** — 14 seções obrigatórias da SI + Grok Build.
2. Abra a aula: resumo, exemplo, “no seu trabalho”, vídeos + links oficiais roadmap.sh.
3. Vídeos abrem no **YouTube** (outra aba).
4. **Done** → XP = minutos · em seguida **quiz da aula** (obrigatório para liberar a próxima).
5. Fim do módulo → **quiz do bloco** (3 perguntas, gabaritar).
6. Fim da seção → **Desafio** · +120 XP · libera a próxima seção. O desafio passa quando todos os campos estão certos.
7. **Quiz** (aba) — revisão das aulas cujo quiz do gate já foi acertado. Errar na revisão não rebloqueia a trilha. **Priorizar revisão** é opcional: coloca primeiro o erro recente e depois o mesmo bloco.
8. **Grade** — checklist da faculdade. Só conta aula de SI que cobre a disciplina. O que a trilha não ensina aparece como lacuna.
9. **Loja** — saldo, descanso/escudo, backup JSON, Drive opcional e conexão roadmap.sh.
10. **Pular** não libera a próxima aula.

As seções opcionais abrem em sequência, depois de Advanced Topics. Elas não entram na conta da Trilha 0. O anel de progresso conta as aulas obrigatórias concluídas e com o quiz da aula certo.

### Catálogo (depois da Trilha 0)

Ao **100% da Trilha 0** (aulas obrigatórias + desafios), o app desbloqueia o **Catálogo roadmap.sh**. A sugestão segue as lacunas da Grade e é opcional. Clicar na sugestão ou em outro mapa abre a janela para copiar o pedido e colar no chat. A trilha nova fica separada da SI e da Grade da faculdade.

Atualizar catálogo:

```powershell
py -3 sync\sync_catalog.py
py -3 sync\build_roadmap_id_map.py
py -3 sync\enrich_official_links.py
```

Hard refresh: **Ctrl+F5** se a UI parecer antiga.

## Atualizar conteúdo / vídeos (sem API Google)

O boot não regenera quiz nem desafio já revisado. Os comandos abaixo recriam rascunho só quando o arquivo revisado não existe, ou com pedido explícito de `--force`:

```powershell
py -3 -m pip install -r requirements.txt
py -3 sync\build_video_bank.py
py -3 sync\generate_quizzes.py
py -3 sync\build_projects.py
```

`curate_lessons.py` não é o caminho para aprofundar a SI: aula sem `textCurated` volta ao molde. O boot avisa se o script estiver mais novo e não recura a SI já gravada. A barra de revisão está em `LESSON-QUALITY.md`.

Testes leves de unlock e XP, sem navegador e sem `localStorage`:

```powershell
node --test tests
```

Sync da árvore roadmap.sh:

```powershell
py -3 sync\sync_roadmap.py
```

Relatório de cobertura: `data/enrich-report.json` (deve ter `duplicateVideoAssignments: 0` e `missingVideos: []`).

## Sync roadmap.sh (opcional, não oficial)

O Study Quest pode espelhar **Done** na sua conta do [roadmap.sh](https://roadmap.sh).

1. Faça login em https://roadmap.sh
2. DevTools → Application → Cookies → copie o valor de `__roadmapsh_jt__`
3. No Study Quest → **Loja** → cole **só no localhost** → Salvar conexão → ligue o sync

- Ao **abrir** o app: puxa Done do site e une com o progresso local.
- Ao **Concluir** uma aula: tenta marcar o mesmo nó no roadmap.sh.
- Token fica em `%USERPROFILE%\.studyquest\roadmap-token` (fora da pasta HTTP). Nunca cole o token no chat.
- A API é a mesma do site (não documentada para apps) e pode mudar. Se falhar, o Quest segue local.

## Google Drive (opcional)

1. OAuth Web Client + Drive API
2. Origem: `http://localhost:8765`
3. `config.js` com Client ID

`config.js` fica fora do git.

## Arquivos principais

| Arquivo | Função |
|---------|--------|
| `AGENTS.md` | Como montar um estudo novo no padrão SI |
| `data/studies.json` | Menu de trilhas |
| `sync/ingest_study.py` | Monta a base de um estudo a partir da URL do roadmap.sh |
| `sync/build_local_gap_studies.py` | Monta o rascunho local quando a API oficial não tem o mapa |
| `sync/merge_local_gaps_into_si.py` | Coloca Lógica, Textos e LGPD como seções da SI |
| `data/si-topics.json` | Aulas da SI, da ponte Grok e das seções locais |
| `data/si-quizzes.json` | Quiz da aula com caso novo e quiz do bloco com perguntas próprias |
| `js/gates.js` | Regras de unlock (Done → quiz → bloco → desafio) |
| `tests/` | Testes de unlock e XP, sem `localStorage` |
| `js/catalog-ui.js` | UI do catálogo |
| `js/quiz-ui.js` | Aba Quiz (revisão) |
| `js/quiz-priority.js` | Ordem opcional da revisão |
| `js/progress-io.js` | Export / import do progresso |
| `data/projects.json` | Desafios da trilha, com validação oculta |
| `sync/build_projects.py` | Regenera os desafios |
| `js/projects.js` | Validador estruturado |
| `data/roadmap-id-map.json` | Quest id → topicId roadmap.sh |
| `data/roadmap-catalog.json` | Catálogo oficial |
| `js/app.js` | Jornada / Quiz / Loja |
