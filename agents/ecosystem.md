## Shared rules of Checkable Law

This repository is one part of [Checkable Law](https://github.com/checkablelaw): open standards and tools for legal claims that anyone can check. These rules hold in every repository. Rules outside this section are this repository's own. Follow both, and the stricter one where they differ.

**Boundaries**

- A standard (VLRS, VCRS or SEAL) sets the rules. A tool implements them and never adds a rule of its own.
- A Source keeps one publisher's files byte for byte, reads them and writes an index of where each article is. The Engine answers from that index and those files, and checks for itself that a law it reads is well-formed XML.
- Make a change in the repository that owns the behaviour, and don't copy another repository's code or rules here.
- You don't need another checkout, an account or the network to follow this section.

**Evidence**

- Cite a law or ruling by its publisher and quote it as published, typos included.
- When a text isn't held or indexed, say that. Don't report it as absent.
- A passed citation check shows that the cited bytes match. It isn't legal advice, and it doesn't say what the law means.
- Report which checks you ran, on which commit, and which you didn't run.

**Changes**

- Change a rule or contract together with its test vector or fixture and the code that checks it.
- When a public command, contract, supported format, release or the repository's status changes, update the documents that name it. If the repository has `.agents/ecosystem.json`, record the change there with a link to the matching change in `checkablelaw/.github`, or the reason none is needed. A refactor with the same public behaviour needs neither.
- Never put a private repository's name, a private report or a secret in a public repository.

**Releases**

- Get a maintainer's approval before a version bump, tag, release, package, deployment or new required check. Finished work or a green check isn't approval.
- A released version of a standard never changes. A fix comes in the next version.

**Read more**

- [How to contribute](../CONTRIBUTING.md)
- [Who decides, and the rule on AI tools](../GOVERNANCE.md#tools)
- [How to report a vulnerability in private](../SECURITY.md)
- [How this section is updated and checked](README.md)
