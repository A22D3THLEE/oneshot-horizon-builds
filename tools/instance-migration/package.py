"""Pack a built Windows helper with its source changes, instructions and notices."""
from pathlib import Path
import argparse
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    files = {
        "oneshot-instance-migration.exe": args.executable,
        "COPYING.LESSER": args.upstream / "LICENSE",
        "COPYING": args.upstream / "LICENSES/GPL-3.0.txt",
        "LICENSES/MIT.txt": args.upstream / "LICENSES/MIT.txt",
        "README.md": here / "README.md",
        "source/main.rs": here / "main.rs",
        "source/pack-folders.patch": here / "pack-folders.patch",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, "w") as archive:
        for name, path in sorted(files.items()):
            # A resource built from the same binary is identical on Linux and Windows.
            data = path.read_bytes()
            if name != "oneshot-instance-migration.exe" and not name.endswith(".patch"):
                data = data.replace(b"\r\n", b"\n")
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o755 if name.endswith(".exe") else 0o644) << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


if __name__ == "__main__":
    main()
