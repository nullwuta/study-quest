# Estratégia — Study Quest

## Por que não seguir a grade na ordem

A grade da faculdade é ampla e muitas vezes desatualizada. Ela vira **checklist de cobertura** (aba Grade).  
A Grade só liga aula de SI que cobre a disciplina. O que a SI não ensina aparece como lacuna. A média usa só disciplinas com aulas ligadas. A conferência está em `GRADE-SI.md`.  
A ordem real de estudo é o **AI roadmap Information Systems** + **Grok Build** como ferramenta. Programação, SQL, Git, Docker, Kubernetes e o restante entram depois como trilhas próprias do roadmap.sh, sem virar aula da SI.

## Seu perfil

Ciclo ponta a ponta: conversa → entende → propõe → cria → testa → requisitos → produção → feedback → suporte.  
Por isso cada nó do Ciclo 0 tem um bloco **“No seu trabalho”**.

## Ciclos / seções no app

**Trilha 0** = SI (14 seções obrigatórias) + Grok após Foundations — ponto de partida. Depois de Advanced Topics vêm as seções opcionais da faculdade, nesta ordem: Cidadania, Estudos Socioantropológicos, Raciocínio Lógico, Leitura e Produção de Textos e LGPD — texto da lei.  
**Catálogo** = todos os roadmaps oficiais (`data/roadmap-catalog.json`), liberados só após Trilha 0 completa. A sugestão segue as lacunas da Grade, não a ordem genérica de `career-order.json`. Clicar num mapa pede para colar no chat a montagem do estudo.

| Ordem | Foco |
|-------|------|
| Foundations | Conceitos, tipos e componentes de SI |
| Grok Build | Agent no ciclo conversa → proposta → build → teste |
| Organizational Context → Advanced Topics | Restante do roadmap SI |
| Catálogo | Evolução pós-SI (bases → linguagem → IA → … → cauda) |

## XP (estilo Jornada Full Cycle)

- **1 XP = 1 minuto** de aula/estudo  
- Gastar XP na Loja **não** rebaixa o nível  
- Meta grande: upgrade de setup (12.000 XP)  
- Com o bloqueio de estudo ligado, qualquer compra pede 30 min no dia. Anime pede 60 min; videogame pede 120 min.  

## Regras de progressão (Trilha 0)

1. Aula → Concluir → **quiz da aula** (acerto) → próxima aula  
2. Todas as aulas do módulo → **quiz do bloco** (3/3) → próximo módulo  
3. Seção validada → **desafio**, com todos os campos certos → próxima seção  
4. **Pular** não libera a próxima aula  
5. Catálogo só após Trilha 0 100%. As seções opcionais da faculdade ficam depois de Advanced Topics e abrem em sequência. Lógica, Textos e LGPD entram nessa fila, nesta ordem, e a Grade liga essas aulas.

## Onde o progresso mora

- Sempre: `localStorage` no browser  
- Opcional: Google Drive `StudyQuest/progress.json` + `sessions.json`  
- Opcional: espelho **Done** na conta roadmap.sh via ponte local (`serve.py` + cookie `__roadmapsh_jt__` só no localhost). União de Done; quizzes/desafios/XP não vão para o site. API não oficial — pode quebrar.

## Fontes

- SI: https://roadmap.sh/ai/roadmap/information-systems-m21g9  
- Sync árvore: `sync/sync_roadmap.py` (API pública)  
- Sync progresso: `sync/roadmap_bridge.py` + `data/roadmap-id-map.json`  
- Grok Build: https://roadmap.sh/grok-build  
