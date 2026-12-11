# Security

How to report a vulnerability in a Checkable Law standard or tool.

## Report it privately

Open the repository it concerns on GitHub, go to its Security tab and choose 'Report a vulnerability'. Only that repository's maintainers see the report. Don't open an issue, a pull request or a discussion about it, and don't post it anywhere else first.

## What counts

- A flaw in a tool, such as Checkable CLI, a validator or a checker, that makes a check pass where it should fail, or that lets crafted input run code, read files or exhaust the machine.
- A rule in a standard's text, schemas or vectors that lets a false claim pass its check: a citation that verifies against the wrong text, or a record that grades higher than its evidence.
- Two different values that share a fingerprint or a canonical form.

A wrong result that lets no false claim pass is a bug. Open an issue for it.

## What happens next

The maintainers answer in the private report, work out a fix there with you, and publish the advisory once the fix is released. A released version of a standard never changes, so its fix comes in the next version, and the advisory names every version affected. Say in your report whether and how you'd like to be credited.
