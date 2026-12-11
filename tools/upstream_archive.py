"""Retrieve the official Windows client used to identify a matching OneShot build."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

RELEASE_HOSTS = {
    "github": "https://github.com/horizon-rust/horizon/releases/download",
    "mirror": "https://dl.playhorizon.dev",
}
ARCHIVE = "horizon-windows-x64.zip"
# crates/horizon-release-sign/release-keys.txt, also pinned in HorizonReleases.cs.
KEYS = (
    "MU4oiIQcCxkZvbwSjjXs7SySCuM6ywRQ3nGaJYZG0gw=",
    "m++JJAsVOqwwVfOArWR4yvwctB7mxJbeapvFs2ZcUfw=",
)


def download(base, tag, name, directory):
    subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                    "--proto", "=https", "--proto-redir", "=https", "--retry", "3", "--retry-all-errors", "--connect-timeout", "20", "--max-time", "300",
                    "-o", str(directory / name), f"{base}/{tag}/{name}"], check=True)


def verify(tag, directory):
    sums = (directory / "SHA256SUMS").read_bytes()
    signatures = (directory / "SHA256SUMS.sig").read_text("ascii").splitlines()
    tags = [tag, "nightly"] if tag.startswith("nightly-") else [tag]
    for key in KEYS:
        # SubjectPublicKeyInfo header for Ed25519 (RFC 8410).
        (directory / "key.der").write_bytes(bytes.fromhex("302a300506032b6570032100") + base64.b64decode(key))
        for signed_tag in tags:
            (directory / "message").write_bytes(f"horizon release {signed_tag}\n".encode() + sums)
            for line in signatures:
                (directory / "signature").write_bytes(base64.b64decode(line, validate=True))
                cmd = ["openssl", "pkeyutl", "-verify", "-pubin", "-keyform", "DER", "-inkey", "key.der",
                       "-rawin", "-in", "message", "-sigfile", "signature"]
                if subprocess.run(cmd, cwd=directory, capture_output=True).returncode == 0:
                    return sums.decode("utf-8")
    raise ValueError("Invalid Horizon checksum signature")


def verified_client(base, tag, commit, directory):
    for name in ("SHA256SUMS", "SHA256SUMS.sig"):
        download(base, tag, name, directory)
    sums = verify(tag, directory)
    hashes = re.findall(r"^([a-fA-F0-9]{64})[ \t]+\*?" + re.escape(ARCHIVE) + r"[ \t]*$", sums.replace("\r", ""), re.M)
    if len(hashes) != 1:
        raise ValueError("Missing or ambiguous Windows archive checksum")
    if tag.startswith("nightly"):
        # The signed SDK manifest binds the rolling download to the full GitLab revision.
        download(base, tag, "sdk.json", directory)
        metadata = (directory / "sdk.json").read_bytes()
        digest = hashlib.sha256(metadata).hexdigest()
        if not re.search(r"^" + digest + r"[ \t]+\*?sdk\.json[ \t]*$", sums.replace("\r", ""), re.M):
            raise ValueError("Unsigned or mismatched SDK metadata")
        if json.loads(metadata)["build"]["commit"] != commit:
            raise ValueError("Nightly changed after planning. Retry on the next run.")
    download(base, tag, ARCHIVE, directory)
    with (directory / ARCHIVE).open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != hashes[0].lower():
        raise ValueError("Windows archive checksum mismatch")
    with zipfile.ZipFile(directory / ARCHIVE) as archive:
        clients = [f for f in archive.infolist() if PurePosixPath(f.filename).name == "horizon-client.exe"]
        if len(clients) != 1:
            raise ValueError("Expected one official client")
        with archive.open(clients[0]) as src, (directory / "horizon-client.exe").open("wb") as dst:
            shutil.copyfileobj(src, dst)


def main(tag, commit, directory, source="mirror"):
    if not re.fullmatch(r"nightly(?:-\d{4}-\d{2}-\d{2})?|v\d+\.\d+\.\d+", tag):
        raise ValueError("Invalid Horizon release tag")
    if not re.fullmatch(r"[a-f0-9]{40}", commit) or source not in RELEASE_HOSTS:
        raise ValueError("Invalid Horizon revision or release source")
    directory.mkdir(parents=True, exist_ok=True)
    for host in (source, *[other for other in RELEASE_HOSTS if other != source]):
        with tempfile.TemporaryDirectory(dir=directory) as work:
            stage = Path(work)
            try:
                verified_client(RELEASE_HOSTS[host], tag, commit, stage)
            except (subprocess.CalledProcessError, ValueError, KeyError, zipfile.BadZipFile) as error:
                print(f"{host}: {error}", file=sys.stderr, flush=True)
                continue
            (stage / "horizon-client.exe").replace(directory / "horizon-client.exe")
            print(f"Verified the official {tag} client from {host}")
            return
    raise RuntimeError(f"No verified Windows client for {tag} ({commit}) on either release host")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], Path(sys.argv[3]), *sys.argv[4:])
