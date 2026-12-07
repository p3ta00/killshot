#!/usr/bin/env python3

from io import BytesIO
import hashlib
from pathlib import Path
import shutil
import subprocess
import tarfile
from urllib.request import urlopen
from zipfile import ZipFile

COMMIT = "288ceb46dbaf336ae3c3bdb410cb42374028e8e9"
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "build" / "sweetpotato-src"
PATCHES = ROOT / "patches" / "SweetPotato"


def download(url: str) -> bytes:
    with urlopen(url, timeout=60) as response:
        return response.read()


def prepare_source() -> None:
    if not SOURCE.is_dir():
        SOURCE.parent.mkdir(parents=True, exist_ok=True)
        archive = download(f"https://github.com/CCob/SweetPotato/archive/{COMMIT}.tar.gz")
        with tarfile.open(fileobj=BytesIO(archive), mode="r:gz") as bundle:
            bundle.extractall(SOURCE.parent, filter="data")
        extracted = SOURCE.parent / f"SweetPotato-{COMMIT}"
        extracted.rename(SOURCE)
    for relative in ("Program.cs", "Security/Privilege.cs"):
        shutil.copy2(PATCHES / relative, SOURCE / relative)
    for package, version in (("dnMerge", "0.5.13"), ("NtApiDotNet", "1.1.32")):
        destination = SOURCE / "packages" / f"{package}.{version}"
        if destination.is_dir():
            continue
        url = (
            f"https://api.nuget.org/v3-flatcontainer/{package.lower()}/{version}/"
            f"{package.lower()}.{version}.nupkg"
        )
        destination.mkdir(parents=True)
        with ZipFile(BytesIO(download(url))) as bundle:
            bundle.extractall(destination)


def main() -> int:
    dotnet = shutil.which("dotnet")
    if not dotnet:
        raise SystemExit("dotnet is required to build SweetPotato")
    prepare_source()
    command = [
        dotnet, "msbuild", str(SOURCE / "SweetPotato.csproj"),
        "/p:Configuration=Release", "/p:Platform=AnyCPU",
    ]
    framework = Path("/usr/lib/mono/4.6.1-api")
    if framework.is_dir():
        command.append(f"/p:FrameworkPathOverride={framework}")
    subprocess.run(command, cwd=ROOT, check=True)
    artifact = SOURCE / "bin" / "Release" / "SweetPotato.exe"
    destination = ROOT / "tools" / "potatoes" / "SweetPotato.exe"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(artifact, destination)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    print(f"[+] SweetPotato synchronized build: {destination}")
    print(f"[+] SHA256: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
