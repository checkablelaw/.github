#!/usr/bin/env python3
"""Syncs the shared agent brief and checks it, the inventory and each component's interface.

Exit codes: 0 agrees, 1 a check failed, 2 couldn't run. README.md beside this file explains each command.
"""

import argparse
import difflib
import json
import os
import posixpath
import re
import shlex
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIEF = "agents/ecosystem.md"
INVENTORY = "agents/inventory.json"
PINNED = (BRIEF, "agents/ecosystem.py")
LOCAL = ".agents/ecosystem.json"
SKILLS = (":(glob).agents/skills/**/*.md", ":(glob)agents/skills/**/*.md")
GITHUB = "https://github.com/checkablelaw/"
START = re.compile(r"<!-- checkablelaw:ecosystem:start commit=([0-9a-f]{40}) -->")
END = "<!-- checkablelaw:ecosystem:end -->"
KINDS = ("commands", "contract", "profiles", "release", "lifecycle")
LIFECYCLES = ("active", "draft", "moved", "archived")


class Refused(Exception):
    """The command can't run on this input."""


def git(root, *args):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if done.returncode:
        raise Refused(f"git {args[0]} in {root}: {done.stderr.strip()}")
    return done.stdout


def is_ancestor(old, new):
    return subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", old, new]).returncode == 0


def files(root, *patterns):
    listed = git(root, "ls-files", "-z", "-co", "--exclude-standard", "--", *patterns).split("\0")
    return [name for name in sorted(set(listed)) if name and (root / name).is_file() and not (root / name).is_symlink()]


def globs(patterns):
    return [f":(glob){pattern}" for pattern in patterns]


def read(path):
    try:
        with open(path, encoding="utf-8", newline="") as file:
            return file.read()
    except (OSError, UnicodeDecodeError) as error:
        raise Refused(f"{path}: {error}") from None


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(text)


def load(path):
    try:
        return json.loads(read(path))
    except ValueError as error:
        raise Refused(f"{path}: {error}") from None


def save(path, value):
    write(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def show(value):
    """Quotes untrusted text on one line, so it can't pose as a workflow command."""
    return json.dumps(value, ensure_ascii=False)


# The brief


def source_commit(revision="HEAD"):
    if git(ROOT, "rev-parse", "--is-shallow-repository").strip() == "true":
        raise Refused("this .github clone is shallow, so the brief's commit is unknown; fetch its full history")
    return git(ROOT, "log", "-1", "--format=%H", revision, "--", *PINNED).strip()


def render(brief, commit):
    def pinned(match):
        path, _, anchor = match[1].partition("#")
        path = posixpath.normpath(posixpath.join("agents", path))
        return f"]({GITHUB}.github/blob/{commit}/{path}{'#' + anchor if anchor else ''})"

    body = re.sub(r"\]\((?!https?:|#)([^)\s]+)\)", pinned, brief.strip())
    return (
        f"<!-- checkablelaw:ecosystem:start commit={commit} -->\n"
        f"<!-- Copied from {GITHUB}.github/blob/{commit}/{BRIEF} (CC BY 4.0, Checkable Law).\n"
        "     Don't edit this section: change that file, then run its agents/ecosystem.py sync. -->\n\n"
        f"{body}\n\n{END}"
    )


def find_block(text, name):
    starts, ends = list(START.finditer(text)), [m.start() for m in re.finditer(re.escape(END), text)]
    markers = text.count("checkablelaw:ecosystem:")
    if markers == 0:
        return None
    if len(starts) != 1 or len(ends) != 1 or markers != 2 or ends[0] < starts[0].start():
        raise Refused(f"{name}: the section needs exactly one start and one end marker; restore them from git")
    return starts[0].start(), ends[0] + len(END), starts[0][1]


def expected_block(commit):
    return render(git(ROOT, "show", f"{commit}:{BRIEF}"), commit)


def diff(old, new, old_name, new_name):
    lines = difflib.unified_diff(old.splitlines(), new.splitlines(), old_name, new_name, lineterm="")
    return "\n".join(lines)


def check_block(text, name):
    """Returns the pin and what is wrong with the block, if anything."""
    block = find_block(text, name)
    if block is None:
        return None, f"{name}: has no shared section; run sync"
    start, end, pin = block
    wanted = expected_block(pin)
    if text[start:end] == wanted:
        return pin, None
    return pin, f"{name}: the shared section differs from its pin\n" + diff(text[start:end], wanted, name, f"{BRIEF}@{pin}")


def stale_pin(pin):
    newest = source_commit()
    if git(ROOT, "show", f"{pin}:{BRIEF}") != git(ROOT, "show", f"{newest}:{BRIEF}"):
        return f"stale pin: has {pin}, newest is {newest}"
    return None


def sync(args):
    path = args.checkout / "AGENTS.md"
    text = read(path) if path.exists() else ""
    if args.check:
        pin, problem = check_block(text, "AGENTS.md")
        if problem:
            print(problem)
            return 1
        print(stale_pin(pin) or f"AGENTS.md: agrees with {pin}")
        return 0
    if git(ROOT, "status", "--porcelain", "--", *PINNED).strip():
        raise Refused(f"commit the changes to {' and '.join(PINNED)} first, so the pin can name them")
    commit = source_commit()
    block, wanted = find_block(text, "AGENTS.md"), expected_block(commit)
    if block:
        new = text[: block[0]] + wanted + text[block[1] :]
    else:
        title = re.match(r"# [^\n]*\n+", text)
        at = title.end() if title else 0
        new = text[:at] + wanted + ("\n\n" if text[at:] else "\n") + text[at:]
    if new == text:
        print(f"AGENTS.md: unchanged at {commit}")
    else:
        write(path, new)
        print(f"AGENTS.md: wrote the shared section from {commit}")
    return 0


# Components


def extract(checkout, name, interface):
    if interface.get("kind") not in KINDS:
        raise Refused(f"{LOCAL}: {name}: kind must be one of {', '.join(KINDS)}")
    if "digest" in interface:
        names = files(checkout, *globs(interface["digest"]))
        listing = "".join(git(checkout, "hash-object", "--no-filters", "--", n).strip() + f" {n}\n" for n in names)
        done = subprocess.run(["git", "hash-object", "--stdin"], input=listing, capture_output=True, text=True, check=True)
        return [f"tree:{done.stdout.strip()}"] if names else []
    pattern = re.compile(interface["pattern"], re.MULTILINE)
    found = set()
    for path in files(checkout, *globs(interface["files"])):
        found.update(match.strip() for match in pattern.findall(read(checkout / path)))
    return sorted(found)


def tokens(kind, facts):
    """The words in facts that a document would repeat."""
    words = set()
    for fact in facts:
        if fact.startswith("tree:") or kind == "lifecycle":
            continue
        if kind == "commands":
            words.update(re.findall(r"(?<![\w-])--[a-z][\w-]*", fact))
            words.update(re.findall(r"^[\w./-]+ [a-z][\w-]*|^[\w.-]+/[\w./-]+", fact))
        if " " not in fact:
            words.add(fact)
    return words


def names_token(token):
    return re.compile(rf"(?<![\w-])v?{re.escape(token)}(?![\w-]|\.\d)")


def decision_problem(central, name, changed):
    if re.fullmatch(re.escape(GITHUB) + r"\.github/(pull/\d+|commit/[0-9a-f]{40})", central):
        return None
    if central.startswith("none: ") and any(names_token(word).search(central) for word in {name, *changed}):
        return None
    return (
        f"{name}: needs a {GITHUB}.github pull request or commit, "
        f"or a reason that names {show(name)} or what changed in it"
    )


def interfaces(checkout):
    local = load(checkout / LOCAL)
    return local, local["interfaces"]


def record(args):
    central = args.central or f"none: {args.none}"
    local, declared = interfaces(args.checkout)
    problems, changed = [], []
    for name, interface in declared.items():
        facts = extract(args.checkout, name, interface)
        if facts == interface["facts"]:
            continue
        words = tokens(interface["kind"], set(facts) ^ set(interface["facts"]))
        problem = decision_problem(central, name, words)
        if problem:
            problems.append(problem)
        interface["facts"], interface["central"] = facts, central
        changed.append(name)
    if problems:
        raise Refused("\n".join(problems))
    if changed:
        save(args.checkout / LOCAL, local)
    print(f"{LOCAL}: " + (f"recorded {', '.join(changed)}" if changed else "unchanged"))
    return 0


def skill_problems(checkout):
    problems = []
    top = {name.split("/")[0] for name in git(checkout, "ls-files", "-co", "--exclude-standard").splitlines() if "/" in name}
    for name in files(checkout, *SKILLS):
        path, text = checkout / name, read(checkout / name)
        if path.name == "SKILL.md":
            head = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
            keys = dict(re.findall(r"^(name|description): *(\S.*)$", head[1], re.MULTILINE)) if head else {}
            if keys.get("name", "").strip("\"'") != path.parent.name or "description" not in keys:
                problems.append(f"{name}: needs a description and the name {show(path.parent.name)}")
        for target in links(text):
            if not (path.parent / target.partition("#")[0]).exists():
                problems.append(f"{name}: links to {show(target)}, which doesn't exist")
        for code in re.findall(r"```.*?```|`[^`\n]+`", text, re.DOTALL):
            for word in re.split(r"[\s`]+", code):
                word = word.removeprefix("./")
                if re.fullmatch(r"[\w.-]+(/[\w.@-]+)+", word) and word.split("/")[0] in top:
                    if not (checkout / word).exists() and not (path.parent / word).exists():
                        problems.append(f"{name}: names {show(word)}, which doesn't exist")
    return problems


def compare_with_base(checkout, base, local, declared):
    problems, notices = [], []
    if git(checkout, "ls-tree", "--name-only", base, "--", "AGENTS.md").strip():
        old = find_block(git(checkout, "show", f"{base}:AGENTS.md"), f"{base}:AGENTS.md")
        new = find_block(read(checkout / "AGENTS.md"), "AGENTS.md")
        if old and new and old[2] != new[2]:
            if is_ancestor(old[2], new[2]):
                notices.append(f"review the new pin: {GITHUB}.github/compare/{old[2]}...{new[2]}")
            else:
                problems.append(f"AGENTS.md: the pin moves back or sideways, from {old[2]} to {new[2]}")
    if not git(checkout, "ls-tree", "--name-only", base, "--", LOCAL).strip():
        return problems, notices + [f"{base} has no {LOCAL}, so every interface counts as a first record"]
    before = json.loads(git(checkout, "show", f"{base}:{LOCAL}"))["interfaces"]
    documents = {name: read(checkout / name).splitlines() for name in files(checkout, *globs(local["docs"]))}
    for name, was in before.items():
        if name not in declared:
            if was["facts"]:
                problems.append(f"{name}: is gone from {LOCAL}; record it with empty facts first, so its removal gets a decision")
            continue
        now = declared[name]
        if set(was["facts"]) == set(now["facts"]):
            continue
        old, new = tokens(was["kind"], was["facts"]), tokens(now["kind"], now["facts"])
        problem = decision_problem(now["central"], name, old ^ new)
        if now["central"] == was["central"]:
            problems.append(f"{name}: its facts changed, with no new central decision")
        elif problem:
            problems.append(problem)
        else:
            notices.append(f"review the decision on {name}: {show(now['central'])}")
        for word in sorted(old - new):
            for path, lines in documents.items():
                for number, line in enumerate(lines, 1):
                    if names_token(word).search(line):
                        problems.append(f"{path}:{number}: still names {show(word)}, which {name} no longer has")
        for word in sorted(new - old):
            if not any(names_token(word).search(line) for lines in documents.values() for line in lines):
                problems.append(f"{name}: no document names {show(word)}")
    return problems, notices


def component(args):
    checkout = args.checkout
    local, declared = interfaces(checkout)
    entry = next((c for c in load(ROOT / INVENTORY)["components"] if c["id"] == local["component"]), None)
    if entry is None:
        raise Refused(f"{LOCAL}: the inventory at this pin has no component {show(local['component'])}")
    agents = checkout / "AGENTS.md"
    _, problem = check_block(read(agents) if agents.exists() else "", "AGENTS.md")
    problems, notices, stale = [problem] if problem else [], [], []
    for name in ("CLAUDE.md", ".claude/CLAUDE.md"):
        if (checkout / name).is_file() and not re.search(r"^@(\.\./)?AGENTS\.md\s*$", read(checkout / name), re.MULTILINE):
            problems.append(f"{name}: hides AGENTS.md from Claude Code; import it with a line @AGENTS.md")
    for name, interface in declared.items():
        facts = extract(checkout, name, interface)
        recorded = interface["facts"]
        if facts != recorded:
            problems.append(
                f"{name}: the public interface changed\n"
                + "".join(f"  - recorded {show(fact)}\n" for fact in recorded if fact not in facts)
                + "".join(f"  + now      {show(fact)}\n" for fact in facts if fact not in recorded)
                + "  Update the docs, then run agents/ecosystem.py record with --central <url> or --none <reason>."
            )
        elif problem := decision_problem(interface["central"], name, tokens(interface["kind"], facts)):
            if args.base is None:
                problems.append(problem)
        for stated in interface.get("states", []):
            value = entry["interfaces"][stated]["value"]
            if value not in facts:
                stale.append(f"{entry['id']}.{stated}: the inventory says {show(value)}, the code says {show(facts)}")
    problems += skill_problems(checkout)
    if args.base:
        more, notices = compare_with_base(checkout, args.base, local, declared)
        problems += more
    for line in notices:
        print(f"notice: {line}")
    for line in stale:
        print(f"{'failed' if args.beta else 'warning'}: {line}")
    for line in problems:
        print(f"failed: {line}")
    if problems or (stale and args.beta):
        return 1
    print(f"{entry['id']}: agrees")
    return 0


# The central repository


def links(text):
    prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    found = re.findall(r"\]\(([^)\s]+)\)", prose) + re.findall(r'(?:src|href)="([^"]+)"', prose)
    return [target for target in found if not re.match(r"[a-z]+:|#", target)]


def anchors(text):
    found = set()
    for heading in re.findall(r"^#+ +(.+?) *$", re.sub(r"```.*?```", "", text, flags=re.DOTALL), re.MULTILINE):
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).lower()
        found.add(re.sub(r"[^\w\- ]", "", plain).replace(" ", "-"))
    return found


def shape_problems(inventory):
    problems, seen = [], set()
    required = {"id", "name", "owner", "lifecycle", "repository", "interfaces"}
    for entry in inventory["components"]:
        name = entry.get("id")
        if not required <= set(entry) <= required | {"brief"}:
            problems.append(f"{INVENTORY}: {show(name)} has wrong keys: {show(sorted(set(entry) ^ required))}")
            continue
        repository = entry["repository"]
        for key in [name] + ([repository["id"], repository["name"]] if repository else []):
            if key in seen:
                problems.append(f"{INVENTORY}: {show(key)} is listed twice")
        seen.update([name] + ([repository["id"], repository["name"]] if repository else []))
        if entry["lifecycle"] not in LIFECYCLES or not entry["owner"]:
            problems.append(f"{INVENTORY}: {show(name)} needs an owner and a lifecycle from {', '.join(LIFECYCLES)}")
    public = {c["repository"]["name"] for c in inventory["components"] if c.get("repository")}
    for name, fact in facts_of(inventory):
        if set(fact) != {"value", "evidence", "stated_in"}:
            problems.append(f"{INVENTORY}: {name} needs exactly value, evidence and stated_in")
        elif {place["repository"] for place in [fact["evidence"], *fact["stated_in"]]} - public:
            problems.append(f"{INVENTORY}: {name} points at a repository the inventory doesn't list")
    return problems


def facts_of(inventory):
    for entry in inventory["components"]:
        for name, fact in entry.get("interfaces", {}).items():
            yield f"{entry['id']}.{name}", fact


def validate(_args):
    inventory = load(ROOT / INVENTORY)
    problems = shape_problems(inventory)
    if not problems:
        for name, fact in facts_of(inventory):
            for place in fact["stated_in"]:
                text = place["text"].replace("{value}", fact["value"])
                path = ROOT / place["path"]
                if place["repository"] == ".github" and (not path.is_file() or text not in read(path)):
                    problems.append(f"{place['path']}: doesn't say {show(text)}, as {name} requires")
    public = {c["repository"]["name"] for c in inventory["components"] if c.get("repository")}
    for name in files(ROOT):
        data = (ROOT / name).read_bytes()
        if b"\0" in data:
            continue
        text = data.decode("utf-8", "replace")
        for number, line in enumerate(text.splitlines(), 1):
            named = [m.rstrip(".-") for m in re.findall(r"(?<!orgs/)checkablelaw/([\w.-]*\w)", line)]
            named += re.findall(r"(?<![\w-])source-[a-z]{2}-[a-z][\w-]*", line)
            for repository in named:
                if repository not in public:
                    problems.append(f"{name}:{number}: names a repository the inventory doesn't list as public")
        if name.endswith(".md"):
            text = text.replace(f"{GITHUB}.github/blob/main/", "/")
            for target in links(text):
                path, _, anchor = target.partition("#")
                place = ROOT / path[1:] if path.startswith("/") else (ROOT / name).parent / path
                if not place.exists() or (anchor and place.suffix == ".md" and anchor not in anchors(read(place))):
                    problems.append(f"{name}: links to {show(target)}, which doesn't exist")
    problems += skill_problems(ROOT)
    for line in problems:
        print(f"failed: {line}")
    if not problems:
        print("the inventory, pages, links and skills agree")
    return 1 if problems else 0


def affected(args):
    base = git(ROOT, "rev-parse", "--verify", f"{args.base}^{{commit}}").strip()
    inventory = load(ROOT / INVENTORY)
    had = git(ROOT, "ls-tree", "--name-only", base, "--", INVENTORY, BRIEF).split()
    old_brief = git(ROOT, "show", f"{base}:{BRIEF}") if BRIEF in had else ""
    old_facts = dict(facts_of(json.loads(git(ROOT, "show", f"{base}:{INVENTORY}")))) if INVENTORY in had else {}
    new_brief, lines = read(ROOT / BRIEF), []
    for entry in inventory["components"]:
        changed = ["brief"] if entry.get("brief") and old_brief != new_brief else []
        for name, fact in facts_of({"components": [entry]}):
            if old_facts.pop(name, None) != fact:
                changed.append(name.partition(".")[2])
        if changed:
            lines.append(f"{entry['id']}: {', '.join(changed)} (owner {entry['owner']})")
    lines += [f"{name}: removed" for name in old_facts]
    print("\n".join(lines) or "no component is affected")
    if old_brief != new_brief:
        print("\nsync makes this change in each AGENTS.md, beside the new pin:")
        print(diff(old_brief, new_brief, f"{BRIEF}@{base}", BRIEF))
    return 0


def set_fact(args):
    inventory = load(ROOT / INVENTORY)
    fact = dict(facts_of(inventory)).get(args.fact)
    if fact is None:
        raise Refused(f"the inventory has no fact {show(args.fact)}")
    fact["value"] = args.value
    save(ROOT / INVENTORY, inventory)
    print(f"{args.fact}: set to {show(args.value)}; now run validate")
    return 0


# Reconciliation


def list_public():
    listing, page = [], 1
    headers = {"Accept": "application/vnd.github+json"}
    if token := os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    while True:
        url = f"https://api.github.com/orgs/checkablelaw/repos?type=public&per_page=100&page={page}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as answer:
                batch = json.load(answer)
        except (OSError, ValueError) as error:
            raise Refused(f"{url}: {error}") from None
        listing += [repository for repository in batch if repository.get("private") is False]
        if len(batch) < 100:
            return listing
        page += 1


def clone(name, folder):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_GLOBAL": os.devnull}
    command = ["git", "-c", "credential.helper=", "clone", "--quiet", "--depth=1", f"{GITHUB}{name}", str(folder / name)]
    done = subprocess.run(command, env=env, capture_output=True, text=True)
    if done.returncode:
        raise Refused(f"cloning {name}: {done.stderr.strip()}")


def repository_findings(inventory, listing):
    by_id, listed = {repository["id"]: repository for repository in listing}, set()
    for entry in inventory["components"]:
        if not (wanted := entry["repository"]):
            continue
        listed.add(wanted["id"])
        found = by_id.get(wanted["id"])
        actual = found and found["name"]
        if actual != wanted["name"]:
            yield f"{entry['id']}.repository", entry["owner"], wanted["name"], actual, f"correct the repository of {entry['id']} in {INVENTORY}"
        elif found["archived"] != (entry["lifecycle"] == "archived"):
            state = "archived" if found["archived"] else "active"
            yield f"{entry['id']}.lifecycle", entry["owner"], entry["lifecycle"], state, f"correct the lifecycle of {entry['id']} in {INVENTORY}"
    for repository in listing:
        if repository["id"] not in listed:
            yield f"unlisted.{repository['name']}", "unknown", None, repository["name"], f"add it to {INVENTORY}"


def content_findings(inventory, folder):
    owners = {c["id"]: c["owner"] for c in inventory["components"]}
    for name, fact in facts_of(inventory):
        owner, evidence = owners[name.partition(".")[0]], fact["evidence"]
        path = folder / evidence["repository"] / evidence["path"]
        found = re.search(evidence["pattern"], read(path), re.MULTILINE) if path.is_file() else None
        actual = found[1] if found else None
        if actual != fact["value"]:
            place = f"{evidence['repository']}/{evidence['path']}"
            repair = f"python3 agents/ecosystem.py set {name} {shlex.quote(actual)}" if actual else f"correct the evidence of {name} in {INVENTORY}: {place} no longer has it"
            yield name, owner, fact["value"], actual, repair
            continue
        for place in fact["stated_in"]:
            page = folder / place["repository"] / place["path"]
            text = place["text"].replace("{value}", fact["value"])
            if place["repository"] != ".github" and (not page.is_file() or text not in read(page)):
                yield f"{name}@{place['repository']}/{place['path']}", owner, text, None, f"correct {place['path']} in {place['repository']}, or stated_in"
    for entry in inventory["components"]:
        checkout = folder / entry["repository"]["name"] if entry["repository"] else None
        if checkout is None or not checkout.is_dir():
            continue
        if (checkout / "AGENTS.md").is_file() and find_block(read(checkout / "AGENTS.md"), "AGENTS.md"):
            pin, problem = check_block(read(checkout / "AGENTS.md"), "AGENTS.md")
            repair = f"python3 agents/ecosystem.py sync <checkout of {entry['repository']['name']}>"
            if problem:
                yield f"{entry['id']}.brief", entry["owner"], f"the brief at {pin}", "an edited section", repair
            elif stale := stale_pin(pin):
                print(f"notice: {entry['id']}: {stale}; repair: {repair}")
        if (checkout / ".agents/skills").is_dir():
            for problem in skill_problems(checkout):
                yield f"{entry['id']}.skills:{problem}", entry["owner"], "a reference that exists", None, f"correct it in {entry['repository']['name']}"


def reconcile(args):
    inventory = load(ROOT / INVENTORY)
    if problems := shape_problems(inventory):
        raise Refused("\n".join(problems))
    listing = load(args.repos) if args.repos else list_public()
    with tempfile.TemporaryDirectory() as scratch:
        folder = args.checkouts or Path(scratch)
        if not args.checkouts:
            wanted = {c["repository"]["name"] for c in inventory["components"] if c["repository"]}
            for name in sorted(wanted & {repository["name"] for repository in listing}):
                clone(name, folder)
        found = [*repository_findings(inventory, listing), *content_findings(inventory, folder)]
    tracked = {(item["key"], item["actual"]): item["url"] for item in inventory["follow_ups"]}
    new = 0
    for key, owner, expected, actual, repair in found:
        url = tracked.pop((key, actual), None)
        new += url is None
        print(
            f"{'tracked at ' + url if url else 'new'}: {key}: expected {show(expected)}, actual {show(actual)}, "
            f"owner {owner}\n  repair: {repair}"
        )
    for (key, _), url in tracked.items():
        print(f"resolved or changed: {key}: remove its follow-up {url} from {INVENTORY}")
    if not found and not tracked:
        print("the inventory agrees with the public repositories")
    return 1 if new or tracked or (args.beta and found) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True, metavar="<command>")

    def add(name, run, text):
        command = commands.add_parser(name, help=text, description=text)
        command.set_defaults(run=run)
        return command

    command = add("sync", sync, "write the shared section of a checkout's AGENTS.md")
    command.add_argument("checkout", type=Path)
    command.add_argument("--check", action="store_true", help="only compare the section with its own pin")
    command = add("component", component, "check a checkout's section, interface, documents and skills")
    command.add_argument("checkout", type=Path)
    command.add_argument("--base", help="the commit the change starts from")
    command.add_argument("--beta", action="store_true", help="fail when the inventory is outdated too")
    command = add("record", record, "record a changed interface with its central decision")
    command.add_argument("checkout", type=Path)
    choice = command.add_mutually_exclusive_group(required=True)
    choice.add_argument("--central", metavar="<url>", help="the .github pull request or commit")
    choice.add_argument("--none", metavar="<reason>", help="why no central change is needed")
    add("validate", validate, "check this repository's inventory, pages, links, names and skills")
    command = add("affected", affected, "show which components a central change affects")
    command.add_argument("--base", required=True)
    command = add("set", set_fact, "correct one fact in the inventory")
    command.add_argument("fact")
    command.add_argument("value")
    command = add("reconcile", reconcile, "compare the inventory with the public repositories")
    command.add_argument("--checkouts", type=Path, metavar="<dir>", help="read these checkouts instead of cloning")
    command.add_argument("--repos", type=Path, metavar="<file>", help="read this repository list instead of GitHub's")
    command.add_argument("--beta", action="store_true", help="fail on tracked follow-ups too")
    args = parser.parse_args()
    try:
        return args.run(args)
    except Refused as error:
        print(f"couldn't run: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
