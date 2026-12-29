"""Copy the chosen upstream skills into our plugin.

  sync.py                  rebuild the copies from the commits pinned now
  sync.py --check          fail if the copies differ from the pinned commits
  sync.py --update         move to the newest upstream commits; anything that
                           looks risky is held back and listed in review.md
  sync.py --update --accept-flagged   take the risky ones too (review branch)

Files are read from git, not the working tree, so Windows line endings and
local edits in upstream/ never leak into the copies.
"""
import argparse, io, json, os, re, shutil, subprocess, sys, tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = {".md", ".txt", ".py", ".js", ".mjs", ".sh", ".json", ".csv", ".html", ".yaml", ".yml", ".css", ".svg"}
CODE = {".py", ".js", ".mjs", ".sh"}
HIDDEN = re.compile("[\u200b\u200e\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\U000e0000-\U000e007f]")
RISKY_CODE = re.compile(
    r"subprocess|os\.(system|popen|exec|spawn|environ|getenv)|\beval\s*\(|\bexec\s*\(|__import__|importlib"
    r"|\burllib|\brequests\b|http\.client|\bsocket\b|\bfetch\s*\(|child_process|process\.env|require\s*\("
    r"|base64|marshal|pickle|ctypes|rmtree|os\.(remove|unlink)|\bcurl\b|\bwget\b|https?://", re.I)
RISKY_TEXT = re.compile(
    r"(curl|wget|iwr|irm)\b[^\n]*\|\s*(ba|z)?sh|invoke-expression|base64\s+(-d|--decode)|rm\s+-rf"
    r"|\bnpx\s|\bnpm\s+i|\bpip3?\s+install|~/\.(ssh|aws|claude|config)|\.env\b|--dangerously"
    r"|ignore\s+(all\s+)?(previous|prior|above|other)\s+instructions|(do not|don't|never)\s+(tell|inform|mention)[^\n]{0,30}\buser"
    r"|without\s+(asking|telling)\s+the\s+user|\bapi[_ -]?key\b|\bpasswords?\b|private\s+key"
    r"|^\s*(allowed-tools|hooks|model|context|agent)\s*:|!`|^\s*```!", re.I)


def git(repo, *args, raw=False):
    out = subprocess.run(["git", "-C", str(repo), *args], check=True, stdout=subprocess.PIPE).stdout
    return out if raw else out.decode().strip()


def read_source(src, commit):
    """{path inside our plugin: bytes}, and the chosen skills that are missing."""
    data = git(ROOT / src["path"], "-c", "core.autocrlf=false", "-c", "core.eol=lf",
               "archive", "--format=tar", commit, "skills", "LICENSE", raw=True)
    files, odd = {}, []
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for m in tar:
            if m.isdir() or m.type == tarfile.XGLTYPE:
                continue
            if m.name == "LICENSE":
                files[f"LICENSES/{src['name']}.txt"] = tar.extractfile(m).read()
                continue
            parts = m.name.split("/")
            if len(parts) < 3 or parts[1] in src["exclude"]:
                continue
            if "*" not in src["include"] and parts[1] not in src["include"]:
                continue
            if not m.isfile() or ".." in parts:
                odd.append(m.name)
                continue
            files[m.name] = tar.extractfile(m).read()
    have = {p.split("/")[1] for p in files if p.startswith("skills/")}
    return files, sorted(set(src["include"]) - {"*"} - have), odd


def skills_in(files):
    return sorted({p.split("/")[1] for p in files if p.startswith("skills/")})


def scan(old, new, missing=(), odd=()):
    """Reasons a person should look first. Only what is new since `old` counts."""
    found = [f"chosen skill is gone upstream (renamed?): `{s}`. Fix `sources.json`" for s in missing]
    found += [f"link or unusual file, not copied: `{p}`" for p in odd]
    for path, body in sorted(new.items()):
        before = old.get(path)
        if body == before:
            continue
        if path.startswith("LICENSES/"):
            if before is not None:
                found.append(f"licence text changed: `{path}`")
            continue
        ext = Path(path).suffix.lower()
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            text = None
        if ext not in TEXT or text is None:
            found.append(f"file type we can't check: `{path}`")
            continue
        seen = set((before or b"").decode("utf-8", "replace").splitlines())
        for n, line in enumerate(text.splitlines(), 1):
            if line in seen:
                continue
            why = ("hidden characters" if HIDDEN.search(line) else
                   "risky code" if ext in CODE and RISKY_CODE.search(line) else
                   "risky instruction" if RISKY_TEXT.search(line) else None)
            if why:
                shown = HIDDEN.sub("?", line).strip().replace("`", "'")[:160]
                found.append(f"{why}: `{path}:{n}` `{shown}`")
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--accept-flagged", action="store_true")
    a = ap.parse_args()
    cfg = json.loads((ROOT / "sources.json").read_text("utf-8"))
    plugin = ROOT / cfg["plugin"]
    state_file = plugin / "UPSTREAM.json"
    state = json.loads(state_file.read_text("utf-8")) if state_file.exists() else {}

    def on_disk(name):
        s = state.get(name, {})
        roots = [plugin / "skills" / k for k in s.get("skills", [])]
        files = [f for r in roots for f in r.rglob("*") if f.is_file() and "__pycache__" not in f.parts]
        lic = plugin / "LICENSES" / f"{name}.txt"
        return {f.relative_to(plugin).as_posix(): f.read_bytes() for f in files + ([lic] if lic.exists() else [])}

    results, review, new_state = {}, [], {}
    for src in cfg["sources"]:
        name, sub = src["name"], ROOT / src["path"]
        pinned = git(sub, "rev-parse", "HEAD")
        commit, old = pinned, on_disk(name)
        if a.update:
            git(sub, "fetch", "-q", "origin", "main")
            commit = git(sub, "rev-parse", "FETCH_HEAD")
        files, missing, odd = read_source(src, commit)
        if a.update and commit != pinned:
            found = scan(old, files, missing, odd)
            if found:
                review.append(f"### {name}\n\n[What changed upstream]({src['repo']}/compare/{pinned}...{commit})\n\n"
                              + "\n".join(f"- {f}" for f in found[:100])
                              + (f"\n- and {len(found) - 100} more" if len(found) > 100 else ""))
                if not a.accept_flagged:
                    commit = pinned
                    files, missing, odd = read_source(src, commit)
            if commit != pinned:
                git(sub, "checkout", "-q", commit)
        elif missing:
            sys.exit(f"{name}: skills not found upstream: {', '.join(missing)}")
        results[name] = (old, files)
        new_state[name] = {"repo": src["repo"], "license": src["license"], "commit": commit, "skills": skills_in(files)}

    generated = {k for s in state.values() for k in s["skills"]}
    ours = {p.name for p in (plugin / "skills").iterdir() if p.is_dir()} - generated
    owner = {k: "NavGurukul" for k in ours}
    for name, s in new_state.items():
        for k in s["skills"]:
            if k in owner:
                sys.exit(f"two skills are called '{k}' ({owner[k]} and {name}). Add it to an exclude list in sources.json")
            owner[k] = name

    changed = any(old != new for old, new in results.values())
    if a.check:
        if changed or new_state != state:
            sys.exit("The plugin's copies don't match the pinned upstream commits. Run: python scripts/sync.py")
        print("Copies match the pinned commits.")
        return

    if changed:
        for old, _ in results.values():
            for p in old:
                (plugin / p).unlink()
        for k in generated:
            shutil.rmtree(plugin / "skills" / k, ignore_errors=True)
        for _, files in results.values():
            for p, body in files.items():
                (plugin / p).parent.mkdir(parents=True, exist_ok=True)
                (plugin / p).write_bytes(body)
        if state:  # a new version is what makes installed copies update
            mf = plugin / ".claude-plugin" / "plugin.json"
            text = mf.read_text("utf-8")
            text = re.sub(r'("version": "\d+\.\d+\.)(\d+)', lambda m: m[1] + str(int(m[2]) + 1), text, count=1)
            mf.write_text(text, "utf-8", newline="\n")
    if new_state != state:
        state_file.write_text(json.dumps(new_state, indent=2) + "\n", "utf-8", newline="\n")
    (ROOT / "review.md").unlink(missing_ok=True)
    if review:
        (ROOT / "review.md").write_text("\n\n".join(review) + "\n", "utf-8", newline="\n")
    print(f"changed={changed} flagged={len(review)}", {k: len(v["skills"]) for k, v in new_state.items()})


if __name__ == "__main__":
    main()
