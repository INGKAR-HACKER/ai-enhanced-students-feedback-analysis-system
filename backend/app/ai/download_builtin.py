"""Build-time download of pinned, checksum-verified public model artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request


def download(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(Path(__file__).with_name("builtin_manifest.json").read_text())
    for name, artifact in manifest.items():
        target = directory / name
        if target.is_file():
            with target.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == artifact["sha256"]:
                    continue
        temporary = target.with_suffix(target.suffix + ".part")
        try:
            urllib.request.urlretrieve(artifact["url"], temporary)
            with temporary.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != artifact["sha256"]:
                    raise RuntimeError("Model artifact checksum mismatch: " + name)
            temporary.replace(target)
            print("Verified model artifact: " + name, flush=True)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory")
    download(parser.parse_args().directory)
