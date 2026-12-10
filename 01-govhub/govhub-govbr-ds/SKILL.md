---
name: govhub-govbr-ds
description: >-
  Aplica os componentes do Design System do gov.br (GovBR-DS, Padrão Digital de
  Governo) em frontend Next.js/React, em especial no govhub-plataform (o portal
  de dados do GovHub). Use sempre que pedirem para usar, aplicar ou migrar para
  o design system do governo: instalar @govbr-ds, trocar botão, input, tabela,
  filtro, cabeçalho ou rodapé por componentes br-*, criar tela nova "no padrão
  gov.br" ou consultar props de um componente. Dispara com: "design system do
  govbr", "padrão digital de governo", "componentes do gov.br", "web components
  do Serpro", "deixa o portal com cara de gov.br", "br-button", "BrInput",
  "govbr-ds", e também quando um componente br-* não renderiza, não dispara
  evento ou bagunça o Tailwind. Para a marca própria do GovHub (roxo, navy,
  Reddit Sans) use govhub-visual-identity.
---

# GovBR-DS no Next.js

Fontes oficiais: [Web Components](https://webcomponent-ds.estaleiro.serpro.gov.br)
e [diretrizes de design](https://www.gov.br/ds/home). Tudo aqui foi verificado
com `@govbr-ds/webcomponents` 2.7.0 no govhub-plataform (Next 14.2 App Router,
React 18.3, Tailwind 3.4). Se o `package.json` mostrar outra coisa, confira as
armadilhas antes de confiar nelas.

O caminho que a documentação oficial sugere (importar do wrapper React e
carregar `core.min.css`) compila, mas causa três problemas neste projeto.
Por isso a skill usa wrappers gerados, um arquivo por componente:

| Caminho oficial | O que acontece aqui | O que fazer |
| --- | --- | --- |
| `import { BrButton } from "@govbr-ds/webcomponents-react"` | O pacote inteiro entra na página: 98 kB viram 424 kB com um só botão | Importar de `@/components/govbr/br-button`, gerado pelo script |
| `onChange` em checkbox, switch, select, radio | Não dispara: o React 18 ignora `onChange` em custom element | O wrapper gerado já registra o listener |
| `core.min.css` global | Redefine `.px-4`, `.mt-3` etc. com `!important` e muda o espaçamento de todo o Tailwind | Importar só `core-tokens.min.css` |

## Fluxo

1. **Situe-se.** Leia `frontend/package.json` e veja se `src/components/govbr/`
   existe. Se não, faça a [preparação](#preparação-uma-vez-por-projeto).
2. **Escolha os componentes** na tabela de
   [references/receitas.md](references/receitas.md), que mapeia cada parte do
   portal para o componente certo e diz o que deixar em HTML.
3. **Consulte a API antes de escrever JSX.** Os nomes mudaram entre versões e
   há muitos apelidos obsoletos, então props de memória costumam estar erradas:
   ```bash
   python3 <skill>/scripts/govbr_ds.py api br-select br-tag
   ```
   `listar` mostra todos. Prefira a variante que "tem precedência" (`loading`,
   não `isLoading`).
4. **Gere os wrappers** que faltam:
   ```bash
   python3 <skill>/scripts/govbr_ds.py gerar BrButton BrInput --destino frontend/src/components/govbr
   ```
   Não os edite à mão: são regerados quando a versão muda.
5. **Migre um componente do portal por vez**, mantendo as props públicas dele
   (`<FilterSidebar active onToggle… />` continua igual). Assim as páginas não
   mudam e cada passo pode ser revisado.
6. **Verifique**, conforme a [seção abaixo](#verificação).

## Preparação (uma vez por projeto)

Dependências, com versão exata, porque o wrapper exige a mesma versão do núcleo:

```bash
npm install --save-exact @govbr-ds/core@3.7.0 @govbr-ds/webcomponents@2.7.0 @govbr-ds/webcomponents-react@2.7.0 @stencil/react-output-target@1.6.2 @floating-ui/dom date-fns@4 iconify-icon@3
```

`webcomponents-react` fica só pelos tipos; nada dele vai para o navegador. Sem
Node na máquina, rode pelo Docker a partir de `frontend/`:

```bash
docker run --rm -v "$PWD":/app -w /app node:20-slim npm install --save-exact ...
```

Em `src/app/layout.tsx`, antes de `./globals.css`:

```tsx
import "@govbr-ds/core/dist/core-tokens.min.css";
import "./globals.css";
```

Em `tailwind.config.ts`, aponte `brand` para os tokens. As telas que ainda não
migraram já ficam na paleta do DS, e o formato `rgba(..., <alpha-value>)` mantém
`bg-brand/10` funcionando:

```ts
colors: {
  brand: {
    DEFAULT: "rgba(var(--interactive-rgb), <alpha-value>)",
    dark: "var(--color-primary-darken-01)",
    light: "var(--color-primary-pastel-02)",
  },
},
fontFamily: { sans: ["var(--font-family-base)"] },
```

A fonte do DS é a Rawline e o pacote não traz o arquivo. Sem ela, o texto cai em
Raleway ou sans-serif. Para carregar, use `next/font/local` com os arquivos no
repositório, em vez de um CDN externo.

Por fim, crie `NavegacaoGovbr` ([receita](references/receitas.md#navegação)) e
monte-a no layout.

## Armadilhas

- **Componente só em arquivo com `"use client"`.** Uma página de servidor pode
  importar um componente seu que seja cliente.
- **O HTML do servidor sai vazio.** A tag `<br-header>` chega sem atributos; o
  que é passado por prop (`caption`, `label`) só aparece com JavaScript. Títulos
  e textos importantes para busca ficam em HTML comum ou em slot. Não use
  `@govbr-ds/webcomponents-react/ssr`: depende do React 19.
- **Links recarregam a página** por padrão. Em navegação interna, use
  `navigationMode="event"` no componente, com `NavegacaoGovbr` no layout.
  `next/link` continua válido para cartões e listas.
- **Slots são atributos do filho**: `<div slot="header">`. Um componente React
  seu dentro do slot precisa repassar `slot` ao elemento raiz.
- **`className` só alcança a caixa externa.** Classes do Tailwind servem para
  margem, largura e `flex`; o interior está no Shadow DOM. Para mudar o interior,
  use props (`density`, `emphasis`) ou `::part()`.
- **Vários componentes são inline.** Checkboxes em lista ficam lado a lado sem
  `className="block"`.
- **Ícones:** passe o `<svg>` como filho de `BrIcon`. A prop `iconName` está
  obsoleta e busca o desenho em `api.iconify.design`, um serviço externo.
- **Array em prop precisa ser estável.** `options={[...]}` escrito no JSX cria uma
  lista nova a cada renderização, e o `BrSelect` perde a escolha sem erro nenhum.
- **Valor do campo:** `e.currentTarget.value`, `.checked` ou `.files`.
  `e.detail` só existe em eventos `onBr…`. Um `name` no campo já o inclui no
  `FormData`.
- **`ariaLabel` é obrigatório** em alguns tipos, como `BrPagination`. Preencha de
  verdade, em português.

## Regras de uso

- Um botão `emphasis="primary"` por área da tela; o resto `secondary` ou
  `tertiary`. Botão executa ação, link leva a outra página.
- Todo campo tem `label` visível. `placeholder` não substitui.
- Erro traz texto (`BrMessage`), não só cor.
- Cores por token (`var(--interactive)`, `var(--color-secondary-07)`), nunca hex
  copiado.
- **Logotipo gov.br e "Entrar com gov.br" são marcas do governo federal.** Não os
  inclua por conta própria: pergunte se o portal tem autorização. Usar os
  componentes não exige isso.
- O DS e a identidade do GovHub são sistemas visuais diferentes. Se pedirem os
  dois na mesma tela, pergunte qual prevalece.

## Verificação

Não dê a tarefa por pronta só porque o código parece certo. Vários erros daqui
são silenciosos.

1. `npm run build` passa, incluindo os tipos.
2. Nenhuma importação do pacote inteiro em código de tela (sem resultado = ok):
   ```bash
   grep -rnE 'from "@govbr-ds/webcomponents-react' frontend/src | grep -v 'import type'
   ```
3. No navegador, **interaja**: digite, marque, envie, pagine, clique nos links. O
   console deve ficar limpo, e link interno não deve recarregar a página.
4. Teclado (Tab, Enter, Espaço, Esc), largura de 320 px e zoom de 200%.

## Atualizar a versão do DS

```bash
python3 <skill>/scripts/govbr_ds.py atualizar-catalogo --versao X.Y.Z
```

Depois, altere as versões na preparação, regere os wrappers e refaça a
verificação. `references/catalogo.json` é grande: consulte-o pelo script.
Guias e exemplos oficiais estão em Markdown: o índice é
`https://webcomponent-ds.estaleiro.serpro.gov.br/llms.txt`, e cada página abre
com `.md` (`/docs/components/button.md`). Alguns guias descrevem a próxima
versão; se divergirem do catálogo, vale o catálogo.
