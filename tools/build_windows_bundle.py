"""Monta o runtime offline com o Python embarcado oficial já baixado.

Uso: python tools/build_windows_bundle.py CAMINHO_DOS_DOWNLOADS
Precisa de python-3.12.10-embed-amd64.zip nessa pasta.
Não usa pip, não modifica o Python instalado e não faz downloads.
"""
import hashlib
import json
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parent.parent
SOURCES = (
    {
        "filename": "python-3.12.10-embed-amd64.zip",
        "sha256": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
        "url": "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip",
        "source_code": "https://www.python.org/ftp/python/3.12.10/Python-3.12.10.tgz",
    },
)


def build(downloads):
    inputs = [Path(downloads) / source["filename"] for source in SOURCES]
    # Valide todos os arquivos antes de escrever o runtime.
    for path, source in zip(inputs, SOURCES):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != source["sha256"]:
            raise ValueError(f"O arquivo não corresponde ao original: {path.name}")
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() is not None:
                raise ValueError(f"ZIP corrompido: {path.name}")
    destination = ROOT / "runtime" / "win64"
    destination.mkdir(parents=True, exist_ok=True)
    for path in inputs:
        with zipfile.ZipFile(path) as archive:
            archive.extractall(destination)
    # Caminhos relativos ao próprio executável; ignora instalações do sistema.
    (destination / "python312._pth").write_bytes(
        b"python312.zip\r\n.\r\n..\\..\r\n"
    )
    (destination / "ORIGENS.json").write_text(
        json.dumps({"platform": "Windows x86-64", "sources": SOURCES},
                   ensure_ascii=False, indent=2), encoding="utf-8"
    )
    launcher = ROOT / "INICIAR_WINDOWS.bat"
    contents = launcher.read_text(encoding="utf-8")
    launcher.write_bytes(contents.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))
    print(f"Runtime pronto: {destination}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python tools/build_windows_bundle.py PASTA_DOS_DOWNLOADS")
    build(sys.argv[1])
