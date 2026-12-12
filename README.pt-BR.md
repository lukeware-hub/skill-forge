# skill-forge

[English](README.md) | Português

Um plugin do Claude Code com uma skill, `skill-forge`: você dá o(s) link(s) de YouTube e ela transforma o que o vídeo
ensina em uma **nova skill do Claude Code**, publicada como repositório próprio `lukeware-hub/skill-<conceito>` com release e tag.

```
Você: cria uma skill a partir desse vídeo: https://www.youtube.com/watch?v=<id>
Claude: Nome do repo? [x] skill-<conceito> (Recomendado)  [ ] outro
Claude: Publicado: https://github.com/lukeware-hub/skill-<conceito> (release v0.1.0)
```

## Sumário

- [Como funciona](#como-funciona)
- [Sem amarra de tecnologia](#sem-amarra-de-tecnologia)
- [Qualquer assunto](#qualquer-assunto-finanças-apis-código-o-que-for)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Como usar](#como-usar)
- [Onde as skills geradas ficam](#onde-as-skills-geradas-ficam)
- [Atualizar e desinstalar](#atualizar-e-desinstalar)
- [Limites](#limites)
- [Problemas comuns](#problemas-comuns)
- [Desenvolver e testar](#desenvolver-e-testar)
- [Licença](#licença)

## Como funciona

0. **Dedup** (passo 0): `scripts/find_skill.py` procura em `lukeware-hub` a impressão digital privada de cada vídeo (em `source.json`; o id puro ainda é procurado em repos antigos) e uma skill do mesmo conceito; busca que falha significa "desconhecido", nunca "não achou". Skills antigas são atualizadas antes com `scripts/migrate.py`. Link já conhecido para e diz qual skill o tem; conceito já conhecido é **melhorado** (`scripts/add_source.py` registra o vídeo como impressão digital no `source.json`, sobe a versão menor, escreve um CHANGELOG que não cita nada e recusa repetido; depois exemplos, validação, release e tag) em vez de criar skill nova.
1. **Confere** se o `skill-video-notes` está instalado e o `gh` está logado. Se não, mostra os comandos de instalação e para.
2. **Lê cada vídeo** pelo `skill-video-notes` (nota em Markdown). Só oferece o `skill-video-offline` quando o vídeo depende do que aparece na tela.
3. **Classifica a fonte** (`method`, `tool-tutorial`, `tips-list`, `lecture` ou `coding`; guardado em `.skill-forge/source.json`) e **extrai o conceito** (o que o agente aprende, o método em etapas neutras de tecnologia, verificações de qualidade, armadilhas) com palavras próprias, sem copiar a transcrição, e propõe o nome do repo `skill-<conceito>`, o nome da skill e a descrição. Você escolhe em uma pergunta de múltipla escolha.
4. **Cria o esqueleto** com `scripts/scaffold.py` e escreve o `SKILL.md` e os dois READMEs, sem nenhuma seção sobre o vídeo. `SKILL.md` e `README.md` ficam em inglês, `README.pt-BR.md` em português.
5. **Valida** com `scripts/check_skill.py`, `claude plugin validate .`, uma **revisão de fidelidade** por um subagente separado (`templates/fidelity-review.md`: lista o que a skill perdeu, distorceu ou inventou em relação à nota do vídeo; corrigido antes de publicar) e um teste de gatilho feito por um subagente separado (`templates/trigger-test.md`).
6. **Publica só depois do seu sim explícito no chat**, e então sempre com release e tag: commit, `gh repo create lukeware-hub/skill-<conceito> --public --source . --push` e `gh release create v0.1.0` (que cria a tag).
7. **Informa** a URL do repo, a URL da release e os comandos de instalação.

Toda skill gerada, e toda versão nova dela, termina com release e tag. Subir a versão atualiza `plugin.json`, `marketplace.json` e `CHANGELOG.md` juntos.

## Tipos de fonte, e o agente faz o trabalho

O objetivo: cada link gera uma skill nova, ou melhora uma existente, para que agentes do Claude Code e do Claude Cowork consigam **fazer** o que o vídeo ensina, do jeito do vídeo, com as ferramentas dele ou outras opções.

| tipo | resultado |
| --- | --- |
| `method` | uma skill de conceito com passos neutros de ferramenta |
| `tool-tutorial` | os passos podem citar a ferramenta (ela é o assunto), mais uma seção "Other options" |
| `tips-list` / `lecture` | uma skill por método coerente, ou uma skill-pacote com índice de dicas (você escolhe, recomendada primeiro) |
| `coding` | passos com código e comandos; trechos em `references/examples.md` |

Cada etapa de uma skill gerada diz o que o **agente faz** (arquivos, comandos, conectores, navegador, MCP), o que a **pessoa faz** (só o que o agente não consegue: entrar em conta, pagar, aprovar) e o que fazer **se não houver ferramenta**. Itens do método que não vêm do vídeo terminam com "(forge advice)". Nenhum arquivo de uma skill gerada cita o vídeo, o canal, o autor ou o título (veja a regra de direitos autorais abaixo).

## Sem amarra de tecnologia

Uma skill gerada nunca fica presa a uma ferramenta, modelo, fornecedor ou app. Ela guarda o **conceito**: o que o agente aprende a fazer, o método em etapas, por que cada etapa existe, as verificações de qualidade e as armadilhas. Cada etapa diz a *capacidade* de que precisa (por exemplo "um gerador de texto para vídeo que aceita uma imagem inicial"). **Na hora de rodar**, a skill gerada lista essas capacidades, detecta o que você já tem, lê o `references/examples.md` e oferece esses caminhos concretos em múltipla escolha (a recomendada primeiro, com o motivo, exemplos desatualizados sinalizados) e **você decide**. Um caminho novo que funcione pode ser adicionado ao `examples.md` numa versão posterior. O que é concreto no método (ferramentas, configurações, código, comandos, padrões de prompt) e as alternativas conhecidas ficam só no `references/examples.md`, marcados "(example, as of AAAA-MM)" e sem compromisso; a seção do README "Exemplos (podem estar desatualizados)" só aponta para ele. O `scripts/check_skill.py` garante isso: os nomes listados em `.skill-forge/tools.txt` não podem aparecer no `SKILL.md` no `SKILL.md`, e o `references/examples.md` precisa existir.

## Qualquer assunto: finanças, APIs, código, o que for

O forge funciona para qualquer tema que a fonte ensine, não só produção de vídeo. Além do tipo de fonte, ele classifica o **domínio** (`general`, `finance`, `health`, `legal` ou `safety-critical`, guardado como `domain` em `.skill-forge/source.json`; `scaffold.py --domain`) e decide se a skill precisa de **integrações** (`scaffold.py --with-scripts`).

- **Domínios sensíveis.** Qualquer domínio diferente de `general` ganha uma seção `## Safety`: não é aconselhamento profissional; nada de recomendação personalizada de compra, venda, tratamento ou jurídica apresentada como conselho (ela apresenta informação, critérios e cenários e o usuário decide); fonte e data para cada número; incerteza sinalizada; sugestão de um profissional qualificado quando o risco é alto. O `check_skill.py` exige a seção.
- **Integrações.** Uma skill pode trazer `scripts/` (biblioteca padrão primeiro) com testes em `tests/` e uma seção `## Integrations`: para cada API ou serviço externo, a capacidade, como o provedor é escolhido na hora (opções em `references/examples.md`, o usuário decide), autenticação **só por variáveis de ambiente** (o nome da variável, nunca o valor), limites de uso e tratamento de falhas. O `check_skill.py` falha com qualquer coisa que pareça segredo (chaves `sk-`, ids AWS `AKIA`, tokens `ghp_` e `xox`, valor literal em `api_key = "..."`, arquivo `.env` commitado) e exige uma pasta `tests/` com ao menos um teste quando existe `scripts/`. O `--with-scripts` cria `scripts/`, `tests/` com um exemplo de pytest e as entradas de `.env` no `.gitignore`.
- **Ações no mundo real.** Um estágio com efeito externo (ordens, dinheiro, mensagens, publicar, apagar, gravar numa conta) traz uma linha "Confirm with the person before:"; a regra gerada é que nada executa sem um sim explícito no chat para aquela ação, com modo somente leitura, sandbox ou simulado como padrão. A checagem é uma heurística simples: um estágio que usa as palavras order, trade, buy, sell, pay, transfer, send, publish ou delete precisa conter essa linha.

Exemplo 1, uma skill de finanças (domínio `finance`): a partir de uma fonte sobre ler os resultados trimestrais de uma empresa, o forge faz uma skill cujos estágios buscam os demonstrativos e calculam os indicadores, uma seção Integrations para o provedor de dados de mercado (escolhido na hora, a chave numa variável de ambiente), uma seção Safety e uma linha "Confirm with the person before:" em qualquer estágio que enviaria uma ordem (modo simulado por padrão).

Exemplo 2, uma skill de API (domínio `general`, com scripts): a partir de uma fonte sobre sincronizar pedidos entre dois serviços, o forge faz uma skill com scripts testados, uma entrada de Integrations por serviço (capacidade, opções de provedor, a variável de ambiente da credencial, limites de uso, o que fazer quando uma chamada falha) e uma linha de confirmação antes de qualquer escrita.

## Regra de direitos autorais: nenhuma referência ao vídeo de origem

Uma skill gerada ensina o método com palavras próprias e **não tem nenhuma referência ao vídeo de origem**: nada de URL ou id do vídeo, nome de canal, título, nome de autor ou criador, nem citações, em nenhum arquivo (`SKILL.md`, `references/examples.md`, READMEs, CHANGELOG, `plugin.json`, `marketplace.json`) e nada nas notas de release, na descrição do repo ou nas mensagens de commit. Para ainda evitar duplicatas, o `.skill-forge/source.json` guarda só um hash de mão única de cada id (`source_fingerprints`), que não é uma referência. O `scripts/check_skill.py` falha com qualquer URL youtube.com ou youtu.be, id de vídeo antigo, título "Sources" / "Source video(s)" / "Vídeos de origem", ou termo cujo hash esteja em `.skill-forge/banned.txt` (adicione com `check_skill.py <repo> --ban "termo"`); o `scripts/migrate.py` limpa repos feitos antes da 0.3.0. Releases, tags e histórico do git anteriores à 0.3.0 não são reescritos.

## Requisitos

| Ferramenta | Para quê | Obrigatória? |
| --- | --- | --- |
| [Claude Code](https://docs.claude.com/en/docs/claude-code) (um terminal) | roda a própria forja | Sim |
| Claude Cowork (app desktop do Claude) | usa as skills que a forja gera; a forja em si precisa do terminal | Opcional |
| `git` e CLI `claude` | commits, `claude plugin validate` | Sim |
| [GitHub CLI](https://cli.github.com) (`gh`), logado com direitos em `lukeware-hub` | cria o repo e a release | Sim |
| Python 3.10+ | roda os scripts (só biblioteca padrão) | Sim |
| plugin `skill-video-notes` | transcrição e notas do vídeo | Sim |
| plugin `skill-video-offline` | baixa o MP4 para olhar os quadros | Opcional |

Instale os dois plugins companheiros:

```
claude plugin marketplace add lukeware-hub/skill-video-notes
claude plugin install skill-video-notes@skill-video-notes
claude plugin marketplace add lukeware-hub/skill-video-offline
claude plugin install skill-video-offline@skill-video-offline
```

Entre no GitHub com `gh auth login`.

## Instalação

**Opção A: dentro do Claude Code** (digite na caixa de conversa):

```
/plugin marketplace add lukeware-hub/skill-forge
/plugin install skill-forge@skill-forge
```

**Opção B: pelo terminal:**

```
claude plugin marketplace add lukeware-hub/skill-forge
claude plugin install skill-forge@skill-forge
```

**Opção C: peça ao Claude.** Diga: "instale o plugin skill-forge do marketplace lukeware-hub/skill-forge".
O Claude roda os comandos da opção B.

**Opção D: app desktop do Claude / Cowork.** Nas configurações de plugins do app, adicione o marketplace `lukeware-hub/skill-forge` e instale `skill-forge`, ou peça ao Claude lá para instalar. O caminho exato do menu pode mudar entre versões do app. A forja precisa de um terminal com `git`, `gh`, `python` e a CLI `claude`, então rode-a no Claude Code; as skills geradas não exigem isso, a menos que o método peça, e instalam no Cowork do mesmo jeito.

Depois **abra uma nova sessão do Claude Code** (ou reinicie o app) para a skill carregar. Confira com
`claude plugin list`: deve aparecer `skill-forge@skill-forge`, status enabled.

## Como usar

| você pede | o que acontece |
| --- | --- |
| "cria uma skill a partir desse vídeo: https://www.youtube.com/watch?v=<id>" | um vídeo vira uma skill |
| "transforma esses vídeos em uma skill: https://www.youtube.com/watch?v=<id1> https://www.youtube.com/watch?v=<id2>" | dois vídeos alimentam uma skill |
| "faz uma skill desse vídeo e salva em `C:\work\skill-x`" | o repo é criado na pasta que você indicar |
| "adiciona esse vídeo na skill skill-x" (link de um conceito que já tem skill) | a skill existente é melhorada: nova fonte, método mesclado, versão menor, release |
| `/skill-forge:skill-forge <link>` | chama a skill pelo nome |

## Onde as skills geradas ficam

Por padrão em uma pasta nova `skill-<conceito>` ao lado da pasta em que você está trabalhando (a pasta pai do
diretório atual), ou na pasta que você indicar. O esqueleto recusa pasta não vazia.

## Atualizar e desinstalar

Atualizar (depois abra uma nova sessão):

```
claude plugin marketplace update skill-forge
claude plugin update skill-forge@skill-forge
```

Desinstalar:

```
claude plugin uninstall skill-forge@skill-forge
claude plugin marketplace remove skill-forge
```

## Limites

- A qualidade depende do vídeo: um vídeo sem procedimento claro gera uma skill rasa. O Claude avisa.
- Vídeos privados, só para membros e com restrição de idade não são suportados (igual ao `skill-video-notes`).
- Publica em `lukeware-hub` e precisa de direitos lá.
- Nada é publicado sem o seu sim no chat.

## Problemas comuns

- **"skill-video-notes não instalado"**: rode os comandos de instalação acima e abra uma nova sessão.
- **`gh auth status` falha**: rode `gh auth login`.
- **"exists and is not empty"**: escolha outra pasta, ou peça ao Claude para usar `--force` depois que você confirmar.
- **`claude plugin validate` mostra uma linha de info sobre marketplace e manifesto de plugin no mesmo repo**: é esperado, não é problema.
- **`gh repo create` diz que o repo existe**: escolha outro nome `skill-<conceito>`.

## Desenvolver e testar

```bash
pip install pytest
python -m pytest -q
python skills/skill-forge/scripts/check_skill.py .
claude plugin validate .
```

Os testes cobrem o esqueleto (cada `--type`, `source.json`, caminho feliz, nome de repo inválido, pasta existente) o `add_source.py`, o `find_skill.py`, o `migrate.py` e cada verificação do `check_skill.py`,
que também passa neste repo.

## Licença

[MIT](LICENSE)
