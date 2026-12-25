"""Runs ecosystem.py as a command against scratch repositories. No test uses the network."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = "# Tool\n\nLocal intro.\n\n## Rules\n\n- Keep  two spaces, and no newline at the end."
USAGE = 'const USAGE: &str = "usage: tool find --package <dir>\n       tool list --store <dir>";\n'
SKILL = "---\nname: finding\ndescription: Use when finding.\n---\n\nRun `scripts/find.sh`, then read [the guide](../../../docs/guide.md).\n"


def git(root, *args):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    for who in ("AUTHOR", "COMMITTER"):
        env[f"GIT_{who}_NAME"] = env[f"GIT_{who}_EMAIL"] = "test@example.org"
    done = subprocess.run(["git", "-C", str(root), *args], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def commit(root):
    if not (root / ".git").exists():
        git(root, "init", "-q", "-b", "main")
    git(root, "add", "--all")
    git(root, "commit", "-q", "--allow-empty", "-m", "Change")
    return git(root, "rev-parse", "HEAD")


def write(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text if isinstance(text, str) else json.dumps(text, indent=2) + "\n")


def replace(root, name, old, new):
    text = (root / name).read_text()
    assert old in text, f"{old!r} isn't in {name}"
    (root / name).write_text(text.replace(old, new))


def fact(value, repository, path, pattern, stated_in=()):
    return {
        "value": value,
        "evidence": {"repository": repository, "path": path, "pattern": pattern},
        "stated_in": list(stated_in),
    }


class Scratch(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.central = self.dir / "central"
        self.tool = self.dir / "tool"
        self.inventory = {
            "format": "checkablelaw.ecosystem-inventory/0.1-draft",
            "components": [
                {
                    "id": "github", "name": "Shared rules", "owner": "Steddle", "lifecycle": "active",
                    "repository": {"id": 1, "name": ".github"}, "interfaces": {},
                },
                {
                    "id": "seal", "name": "SEAL", "owner": "Steddle", "lifecycle": "active",
                    "repository": {"id": 2, "name": "seal"},
                    "interfaces": {
                        "release": fact("1.0", "seal", "SPEC.md", r"Seal (\S+), specification", [
                            {"repository": ".github", "path": "profile/README.md", "text": "SEAL {value} is released"}
                        ])
                    },
                },
                {
                    "id": "tool", "name": "Tool", "owner": "Steddle", "lifecycle": "active",
                    "repository": None, "brief": True,
                    "interfaces": {"index": fact("tool/index@1", "seal", "SPEC.md", r"reads (tool/index@\d+)")},
                },
            ],
            "follow_ups": [],
        }
        write(self.central, {
            "agents/ecosystem.md": "## Shared brief\n\nRead [the governance](../GOVERNANCE.md).\n",
            "agents/inventory.json": self.inventory,
            "GOVERNANCE.md": "# Governance\n\n## Tools\n",
            "profile/README.md": "SEAL 1.0 is released. [Tools](../GOVERNANCE.md#tools)\n",
        })
        shutil.copy(HERE / "ecosystem.py", self.central / "agents/ecosystem.py")
        commit(self.central)
        write(self.tool, {
            "AGENTS.md": LOCAL,
            "src/main.rs": USAGE + 'fn main() { helper("one") }\nconst FORMATS: [&str; 1] = ["tool/index@1"];\n',
            "docs/guide.md": "Run `tool find --package data` or `tool list --store s`. It reads `tool/index@1`.\n",
            "scripts/find.sh": "true\n",
            ".agents/skills/finding/SKILL.md": SKILL,
            ".agents/ecosystem.json": {
                "component": "tool",
                "docs": ["AGENTS.md", "docs/*.md", ".agents/skills/**/*.md"],
                "interfaces": {
                    "commands": {
                        "kind": "commands", "files": ["src/main.rs"],
                        "pattern": r"(?:usage: |^ +)(tool [a-z]+ [^\n\"]*)", "facts": [], "central": "",
                    },
                    "indexes": {
                        "kind": "profiles", "files": ["src/*.rs"], "pattern": r"\"(tool/index@\d+)\"",
                        "states": ["index"], "facts": [], "central": "",
                    },
                },
            },
        })
        commit(self.tool)
        self.run_tool("sync", self.tool)
        self.run_tool("record", self.tool, "--none", "commands and indexes are recorded for the first time")
        self.base = commit(self.tool)

    def run_tool(self, *args, code=0):
        done = subprocess.run(
            [sys.executable, "-I", str(self.central / "agents/ecosystem.py"), *map(str, args)],
            capture_output=True, text=True, cwd=self.dir,
        )
        output = done.stdout + done.stderr
        self.assertEqual(done.returncode, code, output)
        return output

    def component(self, code=0):
        return self.run_tool("component", self.tool, "--base", self.base, code=code)


class Sync(Scratch):
    def test_block_goes_under_the_title_and_every_local_byte_stays(self):
        text = (self.tool / "AGENTS.md").read_text()
        pin = git(self.central, "rev-parse", "HEAD")
        start, end = text.index("<!-- checkablelaw:ecosystem:start"), text.index("ecosystem:end -->") + 17
        self.assertEqual(text[:start], "# Tool\n\n")
        self.assertEqual(text[:start] + text[end:].removeprefix("\n\n"), LOCAL)
        self.assertIn(f"commit={pin} ", text)
        self.assertIn(f"https://github.com/checkablelaw/.github/blob/{pin}/GOVERNANCE.md", text)

    def test_second_sync_changes_nothing_even_after_an_unrelated_central_commit(self):
        before = (self.tool / "AGENTS.md").read_bytes()
        write(self.central, {"README.md": "Unrelated.\n"})
        commit(self.central)
        self.assertIn("unchanged", self.run_tool("sync", self.tool))
        self.assertEqual((self.tool / "AGENTS.md").read_bytes(), before)

    def test_new_brief_replaces_the_block_and_keeps_later_local_edits(self):
        replace(self.tool, "AGENTS.md", "Local intro.", "Edited intro.")
        replace(self.central, "agents/ecosystem.md", "Shared brief", "New brief")
        commit(self.central)
        self.assertIn("stale pin", self.run_tool("sync", self.tool, "--check"))
        self.run_tool("sync", self.tool)
        text = (self.tool / "AGENTS.md").read_text()
        self.assertIn("New brief", text)
        self.assertNotIn("Shared brief", text)
        self.assertIn(LOCAL.removeprefix("# Tool\n\n").replace("Local intro", "Edited intro"), text)

    def test_edited_block_fails_with_a_diff_and_is_not_written(self):
        replace(self.tool, "AGENTS.md", "## Shared brief", "## Hand edit")
        before = (self.tool / "AGENTS.md").read_bytes()
        output = self.run_tool("sync", self.tool, "--check", code=1)
        self.assertIn("-## Hand edit", output)
        self.assertIn("+## Shared brief", output)
        self.assertEqual((self.tool / "AGENTS.md").read_bytes(), before)

    def test_broken_markers_and_an_uncommitted_brief_are_refused(self):
        before = (self.tool / "AGENTS.md").read_text()
        (self.tool / "AGENTS.md").write_text(before.replace("<!-- checkablelaw:ecosystem:end -->", ""))
        self.run_tool("sync", self.tool, code=2)
        (self.tool / "AGENTS.md").write_text(before)
        replace(self.central, "agents/ecosystem.md", "Shared", "Draft")
        self.assertIn("commit", self.run_tool("sync", self.tool, code=2))


class Component(Scratch):
    def test_internal_refactor_passes(self):
        replace(self.tool, "src/main.rs", 'helper("one")', 'renamed_helper("two")')
        self.component()

    def test_renamed_flag_needs_docs_and_a_central_decision(self):
        replace(self.tool, "src/main.rs", "find --package", "find --source")
        output = self.component(code=1)
        self.assertIn('"tool find --package <dir>"', output)
        self.assertIn('"tool find --source <dir>"', output)
        self.run_tool("record", self.tool, "--none", "Nothing changes elsewhere", code=2)
        self.run_tool("record", self.tool, "--none", "--source is only documented in this repository")
        output = self.component(code=1)
        self.assertIn('docs/guide.md:1: still names "--package"', output)
        self.assertIn('no document names "--source"', output)
        replace(self.tool, "docs/guide.md", "--package", "--source")
        self.component()

    def test_recorded_facts_without_a_new_decision_fail(self):
        replace(self.tool, "src/main.rs", "list --store", "list --folder")
        replace(self.tool, "docs/guide.md", "--store", "--folder")
        replace(self.tool, ".agents/ecosystem.json", "list --store", "list --folder")
        self.assertIn("no new central decision", self.component(code=1))

    def test_new_profile_passes_with_docs_and_a_linked_central_change(self):
        replace(self.tool, "src/main.rs", '["tool/index@1"]', '["tool/index@1", "tool/index@2"]')
        self.assertIn('"tool/index@2"', self.component(code=1))
        self.run_tool("record", self.tool, "--central", "https://example.org/pull/7", code=2)
        self.run_tool("record", self.tool, "--central", "https://github.com/checkablelaw/.github/pull/7")
        self.assertIn('no document names "tool/index@2"', self.component(code=1))
        replace(self.tool, "docs/guide.md", "`tool/index@1`", "`tool/index@1` and `tool/index@2`")
        self.component()

    def test_dropping_an_interface_fails(self):
        path = self.tool / ".agents/ecosystem.json"
        local = json.loads(path.read_text())
        del local["interfaces"]["indexes"]
        path.write_text(json.dumps(local))
        self.assertIn("indexes", self.component(code=1))

    def test_outdated_central_entry_warns_and_blocks_only_beta(self):
        replace(self.central, "agents/inventory.json", "tool/index@1", "tool/index@0")
        self.assertIn('"tool/index@0"', self.component())
        self.run_tool("component", self.tool, "--beta", code=1)

    def test_broken_skill_references_fail(self):
        (self.tool / "scripts/find.sh").unlink()
        self.assertIn("scripts/find.sh", self.component(code=1))
        write(self.tool, {"scripts/find.sh": "true\n"})
        replace(self.tool, ".agents/skills/finding/SKILL.md", "docs/guide.md", "docs/gone.md")
        self.assertIn("docs/gone.md", self.component(code=1))

    def test_claude_file_must_import_agents_file(self):
        write(self.tool, {"CLAUDE.md": "Only this.\n"})
        self.assertIn("@AGENTS.md", self.component(code=1))
        write(self.tool, {"CLAUDE.md": "@AGENTS.md\n\nOnly this.\n"})
        self.component()

    def test_pin_never_moves_back(self):
        old = (self.tool / "AGENTS.md").read_text()
        replace(self.central, "agents/ecosystem.md", "Shared brief", "New brief")
        commit(self.central)
        self.run_tool("sync", self.tool)
        self.assertIn("review the new pin", self.component())
        self.base = commit(self.tool)
        (self.tool / "AGENTS.md").write_text(old)
        self.assertIn("moves back", self.component(code=1))


class Central(Scratch):
    def test_valid_and_central_only_update_shows_affected_components_and_diff(self):
        self.run_tool("validate")
        base = git(self.central, "rev-parse", "HEAD")
        self.assertIn("no component", self.run_tool("affected", "--base", base))
        replace(self.central, "agents/ecosystem.md", "Shared brief", "New brief")
        commit(self.central)
        output = self.run_tool("affected", "--base", base)
        self.assertIn("tool: brief", output)
        self.assertIn("-## Shared brief", output)
        self.assertIn("+## New brief", output)
        self.assertEqual(output, self.run_tool("affected", "--base", base))
        self.run_tool("validate")

    def test_changed_fact_names_its_component_and_stale_page(self):
        base = git(self.central, "rev-parse", "HEAD")
        self.run_tool("set", "seal.release", "1.1")
        self.assertIn('profile/README.md: doesn\'t say "SEAL 1.1 is released"', self.run_tool("validate", code=1))
        self.assertIn("seal: release", self.run_tool("affected", "--base", base))

    def test_unlisted_repository_names_never_pass(self):
        for name in ("checkablelaw/" + "hidden", "source-" + "xx-hidden"):
            write(self.central, {"notes.md": f"See {name}.\n"})
            self.assertIn("notes.md:1", self.run_tool("validate", code=1))
        write(self.central, {"notes.md": "See checkablelaw/seal.\n"})
        self.run_tool("validate")

    def test_component_without_a_public_repository_stays_nameless(self):
        path = self.central / "agents/inventory.json"
        self.inventory["components"][2]["visibility"] = "private: tool-repo"
        write(self.central, {"agents/inventory.json": self.inventory})
        self.assertIn("visibility", self.run_tool("validate", code=1))
        self.assertTrue(path.exists())

    def test_broken_links_and_anchors_fail(self):
        write(self.central, {"notes.md": "[a](GONE.md) [b](GOVERNANCE.md#gone) [c](GOVERNANCE.md#tools)\n"})
        output = self.run_tool("validate", code=1)
        self.assertIn("GONE.md", output)
        self.assertIn("GOVERNANCE.md#gone", output)
        self.assertNotIn("#tools", output)


class Reconcile(Scratch):
    def setUp(self):
        super().setUp()
        self.public = self.dir / "public"
        write(self.public / "seal", {"SPEC.md": "Seal 1.0, specification. It reads tool/index@1.\n"})
        self.listing = [{"id": 1, "name": ".github", "archived": False}, {"id": 2, "name": "seal", "archived": False}]

    def reconcile(self, *args, code=0):
        write(self.dir, {"repos.json": self.listing})
        return self.run_tool(
            "reconcile", "--checkouts", self.public, "--repos", self.dir / "repos.json", *args, code=code)

    def test_agreement_passes(self):
        self.reconcile("--beta")

    def test_outdated_entry_reports_values_owner_and_a_repair_that_works(self):
        replace(self.public / "seal", "SPEC.md", "Seal 1.0", "Seal 1.1")
        output = self.reconcile(code=1)
        for part in ("seal.release", 'expected "1.0"', 'actual "1.1"', "owner Steddle"):
            self.assertIn(part, output)
        repair = output.split("repair: python3 agents/ecosystem.py ")[1].splitlines()[0]
        self.run_tool(*repair.split())
        self.reconcile("--beta")

    def test_wrong_value_is_one_finding_and_a_stale_page_another(self):
        write(self.public / "seal", {"README.md": "This is SEAL 1.0.\n"})
        page = {"repository": "seal", "path": "README.md", "text": "This is SEAL {value}."}
        self.inventory["components"][1]["interfaces"]["release"]["stated_in"].append(page)
        write(self.central, {"agents/inventory.json": self.inventory})
        self.reconcile("--beta")
        replace(self.public / "seal", "SPEC.md", "Seal 1.0", "Seal 1.1")
        replace(self.public / "seal", "README.md", "SEAL 1.0", "SEAL 1.1")
        self.assertEqual(self.reconcile(code=1).count("repair:"), 1)
        self.run_tool("set", "seal.release", "1.1")
        self.reconcile("--beta")
        replace(self.public / "seal", "README.md", "SEAL 1.1", "SEAL 1.0")
        self.assertIn('seal.release@seal/README.md: expected "This is SEAL 1.1."', self.reconcile(code=1))

    def test_tracked_follow_up_is_reported_once_and_still_blocks_beta(self):
        replace(self.public / "seal", "SPEC.md", "Seal 1.0", "Seal 1.1")
        url = "https://github.com/checkablelaw/.github/issues/3"
        self.inventory["follow_ups"] = [{"key": "seal.release", "actual": "1.1", "url": url}]
        write(self.central, {"agents/inventory.json": self.inventory})
        output = self.reconcile()
        self.assertEqual(output.count("seal.release: expected"), 1)
        self.assertIn(url, output)
        self.reconcile("--beta", code=1)
        replace(self.public / "seal", "SPEC.md", "Seal 1.1", "Seal 1.2")
        self.assertIn('actual "1.2"', self.reconcile(code=1))
        replace(self.public / "seal", "SPEC.md", "Seal 1.2", "Seal 1.0")
        self.assertIn("resolved", self.reconcile(code=1))

    def test_renamed_missing_archived_and_unlisted_repositories(self):
        self.listing[1]["name"] = "seal-spec"
        self.assertIn('actual "seal-spec"', self.reconcile(code=1))
        self.listing[1] = {"id": 9, "name": "extra", "archived": False}
        output = self.reconcile(code=1)
        self.assertIn('expected "seal", actual null', output)
        self.assertIn('actual "extra"', output)
        self.listing[1] = {"id": 2, "name": "seal", "archived": True}
        self.assertIn('actual "archived"', self.reconcile(code=1))

    def test_stale_pin_alone_never_blocks_but_a_hand_edit_does(self):
        shutil.copy(self.tool / "AGENTS.md", self.public / "seal/AGENTS.md")
        replace(self.central, "agents/ecosystem.md", "Shared brief", "New brief")
        commit(self.central)
        self.assertIn("stale pin", self.reconcile("--beta"))
        replace(self.public / "seal", "AGENTS.md", "## Shared brief", "## Hand edit")
        self.assertIn("seal.brief", self.reconcile("--beta", code=1))


if __name__ == "__main__":
    unittest.main()
