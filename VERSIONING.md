# Versioning

How Checkable Law numbers what it publishes. This policy holds for every repository, and a standard's own governance adds the rules for its text. [The release guide](RELEASING.md) says how a version gets published.

**A version marks a release. A commit marks progress.** If nobody needs a new build, there's no new version.

## What identifies what

Four kinds of things carry an identifier, and they change for different reasons:

| Kind | Identified by | Example | A new one appears when |
|---|---|---|---|
| Software: Engine, CLI, libraries, Actions, Benchmark, a Source's code | A [SemVer](https://semver.org) version, with a tag such as `v0.1.0` | Checkable CLI `0.1.0` | A release is published |
| Data: a Source package | The SHA-256 of its `source.json`, which lists the fingerprint of every other file in it | `sha256:` followed by 64 hexadecimal characters | Any byte in the package changes |
| A standard | Its edition, at an address that never changes | VLRS `0.1.0-beta.1` | The standard releases a new edition |
| The website and the guides | The commit that was deployed | A full commit hash | Every deployment |

None of them follows from another:

- A new snapshot of the law gets a new digest, not a new software version. A package also has a version number for people to read, but the digest decides whether two packages are the same.
- A new release of the CLI doesn't change a standard, and the shared beta doesn't renumber one.
- A tool names the editions it follows. `check --supports` prints them for Checkable CLI.
- A file format has a version in its name, such as `checkablelaw.source-manifest/0.1`. It changes when the format does.
- A law has editions of its own, named by its publisher, such as `2022-04-27_0`. They're never versions of ours.

## Before the beta

### Use commits to share progress

Refer to unreleased work by its full commit hash of 40 characters. A branch name moves, and a short hash can become ambiguous. This holds for a dependency between our own repositories, for a test result and for a workflow that uses one of our Actions:

```yaml
- uses: checkablelaw/actions/vlrs-check@<full commit>
```

Internal fixes, refactors and repeated trials need no version.

### Pick a number

| Version | Use it for |
|---|---|
| `0.0.1` | A new experiment that someone else has to install |
| `0.0.2`, `0.1.1` | A correction to a released version, when its users need a new build |
| `0.1.0` | The first version that someone else can use by itself |
| `0.2.0` and later minors | A meaningful new capability, or a contract that changed. A breaking change is allowed here, and the changelog says what to change |

For example, starting from a released `0.1.0`:

| Change | Next version |
|---|---|
| A crash on an empty file is fixed, and users hit it | `0.1.1` |
| A check passed something it should have refused, and now refuses it | `0.1.1`, and the release notes say so first |
| `check law` can read a new edition of VLRS | `0.2.0` |
| A field in the JSON output gets another name | `0.2.0` |
| Code moves between modules, and no answer changes | None. Use the commit |
| Tests, comments or the README change | None. Use the commit |

A number in a manifest such as `Cargo.toml` isn't a release. Only a tag with a published release is.

Never lower a published version, reuse its number or move its tag. A component that already has a release continues from there. Checkable CLI has released `0.1.0`, so it doesn't go back to `0.0.1`.

### Keep one current contract

Before the beta, each format or interface has one current contract. A contract is what others rely on: commands and options, output, exit codes, file formats, HTTP and MCP calls, and a library's public functions.

When it changes, update the consumers in our own repositories together with it and rebuild the fixtures. Don't add a reader, alias or fallback for an experiment that was replaced. Keep the old commit as evidence for comparison, not as something the code still supports.

This doesn't apply to a published edition of a standard. People may have cited it, so it stays available as released, and a tool says which editions it reads.

## The shared beta and 1.0.0

The software that takes part in the public beta gets the same version, `v1.0.0-beta.1`, on one tested set of commits. A part that isn't ready is left out, with the reason. Going there from any `0.x` version is fine, and nobody has to publish the versions in between.

- A correction to the beta is `v1.0.0-beta.2`, then `beta.3`. Parts that didn't change keep the version they have, and the new set names it.
- A beta may still break its contract. Depend on the exact version, not on a range.
- `v1.0.0` is released together too, once the contracts have held in use. It needs its own approval.

Standards, Source data and the website keep their own identifiers and don't get this number.

## After 1.0.0

Each repository then follows SemVer by itself:

| Change | Raises | Example from `1.0.0` |
|---|---|---|
| A fix that keeps the contract | Patch | `1.0.1` |
| A new option, field or supported edition that existing users can ignore | Minor | `1.1.0` |
| A removed option, a renamed field, another exit code or an edition that's no longer read | Major | `2.0.0` |

Versions of different repositories will then differ. Each release names the versions, editions and digests it was tested with.

## Tags

- Software gets an annotated tag, `v` followed by the version, on the reviewed commit. A tag never moves.
- A version with a suffix, such as `v1.0.0-beta.1`, is marked as a pre-release on GitHub.
- One tag covers all the Actions in [their repository](https://github.com/checkablelaw/actions). There's no moving tag such as `v1` while they're in alpha.
- A standard's edition is a folder of files that never change, such as [VLRS `0.1.0-beta.1`](https://github.com/checkablelaw/vlrs/tree/main/releases/0.1.0-beta.1). [VCRS](https://github.com/checkablelaw/vcrs/blob/main/GOVERNANCE.md#changes-and-versions) and [VLRS](https://github.com/checkablelaw/vlrs/blob/main/GOVERNANCE.md#changes-and-versions) say in their own governance which change raises which number.
