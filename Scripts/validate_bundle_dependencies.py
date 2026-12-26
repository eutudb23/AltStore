#!/usr/bin/env python3
"""Check embedded Mach-O dependencies and architecture coverage in an app bundle.

Run on macOS with Xcode command-line tools. System libraries supplied by the OS
are excluded. This does not validate code signing or prove runtime correctness.
"""

import argparse
import plistlib
import re
import subprocess
from pathlib import Path


MACHO_MAGIC = {
    bytes.fromhex(value)
    for value in ("feedface", "cefaedfe", "feedfacf", "cffaedfe", "cafebabe", "bebafeca", "cafebabf", "bfbafeca")
}


def output(*args):
    return subprocess.check_output(args, text=True)


def is_macho(path):
    with path.open("rb") as stream:
        return stream.read(4) in MACHO_MAGIC


def executable(bundle):
    info_path = bundle / "Info.plist"
    if not info_path.exists():
        info_path = bundle / "Contents/Info.plist"
    info = plistlib.loads(info_path.read_bytes())
    directory = bundle / "Contents/MacOS" if info_path.parent.name == "Contents" else bundle
    return directory / info["CFBundleExecutable"]


def expand(path, image, host):
    return Path(path.replace("@loader_path", str(image.parent)).replace("@executable_path", str(host.parent)))


def rpaths(image, host):
    commands = output("otool", "-l", str(image))
    return [expand(path, image, host) for path in re.findall(r"cmd LC_RPATH\s+cmdsize \d+\s+path (.*?) \(offset", commands)]


def validate(bundle):
    bundle = bundle.resolve()
    problems = set()
    checked = 0
    binaries = sorted({path.resolve() for path in bundle.rglob("*") if path.is_file() and is_macho(path)})
    for image in binaries:
        host_bundle = next((parent for parent in image.parents if parent.suffix in (".app", ".appex")), bundle)
        host = executable(host_bundle)
        required_arches = set(output("lipo", "-archs", str(host)).split())
        available_arches = set(output("lipo", "-archs", str(image)).split())
        if not required_arches <= available_arches:
            problems.add(f"{image.relative_to(bundle)} lacks architectures: {', '.join(sorted(required_arches - available_arches))}")
        search_paths = rpaths(image, host) + rpaths(host, host)
        for line in output("otool", "-L", str(image)).splitlines():
            if not line.startswith("\t"):
                continue
            dependency = line.strip().split(" (compatibility version", 1)[0]
            if dependency.startswith(("/System/Library/", "/usr/lib/")):
                continue
            # Modern target OS versions provide Swift runtime dylibs in the shared cache.
            if dependency.startswith("@rpath/libswift") and dependency.endswith(".dylib"):
                continue
            checked += 1
            if dependency.startswith("@rpath/"):
                candidates = [directory / dependency[len("@rpath/"):] for directory in search_paths]
            else:
                candidates = [expand(dependency, image, host)]
            if not any(path.is_file() for path in candidates):
                problems.add(f"{image.relative_to(bundle)} requires missing {dependency}")
    if not binaries:
        problems.add("No Mach-O binaries found")
    for problem in sorted(problems):
        print(f"FAIL: {problem}")
    if not problems:
        print(f"PASS: {len(binaries)} Mach-O binaries; {checked} bundled dependency references resolved; architecture coverage verified")
    return not problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    raise SystemExit(0 if validate(args.bundle) else 1)
