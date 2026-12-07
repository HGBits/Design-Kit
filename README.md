# HGBits Design Kit

Ferramenta web para extrair propriedades visuais de HTML/CSS e selecionar componentes para exportação. Também pode ser iniciada diretamente no diretório de um site local.

## Instalação

O Design Kit usa Python 3.10 ou superior e não precisa ser instalado com `pip`.

Dê permissão de execução ao launcher e crie um link em `~/.local/bin`:

```bash
chmod +x /caminho/para/Design-Kit/bin/design-kit
mkdir -p ~/.local/bin
ln -s /caminho/para/Design-Kit/bin/design-kit ~/.local/bin/design-kit
```

Certifique-se de que `~/.local/bin` está no seu `PATH`. O link aponta para o repositório, portanto mantenha a pasta do Design Kit no mesmo lugar.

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

Também é possível executar o launcher diretamente, sem criar o link:

```bash
/caminho/para/Design-Kit/bin/design-kit .
```

Ao iniciar, o Design Kit faz um inventário recursivo do diretório informado. O scanner registra arquivos, diretórios, categorias, extensões, MIME types e tamanhos. O relatório também contabiliza itens ignorados e erros de leitura.

Para gerar o inventário em JSON sem iniciar o navegador:

```bash
design-kit . --scan-only
```

Para salvar o relatório e iniciar normalmente:

```bash
design-kit . --report design-kit-scan.json
```

O relatório também fica disponível durante a sessão local em `/__design_kit__/api/scan?token=...`; o token é gerado pelo servidor e protege o endpoint.

## Regras do scanner

- A raiz informada é a única raiz da análise; os caminhos do relatório são relativos a ela.
- A varredura é recursiva e determinística, sem depender de nomes de diretórios ou de um framework.
- Todos os arquivos regulares são inventariados, inclusive extensões desconhecidas.
- Arquivos são classificados por extensão e nomes de configuração conhecidos; a classificação não implica que seu conteúdo foi interpretado.
- Diretórios de dependências e caches comuns são ignorados por padrão: `.git`, `node_modules`, `bower_components`, ambientes virtuais Python e caches Python.
- Diretórios de saída de sites e builds, como `_site`, `dist`, `build`, `public` e `out`, **não** são excluídos.
- Links simbólicos são registrados, mas não percorridos. Isso evita ciclos, duplicação e leitura acidental fora da raiz.
- O scanner não executa scripts, comandos de build ou código do projeto e não modifica os arquivos analisados.
- Erros e itens ignorados são incluídos no relatório, em vez de desaparecerem silenciosamente.

## Importação visual atual

O inventário recursivo é independente da importação visual existente. Nesta etapa, a interface ainda importa um HTML principal e as folhas CSS locais diretamente ligadas a ele, além dos blocos `<style>`. O scanner ainda não constrói o grafo de dependências nem detecta componentes. Essas etapas serão desenvolvidas sobre o inventário.

## Opções

```bash
design-kit --help
design-kit . --port 9000
design-kit . --no-browser
```

Requer Python 3.10 ou superior. Não há dependências Python externas em tempo de execução. O servidor escuta somente em `127.0.0.1` e encerra com `Ctrl+C`. O conteúdo do site não é enviado para serviços externos.

## Desinstalação

Remova o link simbólico:

```bash
rm ~/.local/bin/design-kit
```

Isso não remove o repositório nem os arquivos do projeto.
