# Study Quest

App local de estudo gamificado. Ele organiza o aprendizado em trilhas, com aulas curtas, quiz e desafio. O ponto de partida é a trilha de **Sistemas de Informação**, junto com a ponte **Grok Build**.

O progresso fica no navegador. Token, cookie e configuração local ficam fora da pasta publicada.

## Como abrir

1. Instale o [Python 3](https://www.python.org/).
2. Entre na pasta do app e inicie o servidor:

```powershell
cd roadmap-quest
.\abrir-study-quest.bat
```

Também dá para rodar `py -3 serve.py` nessa pasta.

3. Abra **http://localhost:8765/**.
4. **Ctrl+C** na janela do servidor fecha o app e libera a porta.

No start, `serve.py` cria `config.js` se faltar, instala `yt-dlp` se precisar e atualiza o catálogo quando estiver velho. Quiz e desafio já revisados não são regenerados.

## Como estudar

O menu **Estudos** lista as trilhas. Hoje a trilha pronta é Sistemas de Informação. XP, sequência e loja são do estudo em uso; aulas, quizzes e desafios ficam em cada trilha.

### Trilha 0

A Trilha 0 é o caminho obrigatório:

1. Foundations
2. Grok Build
3. O restante do roadmap de Sistemas de Informação, até Advanced Topics

Depois de Advanced Topics vêm as seções opcionais da faculdade, nesta ordem:

- Cidadania e Responsabilidade Social
- Estudos Socioantropológicos
- Raciocínio Lógico
- Leitura e Produção de Textos
- LGPD — texto da lei

Essas seções cobrem a Grade. Elas não entram na conta da Trilha 0 nem no anel de progresso. Elas abrem em sequência, depois da seção anterior.

### Regras de avanço

```text
Aula concluída
  → quiz da aula certo
  → próxima aula

Todas as aulas do bloco
  → quiz do bloco (3 perguntas, as 3 certas)
  → próximo bloco

Seção com aulas e quizzes certos
  → desafio da seção
  → próxima seção

Trilha 0 completa
  → catálogo do roadmap.sh
```

- **Concluir** a aula marca Done e pede o quiz da aula. O quiz usa um caso novo.
- **Pular** não libera a próxima aula.
- O quiz do bloco tem perguntas próprias e exige as 3 certas.
- O desafio é um mini-projeto. A entrada vem dada. Você monta a estrutura. O gabarito fica oculto. O desafio passa quando todos os campos estão certos.
- A aba **Quiz** revisa aulas cujo quiz do gate já foi acertado. Errar na revisão não trava a trilha.
- O anel de progresso conta as aulas da trilha obrigatória que já foram concluídas e tiveram o quiz certo.

### Grade

A aba **Grade** é um checklist da faculdade. Ela só liga aula de SI que cobre a disciplina. Cobertura parcial guarda só essa parte e mostra o que falta. Disciplina sem aula correspondente fica como lacuna. A média usa só as disciplinas com aulas ligadas.

A conferência está em [GRADE-SI.md](GRADE-SI.md). A ordem de estudo segue o roadmap, não a grade.

### Depois da Trilha 0

Com a Trilha 0 completa, o **Catálogo** libera os roadmaps oficiais do [roadmap.sh](https://roadmap.sh). A sugestão segue as lacunas da Grade e é opcional. Clicar numa sugestão ou em outro mapa abre a janela para copiar o pedido.

Uma trilha nova, como Python, SQL, Git ou Docker, nasce da URL do roadmap.sh, passa pela mesma revisão e fica como estudo próprio. Ela não entra como aula dentro da SI e não entra na Grade.

Para montar a base automática, a partir de `roadmap-quest/`:

```powershell
cd roadmap-quest
py -3 sync\ingest_study.py --url "https://roadmap.sh/python" --title "Python"
```

Essa base é rascunho. A revisão aula a aula está em [roadmap-quest/AGENTS.md](roadmap-quest/AGENTS.md) e [roadmap-quest/LESSON-QUALITY.md](roadmap-quest/LESSON-QUALITY.md).

## Conexões opcionais

Tudo abaixo é local e opcional.

**roadmap.sh.** Na Loja, cole o cookie da sessão só no localhost. O token fica em `%USERPROFILE%\.studyquest\roadmap-token`, fora da pasta do projeto. Não coloque token, cookie ou e-mail em arquivo do repositório.

**Google Drive.** Crie um cliente OAuth, use a origem `http://localhost:8765` e grave o Client ID em `roadmap-quest/config.js`. Esse arquivo não vai para o git.

**Backup.** A Loja exporta e importa o progresso em JSON.

## Onde está cada coisa

| Caminho | Função |
|---------|--------|
| [DOCUMENTACAO.md](DOCUMENTACAO.md) | Documentação do projeto e o motivo da trilha SI + Grok |
| [GRADE-SI.md](GRADE-SI.md) | Grade da faculdade e aulas de SI ligadas a cada disciplina |
| [roadmap-quest/](roadmap-quest/) | App, dados e scripts |
| [roadmap-quest/js/gates.js](roadmap-quest/js/gates.js) | Regras de unlock |
| [roadmap-quest/data/si-topics.json](roadmap-quest/data/si-topics.json) | Aulas da SI, da ponte Grok e das seções locais |
| [roadmap-quest/data/si-quizzes.json](roadmap-quest/data/si-quizzes.json) | Quizzes da aula e do bloco |
| [roadmap-quest/data/projects.json](roadmap-quest/data/projects.json) | Desafios da trilha |

## Privacidade

Este repositório publica o app, as aulas, a Grade e as regras de qualidade. Ele não inclui token, cookie, Client ID, e-mail nem caminho da máquina.
