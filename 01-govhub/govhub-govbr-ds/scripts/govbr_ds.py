#!/usr/bin/env python3
"""Consulta a API e gera wrappers React do GovBR-DS. Só usa a biblioteca padrão.

  govbr_ds.py listar                              componentes disponíveis
  govbr_ds.py api br-button [br-input ...]        props, eventos e slots
  govbr_ds.py gerar BrButton BrInput --destino frontend/src/components/govbr
  govbr_ds.py atualizar-catalogo --versao 2.7.0   refaz references/catalogo.json (usa a rede)
"""
import argparse
import json
import pathlib
import re
import sys
import urllib.request

CATALOGO = pathlib.Path(__file__).resolve().parent.parent / "references/catalogo.json"
CEM = "https://cdn.jsdelivr.net/npm/@govbr-ds/webcomponents@{v}/cem/custom-elements.json"

# Controles que emitem `change` no host. O React 18 não entrega onChange em custom
# elements, então o wrapper registra o listener por conta própria.
COM_CHANGE = {
    "br-checkbox", "br-checkbox-group", "br-datetime-picker", "br-input", "br-radio",
    "br-radio-group", "br-select", "br-slider", "br-switch", "br-tag", "br-textarea", "br-upload",
}


def carregar():
    return json.loads(CATALOGO.read_text(encoding="utf-8"))


def normalizar(nome):
    """Aceita br-button, BrButton ou button."""
    if re.match(r"Br[A-Z]", nome):
        nome = re.sub(r"(?<!^)(?=[A-Z])", "-", nome)
    nome = nome.lower()
    return nome if nome.startswith("br-") else f"br-{nome}"


def pascal(tag):
    return "".join(p.capitalize() for p in tag.split("-"))


def prop_evento(nome):
    return "on" + nome[0].upper() + nome[1:]


def achar(cat, nomes):
    tags = [normalizar(n) for n in nomes]
    faltando = [t for t in tags if t not in cat["componentes"]]
    if faltando:
        sys.exit(f"Não existe na versão {cat['versao']}: {', '.join(faltando)}. Rode `listar`.")
    return list(dict.fromkeys(tags))


def listar(_):
    cat = carregar()
    print(f"@govbr-ds/webcomponents {cat['versao']}")
    for tag, c in sorted(cat["componentes"].items()):
        print(f"{tag:28} {c['resumo'][:110]}")


def api(args):
    cat = carregar()
    for tag in achar(cat, args.nomes):
        c = cat["componentes"][tag]
        print(f"\n# {pascal(tag)} <{tag}>\n\n{c['descricao']}\n\n## Props")
        for p in c["props"]:
            padrao = f" = {p['padrao']}" if p.get("padrao") else ""
            print(f"- {p['nome']}: {p['tipo']}{padrao}. {p['descricao']}")
        print("\n## Eventos")
        for e in c["eventos"]:
            print(f"- {prop_evento(e['nome'])} (e.detail: {e['tipo']}). {e['descricao']}")
        if tag in COM_CHANGE:
            print("- onChange (wrapper gerado). Leia o estado em e.currentTarget.")
        print("\n## Slots")
        for s in c["slots"]:
            print(f"- {s['nome']}: {s['descricao']}")
        if c["obsoletos"]:
            print(f"\nObsoletos, não use: {', '.join(c['obsoletos'])}")


MODELO = '''"use client";
// Gerado pela skill govhub-govbr-ds (@govbr-ds/webcomponents {versao}). Não edite à mão.
import * as React from "react";
import {{ createComponent, type StencilReactComponent }} from "@stencil/react-output-target/runtime";
import type {{ Components }} from "@govbr-ds/webcomponents";
import type {{ {nome}Events }} from "@govbr-ds/webcomponents-react";
import {{ {nome} as Elemento, defineCustomElement }} from "@govbr-ds/webcomponents/dist/components/{tag}.js";

export const {nome}: StencilReactComponent<HTML{nome}Element, {nome}Events, Components.{nome}> =
  createComponent<HTML{nome}Element, {nome}Events, Components.{nome}>({{
    tagName: "{tag}",
    elementClass: Elemento as any,
    react: React as any,
    events: {{{eventos}}} as any,
    defineCustomElement,
  }});
'''


def gerar(args):
    cat = carregar()
    destino = pathlib.Path(args.destino)
    destino.mkdir(parents=True, exist_ok=True)
    for tag in achar(cat, args.nomes):
        eventos = {prop_evento(e): e for e in cat["componentes"][tag]["todos_eventos"]}
        if tag in COM_CHANGE:
            eventos["onChange"] = "change"
        corpo = ", ".join(f'{k}: "{v}"' for k, v in eventos.items())
        arquivo = destino / f"{tag}.tsx"
        arquivo.write_text(
            MODELO.format(versao=cat["versao"], nome=pascal(tag), tag=tag,
                          eventos=f" {corpo} " if corpo else ""),
            encoding="utf-8",
        )
        print(arquivo)


def limpar(texto):
    return re.sub(r"\s+", " ", texto or "").strip()


def atualizar(args):
    with urllib.request.urlopen(CEM.format(v=args.versao)) as r:
        cem = json.load(r)
    componentes = {}
    for modulo in cem["modules"]:
        for d in modulo.get("declarations", []):
            tag = d.get("tagName")
            if not tag:
                continue
            obsoletos, props, eventos = [], [], []

            def velho(x):
                return bool(x.get("deprecated")) or "depreciad" in (x.get("description") or "").lower()[:200]

            for a in d.get("attributes", []):
                nome = a.get("fieldName") or a["name"]
                if velho(a):
                    obsoletos.append(nome)
                    continue
                tipo = (a.get("parsedType") or a.get("type") or {}).get("text", "")
                props.append({"nome": nome, "tipo": tipo, "padrao": a.get("default"),
                              "descricao": limpar(a.get("description"))})
            vistos = list(dict.fromkeys(e["name"] for e in d.get("events", []) if e.get("name")))
            for e in d.get("events", []):
                if not e.get("name") or any(x["nome"] == e["name"] for x in eventos):
                    continue
                if velho(e):
                    obsoletos.append(prop_evento(e["name"]))
                    continue
                eventos.append({"nome": e["name"], "tipo": re.sub(r"^EventEmitter<([\s\S]*)>$", r"\1", (e.get("type") or {}).get("text", "")),
                                "descricao": limpar(e.get("description"))})
            descricao = (d.get("description") or "").strip()
            componentes[tag] = {
                "resumo": limpar(descricao.split("\n\n")[0]).replace("`", ""),
                "descricao": descricao, "props": props, "eventos": eventos, "todos_eventos": vistos,
                "slots": [{"nome": s.get("name") or "default", "descricao": limpar(s.get("description"))}
                          for s in d.get("slots", [])],
                "obsoletos": obsoletos,
            }
    CATALOGO.write_text(json.dumps({"versao": args.versao, "componentes": componentes},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(componentes)} componentes em {CATALOGO}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(required=True)
    sub.add_parser("listar").set_defaults(f=listar)
    a = sub.add_parser("api")
    a.add_argument("nomes", nargs="+")
    a.set_defaults(f=api)
    g = sub.add_parser("gerar")
    g.add_argument("nomes", nargs="+")
    g.add_argument("--destino", required=True)
    g.set_defaults(f=gerar)
    u = sub.add_parser("atualizar-catalogo")
    u.add_argument("--versao", required=True)
    u.set_defaults(f=atualizar)
    args = p.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
