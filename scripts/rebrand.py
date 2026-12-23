#!/usr/bin/env python3
"""Gives this fork its own name (TRADEMARKS.md), in a way that survives merges from upstream.

  rebrand.py --sources   rewrites the name in the code's own words, in place. Run it after each merge from upstream.
  rebrand.py --check     fails if --sources would change anything.
  rebrand.py --strings DIR   rewrites the compiled translations and scripting dictionary of a built app (a build
                             phase runs this), so the catalog and the String(localized:) keys stay upstream's.
"""
import json, pathlib, plistlib, re, subprocess, sys

OLD, NEW = "Zigzag", "Lacet"
OLD_ID, NEW_ID = "wang.zigao.zigzag", "com.github.ybastide.lacet"
ROOT = pathlib.Path(__file__).resolve().parent.parent
CATALOG = ROOT / "Zigzag/Resources/Localizable.xcstrings"
CODE = ["Zigzag", "ZigzagCLI", "ZigzagWebApp", "ZigzagImageDecoder", "ZigzagPDFRenderer", "ZigzagTests"]
ID_FILES = ["project.yml", "scripts/test.sh", "scripts/zzctl.swift"]
# The words the code may say without a translation: one "file: words" a line.
ALLOWLIST = "ZigzagTests/LocalizationAllowlist.txt"
# Names stored in files or the keychain, the module's name, and a page about the shape.
KEEP = {"Passwords/PasswordStore.swift": ["Zigzag"], "Support/MainThreadStack.swift": ["Zigzag."]}
KEEP_ANYWHERE = ["Zigzag Backup", "Zigzag Test", "wiki/Zigzag", "Zigzag - Wikipedia"]
# Tests of the catalog itself, which stays upstream's.
UPSTREAM = ["LocalizationTests.swift", "StringScriptsTests.swift", "OwnName.swift"]
# Where the lowercase word is the command or the link a site-as-app opens, not a name inside pages.
COMMAND = ["MCP/CommandLineTool.swift", "MCP/MCPSetup.swift", "MCP/MCPSocket.swift", "MCP/MCPService.swift", "ZigzagCLI/",
           "ZigzagTests/MCPSocketTests.swift", "ZigzagTests/CommandLineToolTests.swift", "ZigzagTests/CLI"]

# Latin letters only: in Japanese or Chinese the name stands against other letters with no space between.
EDGE = "[A-Za-z0-9_]"
WORD = re.compile(rf"(?<!{EDGE}){OLD}(?!{EDGE})")
UPPER = re.compile(rf"(?<!{EDGE}){OLD.upper()}(?!{EDGE})")
LOWER = re.compile(rf"(?<![-./:A-Za-z0-9_]){OLD.lower()}(?![-/:A-Za-z0-9_]|\.[A-Za-z])")
# A line that ends with this comment keeps upstream's words.
MARK = "rebrand:keep"
LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"')
PLACEHOLDER = re.compile(r"%(\d+\$)?(@|lld|ld|d|f|\.\d+f)")


def catalog_keys():
    return {PLACEHOLDER.sub("\0", k) for k in json.loads(CATALOG.read_text(encoding="utf-8"))["strings"]}


def as_key(literal):
    out, i = "", 0
    while i < len(literal):
        if literal.startswith("\\(", i):
            depth, i = 1, i + 2
            while i < len(literal) and depth:
                depth += (literal[i] == "(") - (literal[i] == ")")
                i += 1
            out += "\0"
        else:
            out += literal[i]
            i += 1
    return out.replace('\\"', '"').replace("\\n", "\n")


def rewrite_swift(path, text, keys):
    name = path.as_posix()
    keep = next((v for k, v in KEEP.items() if name.endswith(k)), [])
    command = any(c in name for c in COMMAND)
    tests = "ZigzagTests/" in name

    def words(s, everything):
        s = s.replace(OLD_ID, NEW_ID).replace(f"{OLD.lower()}-webapp", f"{NEW.lower()}-webapp")
        s = WORD.sub(NEW, s)
        if command:
            s = re.sub(rf"\b{OLD.lower()}\b", NEW.lower(), s)
        elif everything:
            s = LOWER.sub(NEW.lower(), s)
        return s

    lines, block = text.split("\n"), False
    for n, line in enumerate(lines):
        if line.count('"""') % 2:
            block = not block
            continue
        if block:
            if not any(k in line for k in KEEP_ANYWHERE):
                lines[n] = words(line, False)
            continue
        if line.lstrip().startswith("//") or MARK in line:
            continue
        comment = line.find('comment: "')

        def swap(m):
            s = m.group(1)
            if (comment != -1 and m.start() > comment) or s in keep or any(k in s for k in KEEP_ANYWHERE):
                return m.group(0)
            # The app's own words keep upstream's key and are renamed when built; a test expects what the app then says.
            if as_key(s) in keys:
                return f'"{words(s, True)}"' if tests else m.group(0)
            return f'"{words(s, False)}"'

        lines[n] = LITERAL.sub(swap, line)
    return "\n".join(lines).replace(OLD_ID, NEW_ID)


def sources(write):
    keys, changed = catalog_keys(), []
    files = [p for d in CODE for p in sorted((ROOT / d).rglob("*.swift")) if "Fixtures" not in p.parts and p.name not in UPSTREAM]
    for p in files + [ROOT / f for f in ID_FILES] + sorted(ROOT.glob("Zigzag*/*.entitlements")):
        if not p.exists():
            continue
        old = p.read_text(encoding="utf-8")
        new = rewrite_swift(p, old, keys) if p.suffix == ".swift" and p.name != "zzctl.swift" else old.replace(OLD_ID, NEW_ID)
        if new != old:
            changed.append(p.relative_to(ROOT).as_posix())
            if write:
                p.write_text(new, encoding="utf-8")
    for p in [ROOT / ALLOWLIST]:
        old = p.read_text(encoding="utf-8")
        new = "\n".join(l if l.startswith("#") else WORD.sub(NEW, l) for l in old.split("\n"))
        if new != old:
            changed.append(p.relative_to(ROOT).as_posix())
            if write:
                p.write_text(new, encoding="utf-8")
    return changed


def say(text):
    return LOWER.sub(NEW.lower(), UPPER.sub(NEW.upper(), WORD.sub(NEW, text)))


def deep(value):
    if isinstance(value, str):
        return say(value)
    if isinstance(value, dict):
        return {k: deep(v) for k, v in value.items()}
    if isinstance(value, list):
        return [deep(v) for v in value]
    return value


def strings(resources):
    for sdef in sorted(pathlib.Path(resources).glob("*.sdef")):
        old = sdef.read_text(encoding="utf-8")
        if WORD.sub(NEW, old) != old:
            sdef.write_text(WORD.sub(NEW, old), encoding="utf-8")
    for table in sorted(pathlib.Path(resources).glob("*.lproj/*.strings*")):
        # A Debug build leaves them as text, which plutil reads and plistlib doesn't.
        old = plistlib.loads(subprocess.run(["/usr/bin/plutil", "-convert", "binary1", "-o", "-", str(table)],
                                            check=True, capture_output=True).stdout)
        new = deep(old)
        if table.parent.name == "en.lproj" and table.name == "Localizable.strings":
            for key in json.loads(CATALOG.read_text(encoding="utf-8"))["strings"]:
                if key not in new and say(key) != key:
                    new[key] = say(key)
        if new != old:
            with open(table, "wb") as f:
                plistlib.dump(new, f, fmt=plistlib.FMT_BINARY)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--strings" and len(sys.argv) == 3:
        strings(sys.argv[2])
    elif mode in ("--sources", "--check"):
        changed = sources(write=mode == "--sources")
        print("\n".join(changed))
        sys.exit(1 if changed and mode == "--check" else 0)
    else:
        sys.exit(__doc__)
