# HGBits Design Kit

Ferramenta web para extrair propriedades visuais de HTML/CSS e selecionar componentes para exportação. Também pode ser iniciada diretamente no diretório de um site local.

## Instalação

Na raiz deste repositório:

```bash
python -m pip install .
```

A instalação cria o comando `design-kit` e permite executá-lo a partir de qualquer diretório.

## Uso

Entre no diretório do site que deseja analisar:

```bash
cd /caminho/do/site
design-kit .
```

Ou passe o caminho de outro projeto:

```bash
design-kit ~/Projetos/meu-site
```

Também é possível usar o módulo Python:

```bash
python -m design_kit .
```

O navegador abre o Design Kit e importa automaticamente o `index.html` do diretório. Se não houver `index.html`, será usado o primeiro arquivo HTML encontrado. As folhas CSS locais ligadas por `<link rel="stylesheet">` e os blocos `<style>` são incluídos na análise.

## Opções

```bash
design-kit --help
design-kit . --port 9000
design-kit . --no-browser
```

Requer Python 3.10 ou superior. Não há dependências Python externas em tempo de execução. O servidor escuta somente em `127.0.0.1` e encerra com `Ctrl+C`. O conteúdo do site não é enviado para serviços externos. Scripts e handlers inline do HTML analisado continuam bloqueados pela pré-visualização isolada já existente no Design Kit.

## Desinstalação

```bash
python -m pip uninstall hgbits-design-kit
```

## Limitações atuais

- A importação automática usa um HTML principal e as folhas CSS locais diretamente ligadas a ele.
- CSS carregado dinamicamente por JavaScript, rotas de aplicações SPA e conteúdo que só aparece após execução de scripts não é extraído.
- Recursos com caminhos absolutos e URLs externas podem exigir ajustes; recursos locais relativos são servidos pelo servidor temporário.
