---
title: Sobre o HGBits Design Kit
description: Conheça o HGBits Design Kit, seus recursos e limitações.
---


O **HGBits Design Kit** é uma ferramenta para inspecionar a identidade visual de páginas e reaproveitar seus elementos em outros projetos.

A ideia é simples: importe uma página ou seus arquivos de estilo, identifique os padrões visuais e exporte os dados encontrados.

## O que a ferramenta analisa

- **Paleta de cores:** valores de cor encontrados nas declarações CSS.
- **Tipografia:** famílias tipográficas declaradas em font-family.
- **Medidas:** dimensões e espaçamentos expressos em unidades CSS comuns.
- **Variáveis CSS:** propriedades personalizadas declaradas no código.
- **Seletores:** seletores CSS e classes encontradas no HTML.

## Como usar

### Importar por endereço

Informe uma URL HTTP ou HTTPS. O navegador tenta carregar o HTML e as folhas de estilo vinculadas.

A leitura depende das permissões CORS do servidor de origem. Se o site bloquear a requisição, a importação por URL não poderá acessar seus arquivos.

### Importar arquivos

Selecione um ou mais arquivos HTML e CSS. Em páginas HTML, os blocos de estilo também são considerados.

### Colar CSS ou HTML

Cole diretamente o conteúdo na área de texto. A ferramenta identifica se o material contém HTML ou se é uma folha CSS.

## Exportação

- **JSON:** dados estruturados da análise, incluindo edições manuais.
- **CSS:** variáveis e cores editadas, prontos para reaproveitamento.
- **SVG:** uma prancha simples com as cores encontradas.
- **HTML:** relatório legível com os principais resultados.

## Limitações

O Design Kit faz uma extração textual do código disponível. Ele não reproduz uma renderização completa do navegador e não consegue garantir que todos os estilos dinâmicos sejam identificados.

- Sites que dependem de autenticação ou conteúdo carregado por JavaScript podem não fornecer todo o material.
- Requisições externas podem ser bloqueadas por CORS.
- Regras CSS complexas, valores calculados e estilos gerados em tempo de execução podem não aparecer na análise.
- Seletores identificados são candidatos encontrados no código, não uma classificação semântica de componentes.

Revise os dados antes de utilizá-los em um projeto. Extração automática é uma ferramenta de apoio, não um oráculo de design.

## Código-fonte

O projeto é desenvolvido e mantido pela **HGBits**. O código-fonte está disponível no [GitHub](https://github.com/HGBits/Design-Kit).
