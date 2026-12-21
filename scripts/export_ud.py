"""
Training and development parts of the Universal Dependencies treebanks for the enSyntax model

Description:
    Downloads the training and development parts of UD_English-EWT (CC BY-SA 4.0) and
    UD_English-GUM of a pinned UD release and checks their SHA-256: the model is trained on EWT
    and on the genres of GUM with open texts (scripts/train.py takes them by the document; the
    annotations of GUM are CC BY 4.0), EWT dev chooses the training point, and GUM dev is a
    control. Downloaded files with the right checksum are not downloaded again; the description of
    the sources is written next to them (sources.json)

Example:
    uv run python scripts/export_ud.py target/ud
"""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

RELEASE = "r2.19"
LICENSES = {"UD_English-EWT": "CC BY-SA 4.0", "UD_English-GUM": "CC BY 4.0, open genres"}
# Treebank, commit of the release and files with SHA-256
SOURCES = {
    "UD_English-EWT": (
        "6b021622f3ab7902730f313fa5955a8b8cdd52b8",
        {
            "en_ewt-ud-train.conllu": "fa6b2c9fc048273ee52f9609bcdc5880df366b6b72847e01a353259ea78c2a37",
            "en_ewt-ud-dev.conllu": "ebd876f58675824910a380e1c28145739856a0d595fc44851d577d0e7047f356",
        },
    ),
    "UD_English-GUM": (
        "e92f501b037ebd38387d7479b99aa2a0c45b779e",
        {
            "en_gum-ud-train.conllu": "4672bc446b6f516877b023384d2e33952bb012aca052506b197c92ddba67b78e",
            "en_gum-ud-dev.conllu": "ed955aa38fe62d3c2670701ef92dd577608a9a10c5ee452e6990dc3d1fe3c7ce",
        },
    ),
}


def sha256(path: Path) -> str:
    """
    SHA-256 of a file

    Arguments:
        path (Path): File

    Returns:
        str: Checksum in hexadecimal
    """
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, path: Path, digest: str) -> None:
    """
    Download of a file with its SHA-256 checked; a file with the right checksum is not downloaded again

    Arguments:
        url (str): Address
        path (Path): Where to write
        digest (str): Expected SHA-256

    Raises:
        SystemExit: If the checksum of the downloaded file does not match
    """
    if path.exists() and sha256(path) == digest:
        return
    partial = path.with_suffix(path.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as file:
        while chunk := response.read(1 << 20):
            file.write(chunk)
    if sha256(partial) != digest:
        partial.unlink()
        raise SystemExit(f"SHA-256 does not match: {url}")
    partial.replace(path)


def export(output: Path) -> None:
    """
    Download of the parts of the treebanks and the description of the sources into a directory

    Arguments:
        output (Path): Directory of the export
    """
    output.mkdir(parents=True, exist_ok=True)
    for treebank, (commit, files) in SOURCES.items():
        for name, digest in files.items():
            url = f"https://raw.githubusercontent.com/UniversalDependencies/{treebank}/{commit}/{name}"
            download(url, output / name, digest)
    sources = {
        "release": RELEASE,
        "licenses": LICENSES,
        "treebanks": {treebank: commit for treebank, (commit, _) in SOURCES.items()},
        "files": {name: digest for _, files in SOURCES.values() for name, digest in files.items()},
    }
    (output / "sources.json").write_text(
        json.dumps(sources, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").strip().splitlines()[0])
    parser.add_argument("output", type=Path, help="directory of the export")
    export(parser.parse_args().output)


if __name__ == "__main__":
    main()
