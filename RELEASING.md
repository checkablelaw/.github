# Releasing

How a version of Checkable Law software or a Source package gets published. [The versioning policy](VERSIONING.md) says which number it gets. A standard's edition follows that standard's own governance.

**Nobody tags, publishes, deploys or makes a repository public without a maintainer's approval for that exact commit.** A version bump or a new required check also needs a maintainer's approval first. While Steddle is the steward, [the governance](GOVERNANCE.md), a draft, leaves that decision with Steddle. A green check isn't an approval.

## The order

1. [Freeze the candidate](#1-freeze-the-candidate) in a manifest.
2. [Check the candidate](#2-check-the-candidate) from a clean machine.
3. [Have someone else repeat it](#3-have-someone-else-repeat-it).
4. [Check rights, history and security](#4-check-rights-history-and-security).
5. [Prepare the way back](#5-prepare-the-way-back).
6. [Ask for approval](#6-ask-for-approval) of the exact manifest.
7. [Publish](#7-publish).
8. [Check what the public gets](#8-check-what-the-public-gets).

A changed candidate is a new candidate. Freeze it again and repeat every check the change can affect. The reviewer in step 3 always checks the final commit.

## 1. Freeze the candidate

Write one row for each repository or service in the release. A release of one repository has one row, plus the versions it was tested with. For a shared release, also list every part that's left out, with the reason. After the first shared beta, a part that didn't change keeps its version, unless it moves to its stable `v1.0.0`.

| Field | What to write |
|---|---|
| Part and owner | The repository or service, and who answers for it |
| Included or left out | With the reason when it's left out |
| Version | The number it will get, and the version it replaces |
| Commit | The full hash of 40 characters |
| Data digest | For a Source package, the SHA-256 of `source.json` |
| Tested with | The exact version, edition, commit or digest of every other part |
| Promise | What a user can do with it, in one or two sentences |
| Known limits | What it can't do, or does wrong |
| Evidence | A link to the results of steps 2, 3 and 4 for this commit |
| Way back | The version a user can return to, and how |

Say for each result who has seen it: only its author, a reviewer in private, or anyone in public. Don't put a link to private evidence in public release notes.

## 2. Check the candidate

- [ ] The version in the code, the lockfile, the changelog and the documentation agree.
- [ ] The changelog describes each breaking change and the steps to migrate, or says there is none.
- [ ] If the package already has a stable `v1.0.0`, a breaking change raises the major version.
- [ ] Every change since the previous release that needs an independent review under [the rules for `main`](VERSIONING.md#how-changes-reach-main) has had one. For a first release, that covers every change so far. The manifest's evidence names the commit and the reviewer. If a review is missing, get it before the release.
- [ ] Every CI job that ran on this commit passed, and no [required test](VERSIONING.md#ci-before-the-beta) is missing, cancelled or skipped. Only a conditional retry that isn't needed, because CI has already passed, may be skipped.
- [ ] Every command in the repository's README and contributing guide works in a new clone of this commit.
- [ ] The files people will download were built from this commit, and each has a SHA-256.
- [ ] A clean machine can install it by following the public guide, without files from an earlier build.
- [ ] The main task works, and a case that must fail does fail. For a citation: a correct one passes, and the same one cut off a byte early is refused.
- [ ] It works with the exact versions the manifest names.
- [ ] You know what pushing the tag starts. Read the workflows that run on a tag before you push one.

## 3. Have someone else repeat it

- [ ] Someone who didn't write the change repeats the install and the main task on the exact commit, starting from the guide.
- [ ] They record the commit, the system, the commands, the results and every place where they needed help.
- [ ] If an AI model did the review, the record names the model.

A second run by the author doesn't count as an independent check. A beta needs this step too, even when its changes went to `main` without a pull request.

## 4. Check rights, history and security

- [ ] The repository has a licence, and the notices name everything that comes from elsewhere.
- [ ] For each publisher's file, the record says whether we may keep it and whether we may pass it on. **When passing it on is `unknown`, the file isn't published.** Permission from a maintainer doesn't replace the publisher's terms.
- [ ] The history and the files hold no secret, personal data or private material.
- [ ] No known fault lets a false claim pass a check, unless the release is the one that fixes it.
- [ ] Private vulnerability reporting is on.

## 5. Prepare the way back

- [ ] The previous version can still be installed, and someone has tried it with this candidate's data.
- [ ] An upgrade that fails leaves the working version in place.
- [ ] For a first release there's no earlier version. Say what a user has to remove instead.

## 6. Ask for approval

Give the approver the manifest, the results and the open points. The approval names the commit, the version and what may be published: a tag, a package, a repository or a deployment. Permission for one doesn't cover another.

## 7. Publish

1. Put an annotated tag on the approved commit.
2. Publish the files that were checked, with their SHA-256. If a workflow builds them again after the tag, step 8 has to check the new files.
3. Write the release notes: what changed, how to upgrade, which versions it was tested with, and the known limits.
4. Mark a version with a suffix, such as `v1.0.0-beta.1`, as a pre-release.

Never replace a published file. When publishing stops halfway, find out what is already public before you try again.

## 8. Check what the public gets

Do this signed out, on a machine that hasn't seen the candidate:

- [ ] The tag points at the approved commit.
- [ ] Every file downloads and has the published SHA-256.
- [ ] The guide installs this version, and the main task and the case that must fail give the expected results.
- [ ] The links in the release notes, the README and the guides work.
- [ ] The website and [the organisation's page](https://github.com/checkablelaw) name this version.

The release is finished when the public results match the manifest.

## When a release is wrong

Don't move the tag or replace the files. People may already have them, and their fingerprints would stop matching.

1. Mark the release as withdrawn at the top of its notes. Say what's wrong, who is affected and which version to use.
2. Send users back to the version the manifest names.
3. Publish the correction under a new number, through every step above.

If the fault lets a false claim pass, handle it as a vulnerability first: [the security policy](SECURITY.md) says how.

## Test the list without releasing

Steps 1 to 6 change nothing in public, so you can run them on any commit. Stop before step 7: don't create a tag, not even to try, because pushing one can start a release. Write "not done" next to a check you couldn't do, and "doesn't apply", with the reason, next to one that has no subject in this release.
