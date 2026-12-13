#!/usr/bin/env python3
"""Keep the ChatGPT / Codex plugin in step with the skill, check it, and zip it.

The skill lives at the repo root (SKILL.md, scripts/, references/, ...), which is
what Claude, Claude Code and `~/.agents/skills` installs use. A ChatGPT plugin
needs it under .agents/plugins/cinematic-slides/skills/cinematic-slides/, so that
folder is a copy made by this script. Edit the files at the repo root, never the
copy. The plugin sits in a hidden folder on purpose: Codex skips hidden folders
when it scans a cloned skill (up to six levels deep), so a plain
`git clone ... ~/.agents/skills/cinematic-slides` still finds the skill once.

    python tools/build_chatgpt_plugin.py           # sync the copy, check, write dist/*.zip
    python tools/build_chatgpt_plugin.py --check   # fail if the copy or version is stale (CI)

The zip has plugin.json at its root, as the OpenAI plugin portal expects.
Checks follow the Agent Plugins 1.0 schema and OpenAI's documented limits
(developers.openai.com/plugins/deploy/submission, "Manifest fields").
"""
import argparse
import filecmp
import json
import os
import re
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = "cinematic-slides"
PLUGIN_DIR = os.path.join(ROOT, ".agents", "plugins", SKILL)
COPY_DIR = os.path.join(PLUGIN_DIR, "skills", SKILL)
MANIFEST = os.path.join(PLUGIN_DIR, "plugin.json")
CLAUDE_MANIFEST = os.path.join(ROOT, ".claude-plugin", "plugin.json")
MARKETPLACE = os.path.join(ROOT, ".agents", "plugins", "marketplace.json")
DIST = os.path.join(ROOT, "dist")

# Same set as the Claude zip in README.md ("Make the zip").
SKILL_FILES = ["SKILL.md", "LICENSE"]
SKILL_DIRS = ["agents", "scripts", "references", "examples"]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
SCHEMA_URI = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
ROOT_FIELDS = {"$schema", "name", "version", "description", "author", "homepage",
               "repository", "license", "keywords", "extensions"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".svg"}


def rel(path):
    return os.path.relpath(path, ROOT)


def source_files():
    """Relative paths of every file the skill copy should hold."""
    out = []
    for name in SKILL_FILES:
        out.append(name)
    for d in SKILL_DIRS:
        for base, dirs, files in os.walk(os.path.join(ROOT, d)):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for f in sorted(files):
                if f.endswith(".pyc") or f == ".DS_Store":
                    continue
                out.append(os.path.relpath(os.path.join(base, f), ROOT))
    return out


def copy_files():
    out = []
    if not os.path.isdir(COPY_DIR):
        return out
    for base, dirs, files in os.walk(COPY_DIR):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for f in sorted(files):
            if f.endswith(".pyc") or f == ".DS_Store":
                continue
            out.append(os.path.relpath(os.path.join(base, f), COPY_DIR))
    return out


def stale_files():
    """Files that differ between the repo root and the plugin copy."""
    want, have = set(source_files()), set(copy_files())
    problems = ["missing in copy: %s" % p for p in sorted(want - have)]
    problems += ["extra in copy: %s" % p for p in sorted(have - want)]
    for p in sorted(want & have):
        if not filecmp.cmp(os.path.join(ROOT, p), os.path.join(COPY_DIR, p), shallow=False):
            problems.append("differs: %s" % p)
    return problems


def sync_copy():
    if os.path.isdir(COPY_DIR):
        shutil.rmtree(COPY_DIR)
    os.makedirs(COPY_DIR)
    for name in SKILL_FILES:
        shutil.copy2(os.path.join(ROOT, name), os.path.join(COPY_DIR, name))
    for d in SKILL_DIRS:
        shutil.copytree(os.path.join(ROOT, d), os.path.join(COPY_DIR, d), ignore=IGNORE)


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def luminance(hex_color):
    def channel(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check_image(field, path, errors):
    if not path.startswith("./"):
        errors.append("%s must start with ./ (got %r)" % (field, path))
        return
    full = os.path.join(PLUGIN_DIR, path[2:])
    if not os.path.isfile(full):
        errors.append("%s points to a missing file: %s" % (field, path))
        return
    ext = os.path.splitext(full)[1].lower()
    if ext not in IMAGE_EXT:
        errors.append("%s must be PNG, JPEG, WebP or SVG: %s" % (field, path))
    if os.path.getsize(full) > 5 * 1024 * 1024:
        errors.append("%s is larger than 5 MiB: %s" % (field, path))
    if ext == ".svg":
        return
    try:
        from PIL import Image
    except ImportError:
        print("note: Pillow not installed, so %s size was not checked" % field)
        return
    with Image.open(full) as im:
        w, h = im.size
    if w != h or w < 48 or w > 4096:
        errors.append("%s must be square, 48-4096 px (got %dx%d)" % (field, w, h))


def frontmatter(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta


def validate(manifest):
    errors = []
    unknown = set(manifest) - ROOT_FIELDS
    if unknown:
        errors.append("plugin.json has fields the Agent Plugins schema doesn't allow: %s"
                      % ", ".join(sorted(unknown)))
    if manifest.get("$schema") != SCHEMA_URI:
        errors.append("$schema must be %s" % SCHEMA_URI)
    name = manifest.get("name", "")
    if not re.match(r"^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$", name) or len(name) > 64:
        errors.append("name must be lowercase kebab-case, at most 64 characters")
    if not re.match(r"^\d+\.\d+\.\d+$", manifest.get("version", "")):
        errors.append("version must be a semantic version such as 1.0.0")
    if len(manifest.get("description", "")) > 4000:
        errors.append("description is longer than 4000 characters")
    author = manifest.get("author", {})
    if set(author) - {"name", "email", "url"}:
        errors.append("author may only have name, email and url")
    if len(author.get("name", "")) > 120:
        errors.append("author.name is longer than 120 characters")
    if len(manifest.get("keywords", [])) > 25:
        errors.append("at most 25 keywords for public submission")

    ui = manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
    limits = {"displayName": 80, "shortDescription": 30, "longDescription": 4000, "developerName": 80}
    for field, limit in limits.items():
        if not ui.get(field):
            errors.append("interface.%s is required" % field)
        elif len(ui[field]) > limit:
            errors.append("interface.%s is longer than %d characters (%d)" % (field, limit, len(ui[field])))
    if not ui.get("category"):
        errors.append("interface.category is required")
    caps = ui.get("capabilities", [])
    if len(caps) > 20 or any(len(c) > 120 for c in caps):
        errors.append("interface.capabilities: at most 20, each at most 120 characters")
    prompts = ui.get("defaultPrompt", [])
    prompts = [prompts] if isinstance(prompts, str) else prompts
    if len(prompts) > 3 or len(set(prompts)) != len(prompts):
        errors.append("interface.defaultPrompt: at most three different prompts")
    for p in prompts:
        if len(p) > 128:
            errors.append("starter prompt longer than 128 characters: %r" % p)
        if "@" in p:
            errors.append("starter prompts must not @mention apps: %r" % p)
    for field in ("websiteURL", "privacyPolicyURL", "termsOfServiceURL"):
        if field in ui and not ui[field].startswith("https://"):
            errors.append("interface.%s must be an HTTPS URL" % field)
    color = ui.get("brandColor")
    if color:
        if not re.match(r"^#[0-9A-Fa-f]{6}$", color):
            errors.append("interface.brandColor must be #RRGGBB")
        elif contrast(color, "#FFFFFF") < 2:
            errors.append("interface.brandColor needs at least 2:1 contrast with white")
    for field in ("logo", "composerIcon"):
        if not ui.get(field):
            errors.append("interface.%s is required (Codex validation and the directory need it)" % field)
        else:
            check_image("interface." + field, ui[field], errors)

    skill_md = os.path.join(COPY_DIR, "SKILL.md")
    meta = frontmatter(skill_md) if os.path.isfile(skill_md) else {}
    if meta.get("name") != SKILL or not meta.get("description"):
        errors.append("skills/%s/SKILL.md needs name: %s and a description" % (SKILL, SKILL))

    market = load_json(MARKETPLACE)
    entries = [p for p in market.get("plugins", []) if p.get("name") == name]
    if not entries:
        errors.append("%s has no entry named %s" % (rel(MARKETPLACE), name))
    for entry in entries:
        policy = entry.get("policy", {})
        if not policy.get("installation") or not policy.get("authentication") or not entry.get("category"):
            errors.append("marketplace entry needs policy.installation, policy.authentication and category")
        path = entry.get("source", {}).get("path", "")
        if not path.startswith("./") or os.path.realpath(os.path.join(ROOT, path)) != os.path.realpath(PLUGIN_DIR):
            errors.append("marketplace source.path must be ./%s" % rel(PLUGIN_DIR))
    return errors


def build_zip(version):
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "%s-chatgpt-plugin-%s.zip" % (SKILL, version))
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(MANIFEST, "plugin.json")
        for top in ("assets", "skills"):
            for base, dirs, files in os.walk(os.path.join(PLUGIN_DIR, top)):
                dirs.sort()
                for f in sorted(files):
                    full = os.path.join(base, f)
                    zf.write(full, os.path.relpath(full, PLUGIN_DIR))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="change nothing; exit 1 if the copy or version is stale or a check fails")
    ap.add_argument("--no-zip", action="store_true", help="sync and check, but don't write the zip")
    args = ap.parse_args()

    manifest = load_json(MANIFEST)
    version = load_json(CLAUDE_MANIFEST).get("version")
    problems = []

    if args.check:
        problems += stale_files()
        if manifest.get("version") != version:
            problems.append("plugin.json version %s differs from .claude-plugin/plugin.json %s"
                            % (manifest.get("version"), version))
    else:
        sync_copy()
        if manifest.get("version") != version:
            manifest["version"] = version
            write_json(MANIFEST, manifest)
        print("synced %s (%d files), version %s" % (rel(COPY_DIR), len(copy_files()), version))

    problems += validate(manifest)
    if problems:
        print("\n".join("FAIL: " + p for p in problems))
        if args.check and any(p.startswith(("missing", "extra", "differs", "plugin.json version")) for p in problems):
            print("Run: python tools/build_chatgpt_plugin.py")
        return 1
    print("OK: plugin manifest, icons, skill copy and marketplace entry pass")
    if not args.check and not args.no_zip:
        print("wrote %s" % rel(build_zip(manifest["version"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
