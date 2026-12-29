"""Detecta mudanças no guia que precisam de revisão conjunta com a skill."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess


RAIZ = Path(__file__).resolve().parents[1]
CAMINHOS = ["AGENTS.md", "docs", "modelos", "schemas", "src", "tools", "pyproject.toml"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registrar", action="store_true", help="Registrar o índice já revisado")
    args = parser.parse_args()
    novos = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard", "--", *CAMINHOS], cwd=RAIZ)
    if novos or subprocess.run(["git", "diff", "--quiet", "--", *CAMINHOS], cwd=RAIZ).returncode:
        parser.error("Confira as mudanças fora do índice antes de continuar.")
    dados = subprocess.check_output(["git", "ls-files", "--stage", "-z", "--", *CAMINHOS], cwd=RAIZ)
    assinatura = sha256(dados).hexdigest()
    arquivo = RAIZ / "sincronia.sha256"
    if args.registrar:
        arquivo.write_text(assinatura + "\n", encoding="ascii")
    elif not arquivo.exists() or arquivo.read_text(encoding="ascii").strip() != assinatura:
        parser.error("Guia alterado. Siga a seção Sincronização com a skill em AGENTS.md.")
    print("Guia conferido", assinatura)


if __name__ == "__main__":
    main()
