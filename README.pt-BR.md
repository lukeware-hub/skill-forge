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

1. **Confere** se o `skill-video-notes` está instalado e o `gh` está logado. Se não, mostra os comandos de instalação e para.
2. **Lê cada vídeo** pelo `skill-video-notes` (nota em Markdown). Só oferece o `skill-video-offline` quando o vídeo depende do que aparece na tela.
3. **Extrai o conceito** (o que o agente aprende, o método em etapas neutras de tecnologia, verificações de qualidade, armadilhas) com palavras próprias, sem copiar a transcrição, e propõe o nome do repo `skill-<conceito>`, o nome da skill e a descrição. Você escolhe em uma pergunta de múltipla escolha.
4. **Cria o esqueleto** com `scripts/scaffold.py` e escreve o `SKILL.md` e os dois READMEs, com uma seção "Vídeo(s) de origem". `SKILL.md` e `README.md` ficam em inglês, `README.pt-BR.md` em português.
5. **Valida** com `scripts/check_skill.py`, `claude plugin validate .` e um teste de gatilho feito por um subagente separado (`templates/trigger-test.md`).
6. **Publica só depois do seu sim explícito**: commit, `gh repo create lukeware-hub/skill-<conceito> --public --source . --push` e `gh release create v0.1.0` (que cria a tag).
7. **Informa** a URL do repo, a URL da release e os comandos de instalação.

Toda skill gerada, e toda versão nova dela, termina com release e tag. Subir a versão atualiza `plugin.json`, `marketplace.json` e `CHANGELOG.md` juntos.

## Sem amarra de tecnologia

Uma skill gerada nunca fica presa a uma ferramenta, modelo, fornecedor ou app. Ela guarda o **conceito**: o que o agente aprende a fazer, o método em etapas, por que cada etapa existe, as verificações de qualidade e as armadilhas. Cada etapa diz a *capacidade* de que precisa (por exemplo "um gerador de texto para vídeo que aceita uma imagem inicial"). **Na hora de rodar**, a skill gerada lista essas capacidades, detecta o que você já tem, lê o `references/examples.md` e oferece esses caminhos concretos em múltipla escolha (a recomendada primeiro, com o motivo, exemplos desatualizados sinalizados) e **você decide**. Um caminho novo que funcione pode ser adicionado ao `examples.md` numa versão posterior. O que é concreto no vídeo de origem (ferramentas, configurações, código, comandos, padrões de prompt) e as alternativas conhecidas ficam só no `references/examples.md`, com data e sem compromisso; a seção do README "Exemplos vistos na fonte (podem estar desatualizados)" só aponta para ele. O `scripts/check_skill.py` garante isso: os nomes listados em `.skill-forge/tools.txt` não podem aparecer no `SKILL.md` fora de "Sources", e o `references/examples.md` precisa existir.

## Requisitos

| Ferramenta | Para quê | Obrigatória? |
| --- | --- | --- |
| [Claude Code](https://docs.claude.com/en/docs/claude-code) | roda o plugin | Sim |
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

Depois **abra uma nova sessão do Claude Code** (ou reinicie o app) para a skill carregar. Confira com
`claude plugin list`: deve aparecer `skill-forge@skill-forge`, status enabled.

## Como usar

| você pede | o que acontece |
| --- | --- |
| "cria uma skill a partir desse vídeo: https://www.youtube.com/watch?v=<id>" | um vídeo vira uma skill |
| "transforma esses vídeos em uma skill: https://www.youtube.com/watch?v=<id> https://www.youtube.com/watch?v=<id>" | dois vídeos alimentam uma skill |
| "faz uma skill desse vídeo e salva em `C:\work\skill-x`" | o repo é criado na pasta que você indicar |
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

Os testes cobrem o esqueleto (caminho feliz, nome de repo inválido, pasta existente) e cada verificação do `check_skill.py`,
que também passa neste repo.

## Licença

[MIT](LICENSE)
