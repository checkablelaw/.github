<picture>
  <source media="(prefers-color-scheme: dark)" srcset="art/readme-banner-dark.png">
  <img src="art/readme-banner-light.png" alt="Checkable Law: Open standards for legal claims anyone can check. Who stands behind a claim and what the law said that day, each with a fingerprint and a free checker." width="1600">
</picture>

# Checkable Law

[Checkable Law](https://checkablelaw.org) publishes open standards and tools for legal claims that anyone can check: each standard publishes its text and its test vectors, so anyone can run the check again.

Standards:

- [VCRS](https://vcrs.org): how a claimant register shows who stands behind a collective action. Source: [checkablelaw/vcrs](https://github.com/checkablelaw/vcrs).
- [VLRS](https://vlrs.org): checkable citations of law, and references resolved against a date. Source: [checkablelaw/vlrs](https://github.com/checkablelaw/vlrs).
- [Seal](https://github.com/checkablelaw/seal): the fingerprint, canonical JSON and statement that VCRS and VLRS rest on.

Tools:

- [Checkable CLI](https://github.com/checkablelaw/checkable-cli): `check`, one binary that checks law against VLRS, registers against VCRS and seals against Seal.
- [VCRS for PHP](https://github.com/checkablelaw/vcrs-php): the PHP validator for VCRS.

[Steddle Group B.V.](https://steddle.com) hosts Checkable Law and is its first contributor. [The governance](https://github.com/checkablelaw/.github/blob/main/GOVERNANCE.md) says who decides, how to contribute and what Steddle holds for the project.
