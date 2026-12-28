<img src="art/header.webp" width="840" alt="Checkable Law">

# Checkable Law

[Checkable Law](https://checkablelaw.org) publishes open standards and tools for legal claims that anyone can check.

Checkable Law is an alpha platform. You can check a citation, a register or a seal today. VCRS, VLRS and CLFS are drafts, and SEAL 1.0 is released. [Findings](https://checkablelaw.org/findings) shows a fictional example only, and you can't report a fault yet.

New here? [Run your first check](https://checkablelaw.org/docs/first-check) on a real citation of Dutch law, or start with [the documentation](https://checkablelaw.org/docs).

## Standards

| Standard | What it covers | Latest release |
|---|---|---|
| [VCRS](https://github.com/checkablelaw/vcrs), Verified Claimant Register Standard | How a claimant register shows who stands behind a collective action | [0.2.0-beta.1](https://checkablelaw.org/standards/vcrs/versions), a draft for consultation |
| [VLRS](https://github.com/checkablelaw/vlrs), Verified Legal Reference Standard | Checkable citations of law, and references resolved against a date | [0.1.0-beta.1](https://checkablelaw.org/standards/vlrs/versions), a draft for consultation |
| [SEAL](https://github.com/checkablelaw/seal), Standard for Evidence Anchoring and Linking | How to show that a file existed no later than a given time. VCRS and VLRS rest on it | [1.0](https://github.com/checkablelaw/seal/blob/main/SPEC.md) |
| [CLFS](https://github.com/checkablelaw/clfs), Checkable Law Finding Standard | A proposed format for exchanging reports about faults in published law | None yet, a draft for comment |

## Tools

| Tool | What it does | Guide |
|---|---|---|
| [Checkable CLI](https://github.com/checkablelaw/cli) | `check`, one binary that checks law against VLRS, registers against VCRS and seals against SEAL | [Installation](https://checkablelaw.org/docs/installation) |
| [VCRS for PHP](https://github.com/checkablelaw/vcrs-php) | The PHP validator for VCRS | [VCRS for PHP](https://checkablelaw.org/docs/vcrs-php) |
| [GitHub Actions](https://github.com/checkablelaw/actions) | Checks in your repository's workflow. [VLRS check](https://github.com/checkablelaw/actions/tree/main/vlrs-check) tests whether a project's reference faults match the format VLRS shares. In alpha | [GitHub Actions](https://checkablelaw.org/docs/github-actions) |
| [Benchmark](https://github.com/checkablelaw/benchmark) | Tests how tools look up and cite the law of a given day, with made-up cases only. In alpha | [Try example claims](https://checkablelaw.org/benchmark) |

A pass is not legal advice. [What a check proves](https://checkablelaw.org/docs/what-a-check-proves) sets out what it covers and what it doesn't.

[Steddle Group B.V.](https://steddle.com) hosts Checkable Law and is its first contributor. [The governance](https://github.com/checkablelaw/.github/blob/main/GOVERNANCE.md) says who decides, how to contribute and what Steddle holds for the project.
