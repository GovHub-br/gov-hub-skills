# Receitas para o govhub-plataform

- [O que vira o quê](#o-que-vira-o-quê)
- [Navegação](#navegação)
- [Cabeçalho e busca](#cabeçalho-e-busca)
- [Rodapé](#rodapé)
- [Filtros](#filtros)
- [Seleção, paginação e mensagens](#seleção-paginação-e-mensagens)
- [Tabelas](#tabelas)

## O que vira o quê

Caminhos a partir de `frontend/src/`.

| No portal | Componente | Observação |
| --- | --- | --- |
| `components/AppBar.tsx` | `BrHeader` + `BrInput` + `BrButton` | Busca dentro de `<Suspense>`, por causa do `useSearchParams` |
| `app/layout.tsx`, rodapé | `BrFooter` + `BrFooterLegal` | |
| `components/FilterSidebar.tsx`, `CheckRow` | `BrCheckbox` | Hoje é um botão desenhado; o componente já traz a acessibilidade |
| `components/Badge.tsx` | `BrTag` | Bronze, prata e ouro não são cores do DS: mantenha o nome no texto |
| `components/DownloadsSection.tsx` | `BrButton`, `BrInput`, `BrTag`, `BrLoading` | `loading` no botão enquanto envia |
| `components/CopyButton.tsx` | `BrButton emphasis="tertiary"` | |
| `components/TableHeader.tsx`, "← catálogo" | `BrBreadcrumb` | |
| `components/ColumnDictionary.tsx`, `SamplePreview.tsx` | `BrTable`, ou a `<table>` atual | Veja [Tabelas](#tabelas) |
| `components/DatasetCard.tsx` | `BrCard` ou o cartão atual | O cartão inteiro é um link: mantenha `next/link` |
| "Carregando…" | `BrLoading` | |
| Erro da API | `BrMessage state="danger"` | |
| `components/LineageGraph.tsx`, `QueryExample.tsx` | Nenhum | O DS não tem equivalente; use só os tokens de cor |

## Navegação

`src/components/govbr/NavegacaoGovbr.tsx`, montado uma vez dentro do `<body>`:

```tsx
"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

// Componentes com navigationMode="event" emitem brNavigate (cancelável).
export function NavegacaoGovbr() {
  const router = useRouter();

  useEffect(() => {
    const aoNavegar = (evento: Event) => {
      const href = (evento as CustomEvent<{ href?: string }>).detail?.href;
      if (!href?.startsWith("/") || href.startsWith("//")) return;
      evento.preventDefault();
      router.push(href);
    };
    document.addEventListener("brNavigate", aoNavegar);
    return () => document.removeEventListener("brNavigate", aoNavegar);
  }, [router]);

  return null;
}
```

Destino externo segue a navegação normal do navegador.

## Cabeçalho e busca

```tsx
<BrHeader
  caption="GovHub"
  captionUrl="/"
  subcaption="Catálogo de Dados"
  navigationMode="event"
  className="block min-h-24"
>
  <span slot="menu-trigger" hidden />
</BrHeader>
```

`min-h-24` reserva o espaço enquanto o componente carrega. O `<span>` esconde o
botão de menu, que aparece por padrão mesmo sem menu. Se houver um `BrMenu`,
tire o `<span>` e use `onBrMenuToggle`.

```tsx
<form
  className="flex items-end gap-2"
  onSubmit={(e) => {
    e.preventDefault();
    router.push(`/search?q=${encodeURIComponent(q)}`);
  }}
>
  <BrInput
    className="flex-1"
    label="Pesquisar dados"
    name="q"
    type="search"
    value={q}
    onInput={(e) => setQ(String(e.currentTarget.value ?? ""))}
  />
  <BrButton emphasis="primary" type="submit">Buscar</BrButton>
</form>
```

Enter no campo e clique no botão enviam o formulário.

## Rodapé

Tem fundo escuro e ocupa a largura toda: deixe fora do `<main className="max-w-6xl">`.

```tsx
<BrFooter>
  <BrFooterLegal slot="legal">© 2026 GovHub · Catálogo de Dados Públicos</BrFooterLegal>
</BrFooter>
```

`layout.tsx` é componente de servidor. O import funciona porque o wrapper gerado
tem `"use client"`.

## Filtros

Trocar o miolo de `CheckRow` basta; quem usa `FilterSidebar` não muda:

```tsx
<BrCheckbox
  className="block"
  label={count != null ? `${label} (${count})` : label}
  checked={checked}
  onChange={onClick}
/>
```

## Seleção, paginação e mensagens

A lista de `options` precisa ser estável: constante fora do componente, ou
`useMemo` se vier da API. Um array novo a cada renderização apaga a escolha.

```tsx
const FORMATOS = [{ label: "CSV", value: "csv" }, { label: "Parquet", value: "parquet" }];
```

```tsx
<BrSelect
  label="Formato"
  name="formato"
  options={FORMATOS}
  value={formato}
  onChange={(e) => setFormato(String(e.currentTarget.value))}
/>

<BrPagination
  ariaLabel="Paginação dos resultados"
  controlled
  totalPages={total}
  currentPage={pagina}
  onBrPaginationPageChange={(e) => setPagina(e.detail.page)}
/>

<BrMessage state="danger" messageTitle="Erro" message="Não foi possível conectar à API." />
```

## Tabelas

```tsx
<BrTable>
  <BrTableHeader slot="header">
    <BrTableRow>
      <BrTableHeaderCell>Nome</BrTableHeaderCell>
      <BrTableHeaderCell>Tipo</BrTableHeaderCell>
    </BrTableRow>
  </BrTableHeader>
  <BrTableBody slot="body">
    {columns.map((c) => (
      <BrTableRow key={c.name}>
        <BrTableCell>{c.name}</BrTableCell>
        <BrTableCell>{c.data_type ?? "—"}</BrTableCell>
      </BrTableRow>
    ))}
  </BrTableBody>
</BrTable>
```

`BrTable` é um dos componentes mais pesados e cada célula é um custom element.
Vale quando a tela usa ordenação, seleção, busca ou paginação da própria tabela.
Para só exibir, a `<table>` com Tailwind e os tokens do DS é mais leve e já vem
no HTML do servidor.
