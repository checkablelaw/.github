# Shared rules for agents, and the checks on them

For maintainers: copy the shared rules into a repository, and check that documents still match the code they describe.

| File | What it holds |
|---|---|
| [`ecosystem.md`](ecosystem.md) | The rules `sync` copies into a repository's `AGENTS.md` |
| [`inventory.json`](inventory.json) | Each component, its owner, its documented interfaces and the pages that state them |
| [`ecosystem.py`](ecosystem.py) | The commands below. It needs git and Python 3.9 or later, and nothing else |

`python3 -m unittest agents/test_ecosystem.py` runs the tests, offline.

The inventory is public. A component without a public repository has `"repository": null` and only facts that a public page already states. `validate` fails on a repository name the inventory doesn't list, without printing that name.

## The section in AGENTS.md

`sync` copies `ecosystem.md` into a marked section under the title of a repository's `AGENTS.md`, with the commit it came from. It keeps every byte outside the markers. Nothing is fetched when an agent starts: the text is in the checkout.

```sh
python3 agents/ecosystem.py sync <checkout>
python3 agents/ecosystem.py sync <checkout> --check
```

The commit is the last one that changed `ecosystem.md` or `ecosystem.py`, so other commits here don't change it. Commit those files before you run `sync`. The commit must reach `main` unchanged: after a squash or rebase, run `sync` again. A reviewer reads the change between the old and new commit before merging a new one.

An `AGENTS.md` is enough for Claude Code 2.1.277 or later. Add a `CLAUDE.md` only when a session can't read `AGENTS.md`, or keep one that has rules of its own, and give it a line `@AGENTS.md`. [Claude Code's documentation](https://code.claude.com/docs/en/memory#agents-md) lists the cases.

## Check a change in a component

`.agents/ecosystem.json` in a component says where its public interface is, and holds the facts last recorded:

| Key | Meaning |
|---|---|
| `component` | Its `id` in the inventory |
| `docs` | The documents that must follow a change, as globs |
| `interfaces.<name>.kind` | `commands`, `contract`, `profiles`, `release` or `lifecycle` |
| `interfaces.<name>.files`, `.pattern` | Where the facts are. The pattern has one group |
| `interfaces.<name>.digest` | In place of those two: files whose every change counts |
| `interfaces.<name>.states` | The inventory facts whose values must be among these facts |
| `interfaces.<name>.facts`, `.central` | Written by `record` |

```sh
python3 agents/ecosystem.py component <checkout> --base <commit>
python3 agents/ecosystem.py record <checkout> --central <pull request or commit in checkablelaw/.github>
python3 agents/ecosystem.py record <checkout> --none "<reason that names the interface or what changed>"
```

`component` fails when:

- the facts in the code differ from the recorded ones, or changed without a new decision
- a document still names something that's gone, or no document names something new
- a skill points at a file that doesn't exist, or lacks a description or its folder's name
- the section is missing or was edited by hand, or its commit moves back
- a `CLAUDE.md` doesn't import `AGENTS.md`

A refactor that leaves the facts alone passes. An outdated inventory entry is a warning, so neither repository has to merge first. With `--beta` it fails.

The check only sees that a decision was written down. The reviewer judges whether the reason holds and the text is right.

## Check a change in this repository

```sh
python3 agents/ecosystem.py validate
python3 agents/ecosystem.py affected --base <commit>
```

`validate` checks the inventory, the facts that pages here state, links, private names and skills. To have a page's claim checked, add the page and its exact text to the fact's `stated_in`, with `{value}` in place of the value. `affected` lists the components a change touches and shows what `sync` will change.

## Compare with the public repositories

CI runs this after every push to `main` and every week:

```sh
python3 agents/ecosystem.py reconcile
```

`reconcile` compares the inventory with the public repositories. It reports each difference with the expected and actual value, the owner and the repair, and also a repository that is missing, renamed, archived or not listed. It opens no issue. Once one exists, add `{"key", "actual", "url"}` to `follow_ups`: the same difference is then reported as tracked and no longer fails. `--beta` fails on tracked differences too. An older commit in a section is a notice and never fails.

A component without a public repository runs `component --beta` against `main` here on its own schedule.

## In CI

Every job has read access only and uses no stored secret. `reconcile` gets the token GitHub makes for each job, to list the public repositories, and never runs on a pull request.
