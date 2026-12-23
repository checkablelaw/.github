<img src="art/header.webp" width="840" alt="Checkable Law">

# Checkable Law

[Checkable Law](https://checkablelaw.org) publishes open standards and tools for legal claims that anyone can check: each standard publishes its text and its test vectors, so anyone can run the check again.

Checkable Law is an alpha platform. You can check a citation, a register or a seal today. VCRS and VLRS are drafts, SEAL 1.0 is released, and Findings and Benchmark show fictional examples only.

New here? [Run your first check](https://checkablelaw.org/docs/first-check) on a real citation of Dutch law, or start with [the documentation](https://checkablelaw.org/docs).

## Standards

| Standard | What it covers | Latest release |
|---|---|---|
| [VCRS](https://github.com/checkablelaw/vcrs) | How a claimant register shows who stands behind a collective action | [0.2.0-beta.1](https://github.com/checkablelaw/vcrs/tree/main/releases/0.2.0-beta.1), a draft for consultation |
| [VLRS](https://github.com/checkablelaw/vlrs) | Checkable citations of law, and references resolved against a date | [0.1.0-beta.1](https://github.com/checkablelaw/vlrs/tree/main/releases/0.1.0-beta.1), a draft for consultation |
| [SEAL](https://github.com/checkablelaw/seal) | How to show that a file existed no later than a given time. VCRS and VLRS rest on it | [1.0](https://github.com/checkablelaw/seal/blob/main/SPEC.md) |

## Tools

| Tool | What it does | Guide |
|---|---|---|
| [Checkable CLI](https://github.com/checkablelaw/cli) | `check`, one binary that checks law against VLRS, registers against VCRS and seals against SEAL | [Installation](https://checkablelaw.org/docs/installation) |
| [VCRS for PHP](https://github.com/checkablelaw/vcrs-php) | The PHP validator for VCRS | In [the documentation](https://checkablelaw.org/docs) |
| [VLRS check](https://github.com/checkablelaw/actions/tree/main/vlrs-check) | A GitHub Action that checks whether a project's reference faults match the format VLRS shares. In alpha | In [the documentation](https://checkablelaw.org/docs) |

A pass is not legal advice. [What a check proves](https://checkablelaw.org/docs/what-a-check-proves) sets out what it covers and what it doesn't.

[Steddle Group B.V.](https://steddle.com) hosts Checkable Law and is its first contributor. [The governance](https://github.com/checkablelaw/.github/blob/main/GOVERNANCE.md) says who decides, how to contribute and what Steddle holds for the project.
