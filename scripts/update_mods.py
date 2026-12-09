"""Atualiza a lista de mods do README com os mods publicados pela equipe no Thunderstore.

Roda sozinho pelo GitHub Actions (.github/workflows/update-mods.yml).
So troca o trecho entre os marcadores MODS:START e MODS:END do README.md.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

TEAM = "Northlight"
COMMUNITY = "valheim"
LISTING_URL = f"https://thunderstore.io/api/cyberstorm/listing/{COMMUNITY}/{TEAM}/"
PACKAGE_URL = "https://thunderstore.io/api/experimental/package/{team}/{name}/"
README = Path(__file__).resolve().parent.parent / "README.md"
START = "<!-- MODS:START -->"
END = "<!-- MODS:END -->"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "northlight-mods-readme-updater"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def list_packages():
    """Todos os pacotes da equipe (a listagem vem em paginas)."""
    url, packages = LISTING_URL, []
    while url:
        data = get_json(url)
        packages.extend(data.get("results", []))
        url = data.get("next")
    return packages


def cell(text):
    """Texto seguro para uma celula de tabela Markdown."""
    return " ".join(str(text or "").split()).replace("|", "\\|")


def build_table(packages):
    rows = []
    for p in packages:
        name = p["name"]
        version = ""
        try:
            version = get_json(PACKAGE_URL.format(team=TEAM, name=name))["latest"]["version_number"]
        except Exception as ex:  # versao e so um extra: segue sem ela
            print(f"aviso: versao de {name} indisponivel: {ex}", file=sys.stderr)
        link = f"https://thunderstore.io/c/{COMMUNITY}/p/{TEAM}/{name}/"
        updated = (p.get("last_updated") or "")[:10]
        rows.append((p.get("last_updated") or "", f"| [{cell(name)}]({link}) | {cell(version)} | "
                     f"{cell(p.get('description'))} | {p.get('download_count', 0)} | {updated} |"))
    rows.sort(reverse=True)  # mais recente primeiro
    header = ["| Mod | Versão | Descrição | Downloads | Atualizado |", "|---|---|---|---|---|"]
    if not rows:
        return "Nenhum mod publicado ainda."
    return "\n".join(header + [r for _, r in rows])


def main():
    try:
        packages = list_packages()
    except Exception as ex:
        print(f"Thunderstore indisponivel, README mantido: {ex}", file=sys.stderr)
        return 0

    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print("Marcadores MODS:START/END nao encontrados no README.", file=sys.stderr)
        return 1

    block = f"{START}\n{build_table(packages)}\n{END}"
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    if new != text:
        README.write_text(new, encoding="utf-8")
        print(f"README atualizado: {len(packages)} mods.")
    else:
        print("Nada mudou.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
