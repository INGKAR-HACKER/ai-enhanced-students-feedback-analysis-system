"""Build-time download of pinned, checksum-verified public model artifacts."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import shutil
import tarfile
import tempfile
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


def download_runtime(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    artifacts = json.loads(Path(__file__).with_name("builtin_runtime.json").read_text())
    artifact = artifacts[platform.machine()]
    with tempfile.TemporaryDirectory() as scratch:
        archive = Path(scratch) / "runtime.tar.gz"
        urllib.request.urlretrieve(artifact["url"], archive)
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != artifact["sha256"]:
                raise RuntimeError("Inference runtime checksum mismatch")
        with tarfile.open(archive) as files:
            files.extractall(Path(scratch) / "unpacked", filter="data")
        executable = next((Path(scratch) / "unpacked").rglob("llama-server"))
        for file in executable.parent.iterdir():
            if file.name == "llama-server" or ".so" in file.name:
                shutil.move(str(file), str(directory / file.name))
    print("Verified official CPU inference runtime", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory")
    parser.add_argument("--runtime-directory")
    args = parser.parse_args()
    download(args.directory)
    if args.runtime_directory:
        download_runtime(args.runtime_directory)
