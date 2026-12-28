#!/usr/bin/env python3
"""Monta as trilhas de Cidadania e de Estudos Socioantropológicos.

Fontes: Wikipedia em português e YouTube via yt-dlp. Não usa o banco de vídeos de SI.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

import search_videos as videos  # noqa: E402

STUDIES = ROOT / "data" / "studies"
REGISTRY = ROOT / "data" / "studies.json"
UA = "StudyQuest/1.0 (local study builder)"

# Cada aula: id, título, wiki, consultas de vídeo, palavras que o vídeo precisa ter, textos.
CITIZENSHIP = {
    "id": "cidadania-responsabilidade",
    "title": "Cidadania e Responsabilidade Social",
    "short": "Cidadania",
    "sections": [
        {
            "id": "cidadania",
            "title": "Cidadania",
            "lessons": [
                {
                    "id": "cidadania-conceito",
                    "title": "Cidadania",
                    "wiki": "Cidadania",
                    "queries": ["o que é cidadania aula", "cidadania direitos e deveres explicação"],
                    "need": ["cidadania", "cidadão"],
                    "summary": "Cidadania é o vínculo entre a pessoa e a comunidade política: ela participa das decisões e responde por direitos e deveres. Não é só ter documento. É poder votar, ser ouvido, usar serviço público e respeitar a regra que também protege o outro.",
                    "learn": ["Explicar cidadania como direito e dever, não só como documento", "Dar um exemplo em que alguém exerce cidadania no dia a dia", "Dizer o que se perde quando a pessoa só cobra direito e ignora dever"],
                    "example": "No bairro, o posto de saúde atrasa e ninguém registra a reclamação. Exercer cidadania aqui é usar o canal oficial, cobrar prazo e acompanhar a resposta, sem transformar o problema em briga de balcão.",
                    "jobBridge": "Na próxima reclamação de usuário ou colega, separe o direito envolvido, o canal certo e o dever de quem precisa responder.",
                    "check": "Que ação mostra cidadania neste caso, além de reclamar?",
                },
                {
                    "id": "democracia",
                    "title": "Democracia",
                    "wiki": "Democracia",
                    "queries": ["o que é democracia aula", "democracia explicação simples"],
                    "need": ["democracia", "democrático", "democratica"],
                    "summary": "Democracia é o regime em que o poder vem do povo e pode ser cobrado. Eleição importa, mas não basta: também entram debate, oposição, imprensa livre e regra que vale para quem governa.",
                    "learn": ["Definir democracia além do dia da eleição", "Citar uma regra que impede o poder de ficar sem controle", "Mostrar um caso em que decidir sozinho quebra a democracia interna de um grupo"],
                    "example": "A equipe vai escolher a ferramenta do projeto. Se só o líder decide e ninguém pode discordar, o grupo até anda rápido, mas perde o controle democrático da decisão.",
                    "jobBridge": "Antes de fechar uma decisão que afeta outras pessoas, diga quem vota, quem é ouvido e como a decisão pode ser revista.",
                    "check": "O que falta para essa escolha da equipe ser democrática?",
                },
                {
                    "id": "direitos-deveres",
                    "title": "Direitos e deveres",
                    "wiki": "Direitos fundamentais",
                    "queries": ["direitos e deveres do cidadão aula", "direitos e deveres cidadania ensino médio"],
                    "need": ["direito", "dever"],
                    "summary": "Direito é a proteção que a pessoa pode exigir. Dever é a conduta que a vida em comum cobra dela. Os dois andam juntos: o direito de um vira dever de respeito do outro.",
                    "learn": ["Separar um direito de um desejo", "Apontar o dever que acompanha esse direito", "Mostrar um conflito em que dois direitos precisam de limite"],
                    "example": "Um colega quer publicar a planilha com telefone de clientes porque “o dado é da empresa”. O direito de trabalhar com o dado não apaga o dever de proteger quem entregou o telefone.",
                    "jobBridge": "Em qualquer tarefa com dado de pessoa, escreva o direito de quem aparece no dado e o dever de quem vai usá-lo.",
                    "check": "Qual dever acompanha o uso da planilha de clientes?",
                },
                {
                    "id": "participacao",
                    "title": "Participação",
                    "wiki": "Participação social (participação pública)",
                    "wikiAlt": ["Democracia participativa"],
                    "queries": ["participação social aula", "participação política cidadania aula"],
                    "need": ["participação", "participacao", "cidadania", "social"],
                    "reject": ["political participation"],
                    "summary": "Participação é agir na decisão coletiva: votar, propor, fiscalizar, associar-se. Quem só assiste deixa a regra ser escrita por quem aparece.",
                    "learn": ["Nomear duas formas de participação além do voto", "Dizer o que muda quando a pessoa afetada não é ouvida", "Escolher um canal real de participação para um problema concreto"],
                    "example": "A faculdade muda o horário da aula e os alunos descobrem pelo grupo. Participar é levar a turma à reunião, registrar a proposta e pedir a ata, não só reclamar depois.",
                    "jobBridge": "Quando uma mudança afetar usuários, diga quem precisa ser ouvido antes da implantação.",
                    "check": "Qual passo tira a turma da reclamação e coloca ela na decisão?",
                },
            ],
        },
        {
            "id": "direitos",
            "title": "Direitos e convivência",
            "lessons": [
                {
                    "id": "direitos-humanos",
                    "title": "Direitos humanos",
                    "wiki": "Direitos humanos",
                    "queries": ["direitos humanos aula", "o que são direitos humanos"],
                    "need": ["direitos humanos", "direito humano", "humanos"],
                    "summary": "Direitos humanos são proteções da pessoa pelo fato de ser pessoa: vida, liberdade, igualdade, dignidade. Valem antes do cargo, da renda e da opinião de quem está no poder.",
                    "learn": ["Definir direitos humanos sem reduzir a um único direito", "Dar um exemplo de violação no cotidiano", "Dizer por que esses direitos limitam empresa e Estado"],
                    "example": "Uma loja impede a entrada de alguém pela aparência. O conflito não é “regra da casa”: é dignidade e igualdade de quem foi barrado.",
                    "jobBridge": "Ao desenhar uma regra de acesso, pergunte quem ela barra e se essa barreira fere um direito básico.",
                    "check": "Por que a regra da loja não resolve esse caso?",
                },
                {
                    "id": "dignidade",
                    "title": "Dignidade",
                    "wiki": "Dignidade",
                    "queries": ["dignidade da pessoa humana aula", "dignidade humana o que é"],
                    "need": ["dignidade"],
                    "summary": "Dignidade é o valor da pessoa que não depende de utilidade. Tratar alguém só como número, fila ou custo fere esse valor, mesmo quando o processo “funciona”.",
                    "learn": ["Explicar dignidade como valor, não como elogio", "Apontar um atendimento que trata a pessoa como número", "Propor uma mudança que devolve nome, tempo e explicação"],
                    "example": "O sistema chama a senha e não diz o motivo da recusa. A pessoa sai sem entender. O processo rodou, mas a dignidade ficou no balcão.",
                    "jobBridge": "Em qualquer tela de recusa, escreva o motivo em linguagem que a pessoa consiga usar.",
                    "check": "O que faltou no atendimento para respeitar a dignidade?",
                },
                {
                    "id": "igualdade",
                    "title": "Igualdade e equidade",
                    "wiki": "Equidade social",
                    "wikiAlt": ["Igualdade perante a lei", "Igualitarismo"],
                    "queries": ["igualdade social e equidade aula", "diferença entre igualdade e equidade"],
                    "need": ["igualdade social", "equidade", "igualdade e equidade"],
                    "summary": "Igualdade pede a mesma regra para todos. Equidade ajusta o meio quando a largada não é a mesma. Tratar todo mundo igual pode manter a vantagem de quem já chegou na frente.",
                    "learn": ["Diferenciar igualdade de equidade com um exemplo", "Mostrar quando a regra igual produz resultado injusto", "Propor um ajuste que não vire privilégio escondido"],
                    "example": "O formulário só abre bem no computador. Quem só tem celular trava no meio. A regra é igual para todos, e mesmo assim exclui quem não tem o mesmo acesso.",
                    "jobBridge": "Antes de publicar um formulário, teste o caminho de quem tem menos tempo, menos banda ou menos familiaridade.",
                    "check": "Por que a regra igual do formulário não bastou?",
                },
                {
                    "id": "inclusao",
                    "title": "Inclusão",
                    "wiki": "Inclusão social",
                    "queries": ["inclusão social aula", "o que é inclusão social"],
                    "need": ["inclusão", "inclusao", "inclusiv"],
                    "summary": "Inclusão é remover a barreira que deixa a pessoa de fora, e não só convidá-la a entrar. Convite sem acesso continua exclusão.",
                    "learn": ["Definir inclusão como remoção de barreira", "Identificar uma barreira física, digital ou de linguagem", "Dizer quem precisa participar do teste de inclusão"],
                    "example": "O vídeo da aula não tem legenda. O convite diz “todos são bem-vindos”, mas quem não ouve fica de fora do conteúdo.",
                    "jobBridge": "Na próxima entrega, liste uma barreira concreta e a pessoa que deve testar se ela sumiu.",
                    "check": "Por que o convite do vídeo não bastou para incluir?",
                },
            ],
        },
        {
            "id": "responsabilidade",
            "title": "Ética e responsabilidade",
            "lessons": [
                {
                    "id": "etica",
                    "title": "Ética",
                    "wiki": "Ética",
                    "queries": ["o que é ética aula", "ética explicação simples"],
                    "need": ["ética", "etica"],
                    "summary": "Ética é o critério para julgar se uma ação é correta, mesmo quando ninguém está olhando e mesmo quando a regra ainda não proibiu. Lei é o mínimo. Ética pergunta o efeito sobre o outro.",
                    "learn": ["Separar ética de legalidade", "Julgar um caso em que a ação é permitida e mesmo assim é injusta", "Dizer quem paga o custo da decisão"],
                    "example": "O prazo permite esconder o atraso do cliente até a sexta. Não há regra escrita contra isso. A ética pergunta se o cliente decide pior por falta dessa informação.",
                    "jobBridge": "Antes de omitir um problema, escreva quem decide com informação incompleta por causa dessa omissão.",
                    "check": "Por que “não é proibido” não fecha esse caso?",
                },
                {
                    "id": "responsabilidade-social",
                    "title": "Responsabilidade social",
                    "wiki": "Responsabilidade social",
                    "queries": ["responsabilidade social aula", "o que é responsabilidade social"],
                    "need": ["responsabilidade social", "responsabilidade"],
                    "summary": "Responsabilidade social é assumir o efeito da própria ação sobre pessoas, comunidade e ambiente. Não é só doar no fim do ano. É evitar dano e reparar o que a atividade causou.",
                    "learn": ["Definir responsabilidade social além da doação", "Apontar um dano causado pela própria atividade", "Separar ação de fachada de ação que muda o processo"],
                    "example": "A empresa divulga fotos de uma doação e, no mesmo mês, descarta equipamento sem destino. A foto não cobre o dano que a operação continua produzindo.",
                    "jobBridge": "Em um projeto, liste um efeito fora da tela: lixo, tempo do usuário, dado exposto ou trabalho extra jogado no cliente.",
                    "check": "Por que a doação não encerra a responsabilidade nesse caso?",
                },
                {
                    "id": "terceiro-setor",
                    "title": "Terceiro setor",
                    "wiki": "Terceiro setor",
                    "queries": ["terceiro setor o que é aula", "terceiro setor explicação"],
                    "need": ["terceiro setor", "terceiro"],
                    "summary": "Terceiro setor é o conjunto de organizações da sociedade civil que não são governo nem empresa com fim de lucro. Associação, fundação e ONG entram aqui quando o objetivo é uma causa, não o lucro do dono.",
                    "learn": ["Diferenciar terceiro setor, Estado e empresa", "Dar um exemplo de atuação do terceiro setor", "Dizer um limite: causa boa não dispensa prestação de contas"],
                    "example": "Uma associação do bairro organiza reforço escolar. Ela não substitui a escola pública e também precisa mostrar como usa o dinheiro recebido.",
                    "jobBridge": "Se um projeto citar “parceiro social”, diga se ele é Estado, empresa ou terceiro setor e quem fiscaliza o recurso.",
                    "check": "O que a associação ainda precisa mostrar, mesmo fazendo um trabalho útil?",
                },
                {
                    "id": "politicas-publicas",
                    "title": "Políticas públicas",
                    "wiki": "Políticas públicas",
                    "queries": ["políticas públicas aula", "o que é política pública"],
                    "need": ["política pública", "politica publica", "políticas públicas", "politicas publicas"],
                    "summary": "Política pública é a ação do Estado para um problema coletivo: saúde, escola, transporte, renda. Ela tem público, regra, orçamento e resultado que pode ser cobrado.",
                    "learn": ["Definir política pública como ação do Estado, não como opinião", "Nomear público, regra e resultado de uma política", "Dizer quem pode cobrar se o resultado não aparece"],
                    "example": "O posto marca consulta só por aplicativo. Quem não tem celular fica sem fila oficial. A política existe no papel e falha no acesso.",
                    "jobBridge": "Ao avaliar um serviço público digital, pergunte quem fica sem o canal e qual alternativa a política oferece.",
                    "check": "Onde a política de marcação falhou neste caso?",
                },
            ],
        },
        {
            "id": "organizacao",
            "title": "Trabalho e organização",
            "lessons": [
                {
                    "id": "trabalho-decente",
                    "title": "Trabalho decente",
                    "wiki": "Trabalho decente",
                    "queries": ["trabalho decente OIT aula", "trabalho decente o que é"],
                    "need": ["trabalho decente", "decente", "oit"],
                    "summary": "Trabalho decente é trabalho com renda justa, segurança, direito e voz. Emprego que humilha, atrasa pagamento ou impede descanso não fecha essa conta só porque a pessoa “tem ocupação”.",
                    "learn": ["Listar o que entra em trabalho decente além do salário", "Reconhecer um sinal de trabalho precário", "Dizer por que produtividade sem limite quebra esse critério"],
                    "example": "A equipe entrega no prazo porque responde mensagem até meia-noite. O indicador ficou verde e o descanso sumiu.",
                    "jobBridge": "Ao medir uma entrega, acrescente uma pergunta: o prazo exigiu abrir mão de descanso ou de segurança?",
                    "check": "Por que o prazo cumprido não prova trabalho decente?",
                },
                {
                    "id": "rse",
                    "title": "Responsabilidade social empresarial",
                    "wiki": "Responsabilidade social corporativa",
                    "wikiAlt": ["Responsabilidade social", "Responsabilidade social empresarial"],
                    "queries": ["responsabilidade social empresarial aula", "responsabilidade social corporativa o que é"],
                    "need": ["responsabilidade social", "empresarial", "corporativa", "rsc", "rse"],
                    "summary": "Responsabilidade social empresarial é a empresa responder pelo efeito do próprio negócio: trabalhador, cliente, comunidade e ambiente. Marketing social não substitui a mudança da operação.",
                    "learn": ["Definir responsabilidade social empresarial", "Separar campanha de mudança de processo", "Apontar um público afetado pela empresa"],
                    "example": "A loja anuncia semana do cliente e mantém fila sem senha preferencial e sem informação de atraso. A campanha fala de cuidado; a operação não mostra isso.",
                    "jobBridge": "Escolha um processo da empresa e diga qual público sente o efeito dele fora do anúncio.",
                    "check": "O que a campanha não prova sobre a operação?",
                },
                {
                    "id": "transparencia",
                    "title": "Transparência",
                    "wiki": "Governo aberto",
                    "wikiAlt": ["Lei de Acesso à Informação"],
                    "queries": ["transparência pública gestão aula", "lei de acesso à informação aula"],
                    "need": ["transparência", "transparencia", "acesso à informação", "acesso a informacao", "lai"],
                    "summary": "Transparência é deixar a informação compreensível e acessível para quem precisa conferir. Publicar um arquivo ilegível não é transparência. É esconder no volume.",
                    "learn": ["Definir transparência como informação usável", "Mostrar um caso de dado publicado e mesmo assim opaco", "Dizer quem precisa conseguir ler o dado"],
                    "example": "O relatório de gastos sai em planilha sem legenda de coluna. O número está público e ninguém consegue dizer para onde o dinheiro foi.",
                    "jobBridge": "Antes de publicar um relatório, peça para alguém de fora dizer, em uma frase, o que o número significa.",
                    "check": "Por que a planilha pública ainda não foi transparente?",
                },
                {
                    "id": "prestacao-contas",
                    "title": "Prestação de contas",
                    "wiki": "Prestação de contas",
                    "wikiAlt": ["Responsabilização", "Accountability"],
                    "queries": ["prestação de contas gestão pública aula", "prestação de contas o que é"],
                    "need": ["prestação de contas", "prestacao de contas", "contas"],
                    "reject": ["public services", "lesson 1", "federal revenue", "governance", "governability", "accountability"],
                    "summary": "Prestação de contas é explicar a decisão, mostrar o resultado e aceitar consequência. Transparência mostra o dado. Prestação de contas responde pelo que foi feito com ele.",
                    "learn": ["Diferenciar transparência de prestação de contas", "Nomear quem deve explicação e a quem", "Dizer qual consequência cabe se a meta falhar"],
                    "example": "O projeto atrasou. O painel mostra o atraso, mas ninguém diz a causa nem o novo prazo. O dado apareceu e a responsabilidade não.",
                    "jobBridge": "Depois de um atraso, escreva causa, efeito e próximo prazo antes de atualizar só o status.",
                    "check": "O que falta depois que o painel já mostrou o atraso?",
                },
            ],
        },
        {
            "id": "tecnologia",
            "title": "Tecnologia e sociedade",
            "lessons": [
                {
                    "id": "impacto-tecnologia",
                    "title": "Impacto social da tecnologia",
                    "wiki": "Sociedade em rede",
                    "wikiAlt": ["Mudança tecnológica"],
                    "queries": ["impactos sociais da tecnologia aula", "tecnologia na sociedade atual aula"],
                    "need": ["impacto", "impactos", "tecnologia"],
                    "reject": ["evolução das tecnologias", "evolucao das tecnologias", "na educação", "na educacao", "educação digital"],
                    "summary": "Toda tecnologia muda tempo, trabalho e acesso. O impacto social é o efeito sobre quem usa, quem trabalha nela e quem fica fora. Ferramenta neutra é ferramenta cujo efeito ninguém mediu.",
                    "learn": ["Nomear um efeito da tecnologia fora da tela", "Separar ganho de quem implantou e custo de quem usa", "Propor uma pergunta de impacto antes de adotar a ferramenta"],
                    "example": "O pedido pelo aplicativo acelerou a cozinha e aumentou a corrida do entregador. O ganho da loja e o custo do trabalho chegaram juntos.",
                    "jobBridge": "Antes de adotar uma ferramenta, escreva um ganho e um custo para alguém que não pediu a mudança.",
                    "check": "Qual custo social apareceu junto com o ganho do aplicativo?",
                },
                {
                    "id": "privacidade",
                    "title": "Privacidade",
                    "wiki": "Privacidade",
                    "queries": ["privacidade na internet aula", "lgpd privacidade dados aula"],
                    "need": ["privacidade", "lgpd", "dados pessoais", "proteção de dados", "protecao de dados"],
                    "reject": ["5 passos", "dicas", "passos para"],
                    "summary": "Privacidade é o controle da pessoa sobre a própria informação e sobre o espaço em que ela não quer ser observada. Dado coletado “porque o sistema permite” ainda pode violar esse controle.",
                    "learn": ["Definir privacidade como controle, não como segredo absoluto", "Apontar uma coleta que a pessoa não pediu", "Dizer qual finalidade justifica o dado"],
                    "example": "O cadastro da promoção pede CPF, telefone e data de nascimento para entregar um cupom. O cupom não precisa de tudo isso.",
                    "jobBridge": "Em qualquer formulário, risque o campo que não muda a entrega.",
                    "check": "Qual dado do cadastro não se justifica pelo cupom?",
                },
                {
                    "id": "acessibilidade",
                    "title": "Acessibilidade digital",
                    "wiki": "Acessibilidade web",
                    "wikiAlt": ["Acessibilidade"],
                    "queries": ["acessibilidade digital aula", "acessibilidade na web o que é"],
                    "need": ["acessibilidade", "acessível", "acessivel", "acessibilidade digital"],
                    "summary": "Acessibilidade digital é fazer o serviço funcionar para pessoas com diferentes corpos, sentidos e formas de navegar. Texto pequeno, contraste baixo e botão só no mouse são barreiras.",
                    "learn": ["Definir acessibilidade como uso real, não como detalhe visual", "Citar uma barreira digital comum", "Dizer quem deve conseguir concluir a tarefa"],
                    "example": "O botão de pagar só aparece quando o mouse passa em cima. Quem navega por teclado não acha a ação e abandona a compra.",
                    "jobBridge": "Teste a tarefa principal só com teclado antes de considerar a tela pronta.",
                    "check": "Por que o botão de pagar falhou na acessibilidade?",
                },
                {
                    "id": "sustentabilidade",
                    "title": "Sustentabilidade",
                    "wiki": "Sustentabilidade",
                    "queries": ["sustentabilidade aula o que é", "sustentabilidade explicação simples"],
                    "need": ["sustentabilidade", "sustentável", "sustentavel"],
                    "summary": "Sustentabilidade é manter a atividade sem esgotar a base que a torna possível: ambiente, pessoas e recurso. Solução que resolve hoje e deixa o custo para depois não se sustenta.",
                    "learn": ["Definir sustentabilidade além do discurso verde", "Apontar um custo empurrado para o futuro", "Dizer qual recurso a atividade está gastando"],
                    "example": "O relatório mensal é refeito do zero porque ninguém guarda a origem do número. O time entrega, e o mês seguinte paga o mesmo retrabalho.",
                    "jobBridge": "Em uma rotina repetida, diga o que está sendo gasto sem reposição: tempo, dado confiável ou energia.",
                    "check": "Por que entregar o relatório deste mês não foi sustentável?",
                },
            ],
        },
    ],
}

SOCIO = {
    "id": "estudos-socioantropologicos",
    "title": "Estudos Socioantropológicos",
    "short": "Socioantropologia",
    "sections": [
        {
            "id": "ciencias-sociais",
            "title": "Olhar das ciências sociais",
            "lessons": [
                {
                    "id": "sociologia",
                    "title": "Sociologia",
                    "wiki": "Sociologia",
                    "queries": ["introdução à sociologia aula", "o que é sociologia"],
                    "need": ["sociologia", "sociológica", "sociologica"],
                    "reject": ["tripod of sociology", "durkheim, weber and marx", "introduction to sociology", "sociology -"],
                    "summary": "Sociologia estuda a vida em sociedade: instituições, grupos, regras e desigualdades. Ela pergunta como o contexto empurra a ação, sem tratar cada escolha como se fosse só gosto individual.",
                    "learn": ["Definir sociologia como estudo da vida social", "Dar um exemplo em que o contexto explica melhor que o gosto pessoal", "Dizer qual grupo ou regra está em jogo"],
                    "example": "Muita gente chega atrasada na aula das 7h. Antes de chamar isso de falta de esforço, a sociologia pergunta transporte, trabalho e horário imposto.",
                    "jobBridge": "Diante de um comportamento repetido de usuários, escreva uma causa social possível antes de culpar a pessoa.",
                    "check": "Que pergunta sociológica cabe antes de culpar o atraso?",
                },
                {
                    "id": "antropologia",
                    "title": "Antropologia",
                    "wiki": "Antropologia",
                    "queries": ["o que é antropologia aula", "antropologia explicação simples"],
                    "need": ["antropologia", "antropológ"],
                    "summary": "Antropologia estuda o ser humano pela cultura: costumes, símbolos, parentesco, rituais e modos de vida. Ela estranha o que parece óbvio e leva a sério o sentido que o grupo dá à própria prática.",
                    "learn": ["Definir antropologia pelo estudo da cultura", "Dar um exemplo de costume que só faz sentido dentro do grupo", "Explicar por que julgar de fora distorce o sentido"],
                    "example": "Numa equipe, passar o problema no grupo antes de abrir chamado parece bagunça para quem chegou agora. Para o grupo, é o jeito de avisar todo mundo rápido.",
                    "jobBridge": "Antes de mudar um hábito da equipe, descreva o sentido que esse hábito tem para quem já trabalha ali.",
                    "check": "O que a antropologia pede antes de chamar o hábito de bagunça?",
                },
                {
                    "id": "individuo-sociedade",
                    "title": "Indivíduo e sociedade",
                    "wiki": "Sociedade",
                    "queries": ["indivíduo e sociedade aula", "relação indivíduo e sociedade sociologia"],
                    "need": ["sociedade", "indivíduo", "individuo"],
                    "summary": "A pessoa age, e a sociedade oferece língua, regra, escola, trabalho e limite. Indivíduo e sociedade se formam juntos: ninguém escolhe fora do mundo em que foi criado, e a sociedade muda quando ações se repetem.",
                    "learn": ["Explicar por que indivíduo e sociedade não se separam", "Mostrar uma escolha pessoal limitada por uma regra social", "Mostrar uma ação repetida que muda a regra"],
                    "example": "A pessoa quer estudar de madrugada e trabalhar cedo. A escolha é dela, e o horário do ônibus e do emprego também decide o que cabe no dia.",
                    "jobBridge": "Ao analisar uma decisão de usuário, separe o que a pessoa escolheu e o que o contexto já tinha fechado.",
                    "check": "O que, além da vontade da pessoa, limita esse dia de estudo?",
                },
                {
                    "id": "socializacao",
                    "title": "Socialização",
                    "wiki": "Socialização",
                    "queries": ["socialização sociologia aula", "o que é socialização"],
                    "need": ["socialização", "socializacao"],
                    "summary": "Socialização é o processo de aprender regras, papéis e valores do grupo. Família, escola, trabalho e mídia ensinam o que parece natural. O que foi aprendido pode ser revisto, mas não some só porque a pessoa quer.",
                    "learn": ["Definir socialização", "Citar dois espaços que socializam", "Dar um exemplo de regra aprendida que a pessoa trata como natural"],
                    "example": "No primeiro emprego, ninguém explica o tom do e-mail. A pessoa aprende observando quem é corrigido. Isso também é socialização.",
                    "jobBridge": "Ao entrar num time, anote uma regra não escrita que as pessoas seguem sem ter lido em manual.",
                    "check": "Como a pessoa aprendeu o tom do e-mail nesse caso?",
                },
            ],
        },
        {
            "id": "cultura",
            "title": "Cultura",
            "lessons": [
                {
                    "id": "cultura-conceito",
                    "title": "Cultura",
                    "wiki": "Cultura",
                    "queries": ["conceito de cultura sociologia aula", "o que é cultura aula"],
                    "need": ["conceito de cultura", "o que é cultura", "o que e cultura", "cultura na sociologia"],
                    "reject": ["antropologia social e", "diferença entre a antropologia", "cultural diversity", "lesson #", "enem 2019"],
                    "summary": "Cultura é o conjunto aprendido de práticas, sentidos e valores de um grupo. Não é só arte ou erudição. Jeito de cumprimentar, de discordar e de usar o tempo também é cultura.",
                    "learn": ["Definir cultura como prática aprendida", "Dar um exemplo de cultura fora da arte", "Dizer por que cultura muda e mesmo assim orienta a ação"],
                    "example": "Num setor, discordar do chefe na reunião é normal. Em outro, a discordância só acontece depois, em conversa reservada. Os dois jeitos são cultura de trabalho.",
                    "jobBridge": "Antes de copiar um ritual de outra equipe, descreva o sentido que ele tem no grupo de origem.",
                    "check": "Por que o jeito de discordar entra como cultura?",
                },
                {
                    "id": "etnocentrismo",
                    "title": "Etnocentrismo",
                    "wiki": "Etnocentrismo",
                    "queries": ["etnocentrismo aula", "o que é etnocentrismo"],
                    "need": ["etnocentrismo", "etnocêntr", "etnocentr"],
                    "summary": "Etnocentrismo é julgar outro grupo usando só o próprio grupo como medida do certo. O hábito alheio parece erro só porque não é o nosso.",
                    "learn": ["Definir etnocentrismo", "Reconhecer um julgamento feito só a partir do próprio grupo", "Trocar o julgamento por uma pergunta sobre o sentido da prática"],
                    "example": "O analista diz que o cliente “não sabe usar sistema” porque anota o pedido no caderno. O caderno pode ser o registro que a loja confia há anos.",
                    "jobBridge": "Quando um usuário fizer diferente do esperado, escreva o hábito dele antes de chamar de erro.",
                    "check": "Onde está o etnocentrismo na fala do analista?",
                },
                {
                    "id": "relativismo",
                    "title": "Relativismo cultural",
                    "wiki": "Relativismo cultural",
                    "queries": ["relativismo cultural antropologia aula", "o que é relativismo cultural"],
                    "need": ["relativismo cultural", "relativismo"],
                    "summary": "Relativismo cultural pede entender a prática dentro do contexto em que ela existe. Isso não obriga a aceitar todo costume. Obriga a compreender antes de julgar, e a não usar “é cultural” para esconder violência.",
                    "learn": ["Definir relativismo cultural", "Diferenciar compreender de aprovar", "Mostrar um limite: costume não justifica dano a direito"],
                    "example": "Entender por que a comunidade decide em assembleia longa não obriga a aceitar que alguém seja impedido de falar. Compreender o rito e proteger a voz são passos diferentes.",
                    "jobBridge": "Diante de uma prática estranha, escreva primeiro o sentido dela e depois o limite que não pode ser ultrapassado.",
                    "check": "O que o relativismo pede antes do julgamento, e o que ele não autoriza?",
                },
                {
                    "id": "identidade",
                    "title": "Identidade",
                    "wiki": "Identidade cultural",
                    "queries": ["identidade cultural aula", "identidade social o que é"],
                    "need": ["identidade"],
                    "summary": "Identidade é o modo como a pessoa e o grupo se reconhecem: pertencimento, história, língua, trabalho, território. Ela não é uma etiqueta fixa. Muda com a relação e com o olhar do outro.",
                    "learn": ["Definir identidade como reconhecimento, não como rótulo único", "Dar um exemplo de identidade ligada a grupo", "Dizer o risco de reduzir alguém a uma só marca"],
                    "example": "No cadastro, a pessoa é só “cliente inativo”. Fora da tela, ela é comerciante do bairro e indica a loja para os vizinhos. A etiqueta apagou a relação.",
                    "jobBridge": "Revise um rótulo de sistema e diga que parte da pessoa ele deixa de fora.",
                    "check": "O que o rótulo “cliente inativo” deixou de fora?",
                },
            ],
        },
        {
            "id": "diversidade",
            "title": "Diversidade",
            "lessons": [
                {
                    "id": "diversidade-cultural",
                    "title": "Diversidade cultural",
                    "wiki": "Diversidade cultural",
                    "queries": ["diversidade cultural sociologia aula", "diversidade cultural ensino médio"],
                    "need": ["diversidade"],
                    "summary": "Diversidade cultural é a coexistência de modos de vida diferentes. Reconhecer diversidade é contar com essa diferença no desenho da regra, não só celebrar a diferença em cartaz.",
                    "learn": ["Definir diversidade cultural", "Dar um exemplo de diferença que muda o uso de um serviço", "Dizer o que falta quando a diversidade só aparece na propaganda"],
                    "example": "O aplicativo usa só um formato de nome e sobrenome. Quem tem nome composto ou outra ordem de nome trava o cadastro.",
                    "jobBridge": "Escolha um campo de cadastro e teste um nome ou endereço que foge do padrão imaginado.",
                    "check": "Onde o cadastro negou a diversidade na prática?",
                },
                {
                    "id": "relacoes-etnico-raciais",
                    "title": "Relações étnico-raciais",
                    "wiki": "Relações étnico-raciais",
                    "wikiAlt": ["Racismo no Brasil", "Racismo"],
                    "queries": [
                        "relações étnico-raciais ensino médio",
                        "racismo no Brasil aula sociologia",
                        "racismo estrutural explicação aula",
                    ],
                    "need": ["étnico", "etnico", "raciais", "racismo", "racial", "negro", "afro"],
                    "summary": "Relações étnico-raciais são as relações sociais marcadas por raça e etnia, inclusive quando ninguém declara preconceito. Desigualdade de acesso, abordagem e representação também entra nessa conta.",
                    "learn": ["Definir relações étnico-raciais além do insulto explícito", "Dar um exemplo de desigualdade sem ofensa declarada", "Dizer por que “não tive intenção” não apaga o efeito"],
                    "example": "A seleção pede foto e “boa aparência” sem critério. Candidatos negros são cortados com mais frequência, e a empresa diz que só olhou o perfil.",
                    "jobBridge": "Revise um critério vago de seleção ou atendimento e escreva o efeito possível sobre grupos racializados.",
                    "check": "Por que a falta de intenção não fecha o caso da seleção?",
                },
                {
                    "id": "cultura-afro",
                    "title": "Cultura afro-brasileira",
                    "wiki": "Cultura afro-brasileira",
                    "wikiAlt": ["Afro-brasileiros"],
                    "queries": ["cultura afro-brasileira aula", "cultura afro brasileira história"],
                    "need": ["afro", "africana", "negro", "negra"],
                    "summary": "Cultura afro-brasileira é o conjunto de saberes, religiões, artes, línguas e modos de vida formados pela presença africana no Brasil. Ela é parte da formação do país, não um tema à parte da história nacional.",
                    "learn": ["Situar a cultura afro-brasileira na formação do Brasil", "Citar um campo em que ela aparece: religião, arte, língua ou trabalho", "Dizer por que tratá-la como folclore reduz o tema"],
                    "example": "Um material da empresa só lembra a cultura afro-brasileira em novembro. No resto do ano, o conteúdo trata o Brasil como se essa história não estivesse nele.",
                    "jobBridge": "Ao montar um exemplo ou imagem, confira se a história brasileira aparece só como exceção de calendário.",
                    "check": "O que o material de novembro ainda deixa de fora?",
                },
                {
                    "id": "povos-indigenas",
                    "title": "Povos indígenas",
                    "wiki": "Povos indígenas do Brasil",
                    "queries": ["povos indígenas do Brasil aula", "cultura indígena brasileira explicação"],
                    "need": ["indígena", "indigena", "indígenas", "indigenas"],
                    "summary": "Povos indígenas são povos com línguas, territórios e organizações próprias. Não são um grupo único nem uma imagem do passado. Território, língua e autodeterminação entram em qualquer conversa séria sobre eles.",
                    "learn": ["Reconhecer a diversidade dos povos indígenas", "Relacionar povo, território e língua", "Evitar tratar indígena como figura do passado"],
                    "example": "Um mapa turístico marca a aldeia como ponto fotográfico e não diz quem decide a visita. O povo aparece como paisagem, não como sujeito.",
                    "jobBridge": "Se um projeto citar comunidade indígena, pergunte quem fala por ela e qual território está em jogo.",
                    "check": "O que o mapa turístico apagou ao tratar a aldeia como paisagem?",
                },
            ],
        },
        {
            "id": "desigualdade",
            "title": "Desigualdade e vida social",
            "lessons": [
                {
                    "id": "desigualdade-social",
                    "title": "Desigualdade social",
                    "wiki": "Desigualdade social",
                    "queries": ["desigualdade social aula", "o que é desigualdade social"],
                    "need": ["desigualdade"],
                    "summary": "Desigualdade social é a distribuição injusta de renda, escola, segurança, tempo e voz. Ela aparece no resultado e também no ponto de partida. Mérito sozinho não explica quem teve menos chance de tentar.",
                    "learn": ["Definir desigualdade social", "Separar ponto de partida de resultado", "Dar um exemplo em que a mesma regra pesa diferente"],
                    "example": "Dois alunos fazem a mesma prova online. Um tem banda estável e quarto silencioso. O outro cai da chamada no meio. A nota registra o resultado e esconde a largada.",
                    "jobBridge": "Ao ler um indicador, escreva uma condição de partida que o número não mostra.",
                    "check": "O que a nota igual da prova deixou de mostrar?",
                },
                {
                    "id": "trabalho",
                    "title": "Trabalho",
                    "wiki": "Trabalho (economia)",
                    "wikiAlt": ["Divisão social do trabalho"],
                    "queries": ["sociologia do trabalho aula", "conceito de trabalho sociologia"],
                    "need": ["sociologia do trabalho", "conceito de trabalho", "mundo do trabalho", "trabalho"],
                    "summary": "Trabalho é atividade que produz bem, serviço ou cuidado. Na sociologia, ele organiza renda, tempo, identidade e hierarquia. Nem todo trabalho aparece como emprego formal.",
                    "learn": ["Definir trabalho além do emprego com carteira", "Relacionar trabalho, tempo e hierarquia", "Reconhecer trabalho invisível, como cuidado"],
                    "example": "A planilha conta as horas do suporte e não conta o tempo de quem acalma o cliente no balcão. Esse cuidado também é trabalho, e ficou fora da conta.",
                    "jobBridge": "Num fluxo, liste uma tarefa necessária que ninguém mede.",
                    "check": "Qual trabalho o indicador da planilha deixou invisível?",
                },
                {
                    "id": "consumo",
                    "title": "Consumo",
                    "wiki": "Consumo",
                    "queries": ["sociedade de consumo sociologia aula", "consumo e consumismo sociologia"],
                    "need": ["consumo", "consumismo", "consumidor"],
                    "summary": "Consumo é usar bens e serviços. Na vida social, ele também marca pertencimento, status e desejo. Consumir o necessário e consumir para ser visto são movimentos diferentes.",
                    "learn": ["Definir consumo como prática social", "Diferenciar necessidade de sinal de status", "Apontar um efeito do consumo sobre desigualdade ou ambiente"],
                    "example": "A equipe troca de celular todo ano porque o grupo trata o aparelho como prova de atualização. A função do aparelho antigo ainda bastava.",
                    "jobBridge": "Diante de uma troca de ferramenta, separe o que ela faz melhor e o que ela só sinaliza.",
                    "check": "O que a troca de celular estava sinalizando, além da função?",
                },
                {
                    "id": "movimentos-sociais",
                    "title": "Movimentos sociais",
                    "wiki": "Movimento social",
                    "queries": ["movimentos sociais aula", "o que são movimentos sociais"],
                    "need": ["movimento social", "movimentos sociais", "movimentos"],
                    "summary": "Movimento social é ação coletiva continuada para mudar ou defender uma situação. Não é só protesto de um dia. Tem pauta, grupo e conflito com quem mantém a regra atual.",
                    "learn": ["Definir movimento social", "Diferenciar ação coletiva de reclamação isolada", "Nomear pauta e público de um movimento"],
                    "example": "Moradores pedem ponto de ônibus há meses, com abaixo-assinado e reunião. Isso é ação coletiva com pauta, não um desabafo solto.",
                    "jobBridge": "Quando várias pessoas repetirem a mesma queixa, trate como pauta coletiva e registre quem é afetado.",
                    "check": "O que transforma o pedido do ponto de ônibus em movimento, e não em queixa isolada?",
                },
            ],
        },
        {
            "id": "pessoas-sistemas",
            "title": "Pessoas e sistemas",
            "lessons": [
                {
                    "id": "alteridade",
                    "title": "Alteridade",
                    "wiki": "Alteridade",
                    "queries": ["alteridade aula", "alteridade o que é antropologia"],
                    "need": ["alteridade"],
                    "summary": "Alteridade é reconhecer o outro como outro, com experiência própria, e não como cópia de quem observa. Sem alteridade, o sistema é desenhado para o próprio time e chamado de padrão.",
                    "learn": ["Definir alteridade", "Mostrar um desenho feito só a partir de quem constrói", "Fazer uma pergunta que traga a experiência de outra pessoa"],
                    "example": "O time acha óbvio o menu porque usa o sistema todo dia. A pessoa do primeiro acesso não acha o botão e desiste.",
                    "jobBridge": "Peça para alguém de fora do time completar a tarefa principal sem ajuda e anote onde travou.",
                    "check": "Onde faltou alteridade no desenho do menu?",
                },
                {
                    "id": "observacao",
                    "title": "Observação",
                    "wiki": "Observação participante",
                    "queries": ["observação participante antropologia aula", "método etnográfico observação"],
                    "need": ["observação participante", "observacao participante", "etnograf", "método etnográfico", "metodo etnografico"],
                    "reject": ["psicologia", "prof. dr", "tipos de observação em psicologia"],
                    "summary": "Observação, nas ciências sociais, é acompanhar a prática no lugar onde ela acontece, com registro do que as pessoas fazem, não só do que dizem. Entrevista ajuda. Ver o fluxo evita inventar o usuário.",
                    "learn": ["Definir observação como método", "Diferenciar o que a pessoa diz do que ela faz", "Registrar um fato observado sem julgamento imediato"],
                    "example": "O atendente diz que segue o roteiro. Na observação, ele pula dois campos porque o cliente já está irritado. O roteiro oficial e a prática real divergem.",
                    "jobBridge": "Antes de redesenhar um atendimento, observe três casos reais e anote os desvios do roteiro.",
                    "check": "O que a observação mostrou que a entrevista escondeu?",
                },
                {
                    "id": "processo-trabalho",
                    "title": "Processo de trabalho",
                    "wiki": "Sociologia do trabalho",
                    "wikiAlt": ["Divisão do trabalho"],
                    "queries": ["processo de trabalho sociologia aula", "mundo do trabalho sociologia aula"],
                    "need": ["processo de trabalho", "mundo do trabalho", "organização do trabalho", "organizacao do trabalho"],
                    "summary": "Processo de trabalho é a sequência real de tarefas, com quem faz, com que ferramenta e sob qual pressão. O desenho oficial e o caminho que as pessoas inventam para dar conta podem ser diferentes.",
                    "learn": ["Descrever um processo pelo caminho real", "Apontar um desvio criado para cumprir prazo", "Dizer quem sente o custo desse desvio"],
                    "example": "O sistema exige três aprovações. Para não atrasar a entrega, a equipe aprova no papel e lança depois. O processo oficial ficou no manual.",
                    "jobBridge": "Desenhe o caminho que a equipe realmente faz, inclusive o atalho, antes de propor sistema novo.",
                    "check": "Qual é o processo real de aprovação nesse caso?",
                },
                {
                    "id": "exclusao-digital",
                    "title": "Exclusão digital",
                    "wiki": "Exclusão digital",
                    "queries": ["exclusão digital aula", "exclusão digital o que é"],
                    "need": ["exclusão digital", "exclusao digital", "inclusão digital", "inclusao digital"],
                    "summary": "Exclusão digital é ficar sem acesso, sem habilidade ou sem condição de usar a tecnologia que virou porta de serviço. Não é só falta de aparelho. Também é falta de tempo, de letramento e de desenho acessível.",
                    "learn": ["Definir exclusão digital", "Citar uma causa além da falta de aparelho", "Mostrar um serviço que exclui quem não domina o canal digital"],
                    "example": "A matrícula só existe no site. Quem tem celular, mas nunca preencheu formulário online, perde o prazo mesmo estando com o aparelho na mão.",
                    "jobBridge": "Em um serviço digital, escreva o caminho de quem tem aparelho e mesmo assim não consegue concluir.",
                    "check": "Por que ter celular não bastou para fazer a matrícula?",
                },
            ],
        },
    ],
}


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def wiki_pt(title: str) -> dict | None:
    q = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title,
            "prop": "extracts|info",
            "inprop": "url",
            "exintro": 1,
            "explaintext": 1,
            "redirects": 1,
            "format": "json",
        }
    )
    req = urllib.request.Request(
        "https://pt.wikipedia.org/w/api.php?" + q,
        headers={"User-Agent": UA},
    )
    data = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                data = json.loads(res.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as err:
            if err.code == 429 and attempt < 4:
                time.sleep(2 + attempt * 3)
                continue
            return None
        except Exception:
            return None
    if not isinstance(data, dict):
        return None
    pages = (data.get("query") or {}).get("pages") or {}
    for pid, page in pages.items():
        if str(pid) == "-1":
            continue
        extract = (page.get("extract") or "").strip()
        if len(extract) < 40:
            continue
        if "pode referir-se a" in extract.lower()[:120] or "pode referir-se a:" in extract.lower()[:160]:
            continue
        return {
            "wikiTitle": page.get("title") or title,
            "extract": extract[:900],
            "url": page.get("fullurl"),
        }
    return None


def wiki_search_title(query: str) -> str | None:
    q = urllib.parse.urlencode(
        {
            "action": "opensearch",
            "search": query,
            "limit": 8,
            "namespace": 0,
            "format": "json",
        }
    )
    req = urllib.request.Request(
        "https://pt.wikipedia.org/w/api.php?" + q,
        headers={"User-Agent": UA},
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                data = json.loads(res.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as err:
            if err.code == 429 and attempt < 4:
                time.sleep(2 + attempt * 3)
                continue
            return None
        except Exception:
            return None
    else:
        return None
    if not isinstance(data, list) or len(data) < 2:
        return None
    for found in data[1] or []:
        low = str(found).lower()
        if low.endswith("(desambiguação)") or "desambiguação" in low:
            continue
        return str(found)
    return None


def wiki_keywords(query: str) -> list[str]:
    words = [norm(w) for w in re.split(r"[^a-zA-ZÀ-ú0-9]+", query or "") if len(w) >= 5]
    if not words:
        words = [norm(w) for w in re.split(r"[^a-zA-ZÀ-ú0-9]+", query or "") if len(w) >= 4]
    return words


def wiki_title_matches(found_title: str, query: str) -> bool:
    ft = norm(found_title)
    keys = wiki_keywords(query)
    if not keys:
        return True
    return any(k in ft for k in keys)


def wiki_resolve(title: str, alts: list[str] | None = None) -> dict | None:
    for cand in [title, *(alts or [])]:
        if not cand:
            continue
        hit = wiki_pt(cand)
        if hit and wiki_title_matches(hit["wikiTitle"], cand):
            return hit
        time.sleep(0.6)
    for cand in [title, *(alts or [])]:
        if not cand:
            continue
        found = wiki_search_title(cand)
        if not found or not wiki_title_matches(found, cand):
            continue
        hit = wiki_pt(found)
        if hit and wiki_title_matches(hit["wikiTitle"], cand):
            return hit
        time.sleep(0.6)
    return None


def norm(text: str) -> str:
    text = (text or "").lower()
    repl = str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc")
    return text.translate(repl)


def video_ok(item: dict, need: list[str], reject: list[str] | None = None) -> bool:
    title = norm(item.get("title") or "")
    if re.search(
        r"clipe|lyrics|funk|gameplay|minecraft|shorts|infantil|crian[cç]a|propriedade|matematic",
        title,
    ):
        return False
    for pat in reject or []:
        if norm(pat) in title:
            return False
    dur = item.get("durationSec")
    if isinstance(dur, int) and (dur < 120 or dur > 40 * 60):
        return False
    if not need:
        return True
    return any(token_hits_title(token, title) for token in need)


def token_hits_title(token: str, title: str) -> bool:
    t = norm(token)
    if not t:
        return False
    if " " in t:
        return t in title
    if len(t) <= 7:
        return re.search(r"(?<![a-z0-9])" + re.escape(t) + r"([a-z0-9]|$)", title) is not None
    return t in title


def wiki_read_ok(lesson: dict, node: dict) -> bool:
    source = node.get("source") or {}
    wt = source.get("wikiTitle") or ""
    if not wt or not node.get("reads"):
        return False
    for cand in [lesson["wiki"], *(lesson.get("wikiAlt") or [])]:
        if wiki_title_matches(wt, cand):
            return True
    return False


def video_needs_replace(lesson: dict, current: dict | None) -> bool:
    if not current:
        return True
    title = current.get("title") or ""
    dur = current.get("durationSec")
    if not isinstance(dur, int):
        dur = 300
    return not video_ok(
        {"title": title, "durationSec": dur},
        lesson["need"],
        lesson.get("reject"),
    )


def find_video(lesson: dict, used: set[str]) -> dict | None:
    pool = []
    for query in lesson["queries"]:
        for item in videos.search_with_cache(query, n=12):
            vid = item.get("videoId")
            if not vid or vid in used:
                continue
            if video_ok(item, lesson["need"], lesson.get("reject")):
                pool.append(item)
        time.sleep(0.2)
        if pool:
            break
    if not pool:
        return None
    pool.sort(key=lambda item: -(item.get("view_count") or 0))
    best = pool[0]
    used.add(best["videoId"])
    return {
        "videoId": best["videoId"],
        "title": best.get("title"),
        "channel": best.get("channel"),
        "duration": best.get("duration") or "~10m",
        "url": best.get("url"),
        "why": "YouTube · " + (lesson["queries"][0]),
    }


def rotate(options: list[str], seed: str) -> tuple[list[str], int]:
    correct = options[0]
    shift = sum(ord(c) for c in seed) % len(options)
    ordered = options[shift:] + options[:shift]
    return ordered, ordered.index(correct)


def build_study(spec: dict, used: set[str]) -> dict:
    folder = STUDIES / spec["id"]
    sections = []
    nodes = {}
    questions = {}
    topic_bank = {}
    projects = []
    missing = []
    for section in spec["sections"]:
        topics = []
        section_lessons = []
        for lesson in section["lessons"]:
            wiki = wiki_resolve(lesson["wiki"], lesson.get("wikiAlt"))
            time.sleep(0.2)
            video = find_video(lesson, used)
            if not video:
                missing.append(lesson["id"])
            reads = []
            if wiki and wiki.get("url"):
                reads.append(
                    {
                        "title": "Wikipedia — " + wiki["wikiTitle"],
                        "url": wiki["url"],
                        "type": "article",
                        "source": "free",
                    }
                )
            node = {
                "title": lesson["title"],
                "sectionId": section["id"],
                "topicId": section["id"] + "-bloco",
                "summary": lesson["summary"],
                "learn": lesson["learn"],
                "example": lesson["example"],
                "jobBridge": lesson["jobBridge"],
                "check": lesson["check"],
                "videos": [video] if video else [],
                "reads": reads,
                "estimatedMinutes": 16,
                "source": {
                    "wikiTitle": (wiki or {}).get("wikiTitle"),
                    "url": (wiki or {}).get("url"),
                },
            }
            nodes[lesson["id"]] = node
            section_lessons.append(lesson)
            print(
                f"{spec['id']} · {lesson['title']} · wiki={'ok' if wiki else 'faltou'} · video={(video or {}).get('title', 'faltou')}",
                flush=True,
            )
        topic_id = section["id"] + "-bloco"
        topics.append(
            {
                "id": topic_id,
                "title": section["title"],
                "children": [{"id": lesson["id"], "title": lesson["title"]} for lesson in section["lessons"]],
            }
        )
        sections.append({"id": section["id"], "title": section["title"], "topics": topics})

        siblings = section["lessons"]
        for lesson in siblings:
            others = [item for item in siblings if item["id"] != lesson["id"]]
            correct = lesson["summary"].split(". ")[0] + "."
            wrong = [item["summary"].split(". ")[0] + "." for item in others[:3]]
            while len(wrong) < 3:
                wrong.append("O nome da matéria basta; o caso não muda a decisão.")
            opts, ans = rotate([correct] + wrong[:3], lesson["id"])
            questions[lesson["id"]] = {
                "scenario": lesson["example"],
                "prompt": lesson["check"],
                "options": opts,
                "answer": ans,
                "explain": lesson["summary"],
            }
        first, second, last = siblings[0], siblings[1], siblings[-1]
        q1, a1 = rotate(
            [
                f"Explicar “{section['title']}” ligando {first['title']}, {second['title']} e {last['title']}.",
                "Marcar as aulas como feitas sem abrir o material.",
                "Decorar os nomes e pular o caso.",
                "Trocar o conceito por uma opinião solta.",
            ],
            topic_id + "1",
        )
        q2, a2 = rotate(
            [
                f"Começar por “{first['title']}” e só avançar com o critério da aula.",
                "Começar pelo último item porque parece mais fácil.",
                "Misturar todos os blocos sem ordem.",
                "Assistir a um vídeo qualquer e marcar o bloco.",
            ],
            topic_id + "2",
        )
        q3, a3 = rotate(
            [
                f"Usar “{first['title']}” e “{last['title']}” num caso, com um critério de checagem.",
                "Repetir o título do bloco como se fosse a resposta.",
                "Entregar só a definição decorada.",
                "Dizer que o tema não muda nenhuma decisão.",
            ],
            topic_id + "3",
        )
        topic_bank[topic_id] = {
            "title": section["title"],
            "questions": [
                {
                    "id": topic_id + "::scope",
                    "scenario": f"Você terminou as aulas de “{section['title']}”.",
                    "prompt": "O que significa ter fechado o bloco?",
                    "options": q1,
                    "answer": a1,
                    "explain": "Bloco fechado é conseguir ligar os conceitos num caso.",
                },
                {
                    "id": topic_id + "::start",
                    "scenario": f"Um colega pede para começar “{section['title']}”.",
                    "prompt": "Qual é o primeiro passo coerente?",
                    "options": q2,
                    "answer": a2,
                    "explain": f"A ordem começa por “{first['title']}”.",
                },
                {
                    "id": topic_id + "::apply",
                    "scenario": f"Precisa mostrar que aprendeu “{section['title']}”.",
                    "prompt": "Como você demonstra isso?",
                    "options": q3,
                    "answer": a3,
                    "explain": "Aprender aparece quando o conceito entra num caso com critério.",
                },
            ],
        }
        anchors = [lesson["title"] for lesson in siblings]
        projects.append(
            {
                "id": "proj-" + section["id"],
                "afterSectionId": section["id"],
                "title": "Caso · " + section["title"],
                "eyebrow": "Desafio · " + section["title"],
                "scenario": siblings[0]["example"] + " Use os conceitos desta seção antes de propor qualquer atalho.",
                "goal": "Monte a leitura do caso. A entrada está no cenário. A saída são os campos. Sem entregar código.",
                "constraints": [
                    "Use o vocabulário da seção.",
                    "Liste conceitos separados por vírgula.",
                    "Não pule para uma solução antes de nomear o problema.",
                ],
                "inputNote": "ENTRADA: o caso descrito no cenário.",
                "outputNote": "SAÍDA: preencha os campos. O gabarito fica oculto.",
                "fields": [
                    {
                        "id": "conceitos",
                        "label": "Conceitos da seção",
                        "hint": "Nomes que esta seção ensinou",
                        "type": "tokens",
                        "placeholder": ", ".join(anchors[:3]),
                    },
                    {
                        "id": "ordem",
                        "label": "Ordem de uso",
                        "hint": "O que vem antes do atalho",
                        "type": "choice",
                        "options": [
                            {"value": "conceito", "label": "Conceito e critério, depois a solução"},
                            {"value": "atalho", "label": "Solução primeiro, conceito depois"},
                            {"value": "pular", "label": "Pular a seção"},
                        ],
                    },
                    {
                        "id": "checagem",
                        "label": "Como conferir",
                        "hint": "Sinal de que a leitura ficou correta",
                        "type": "tokens",
                        "placeholder": "caso, critério, efeito",
                    },
                ],
                "answer": {
                    "conceitos": {
                        "anyOf": [[name, name.lower()] for name in anchors],
                        "minGroups": 2,
                    },
                    "ordem": {"equals": "conceito"},
                    "checagem": {
                        "anyOf": [["caso"], ["criterio", "critério"], ["efeito", "resultado"]],
                        "minGroups": 1,
                    },
                },
                "hintsOnFail": [
                    "Releia os títulos das aulas desta seção.",
                    "O critério vem antes do atalho.",
                ],
            }
        )

    tree = {"slug": spec["id"], "title": spec["title"], "sections": sections}
    save_json(folder / "tree.json", tree)
    save_json(
        folder / "topics.json",
        {"version": 1, "schema": "study-topics", "studyId": spec["id"], "nodes": nodes},
    )
    save_json(
        folder / "quizzes.json",
        {
            "version": 1,
            "xpPerCorrect": 15,
            "xpPerfectBonus": 40,
            "xpTopicPass": 45,
            "note": "Quizzes da trilha, com caso da aula e distratores do mesmo bloco.",
            "questions": questions,
            "topics": topic_bank,
        },
    )
    save_json(
        folder / "projects.json",
        {"version": 1, "xpPass": 120, "passRatio": 1, "projects": projects},
    )
    status = "ready" if not missing else "partial"
    save_json(
        folder / "status.json",
        {"id": spec["id"], "status": status, "missingVideos": missing, "lessons": len(nodes)},
    )
    return {
        "id": spec["id"],
        "title": spec["title"],
        "short": spec["short"],
        "kind": "humanities",
        "status": status,
        "grade": False,
        "tree": f"data/studies/{spec['id']}/tree.json",
        "topics": f"data/studies/{spec['id']}/topics.json",
        "quizzes": f"data/studies/{spec['id']}/quizzes.json",
        "projects": f"data/studies/{spec['id']}/projects.json",
        "leafCount": len(nodes),
        "sectionCount": len(sections),
        "missingVideos": missing,
    }


def registry_entry(spec: dict) -> dict:
    status_path = STUDIES / spec["id"] / "status.json"
    status = json.loads(status_path.read_text(encoding="utf-8"))
    return {
        "id": spec["id"],
        "title": spec["title"],
        "short": spec["short"],
        "kind": "humanities",
        "status": status.get("status", "partial"),
        "grade": False,
        "tree": f"data/studies/{spec['id']}/tree.json",
        "topics": f"data/studies/{spec['id']}/topics.json",
        "quizzes": f"data/studies/{spec['id']}/quizzes.json",
        "projects": f"data/studies/{spec['id']}/projects.json",
        "leafCount": status.get("lessons", 0),
        "sectionCount": len(spec["sections"]),
    }


def ensure_registry() -> None:
    specs = [CITIZENSHIP, SOCIO]
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    ids = {s["id"] for s in specs}
    keep = [s for s in registry.get("studies") or [] if s.get("id") not in ids]
    registry["studies"] = keep + [registry_entry(spec) for spec in specs]
    save_json(REGISTRY, registry)


def repair() -> None:
    """Completa leitura que faltou e troca vídeo fora do tópico, sem refazer a trilha."""
    used: set[str] = set()
    specs = {CITIZENSHIP["id"]: CITIZENSHIP, SOCIO["id"]: SOCIO}
    for spec in specs.values():
        path = STUDIES / spec["id"] / "topics.json"
        pack = json.loads(path.read_text(encoding="utf-8"))
        lessons = {
            lesson["id"]: lesson
            for section in spec["sections"]
            for lesson in section["lessons"]
        }
        for node in pack["nodes"].values():
            for video in node.get("videos") or []:
                if video.get("videoId"):
                    used.add(video["videoId"])
        for lid, lesson in lessons.items():
            node = pack["nodes"][lid]
            if not node.get("reads") or not wiki_read_ok(lesson, node):
                wiki = wiki_resolve(lesson["wiki"], lesson.get("wikiAlt"))
                time.sleep(1.0)
                if wiki and wiki.get("url"):
                    node["reads"] = [
                        {
                            "title": "Wikipedia — " + wiki["wikiTitle"],
                            "url": wiki["url"],
                            "type": "article",
                            "source": "free",
                        }
                    ]
                    node["source"] = {"wikiTitle": wiki["wikiTitle"], "url": wiki["url"]}
                    print(f"wiki ok · {lesson['title']} · {wiki['wikiTitle']}", flush=True)
                else:
                    print(f"wiki faltou · {lesson['title']} · {lesson['wiki']}", flush=True)
            current = (node.get("videos") or [None])[0]
            if not video_needs_replace(lesson, current):
                continue
            if current and current.get("videoId"):
                used.discard(current["videoId"])
            video = find_video(lesson, used)
            node["videos"] = [video] if video else []
            print(f"video · {lesson['title']} · {(video or {}).get('title', 'faltou')}", flush=True)
        save_json(path, pack)
        missing = [lid for lid, node in pack["nodes"].items() if not node.get("videos")]
        status_path = STUDIES / spec["id"] / "status.json"
        status = json.loads(status_path.read_text(encoding="utf-8"))
        final = "ready" if not missing else "partial"
        status["status"] = final
        status["missingVideos"] = missing
        save_json(status_path, status)
    ensure_registry()


def main() -> None:
    if "--repair" in sys.argv:
        repair()
        return
    used: set[str] = set()
    built = [build_study(CITIZENSHIP, used), build_study(SOCIO, used)]
    ensure_registry()
    for item in built:
        print(item["id"], item["status"], "aulas", item["leafCount"], "sem video", item["missingVideos"])


if __name__ == "__main__":
    main()
