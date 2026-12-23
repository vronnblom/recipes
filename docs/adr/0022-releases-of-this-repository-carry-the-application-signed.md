# 0022. Releases of this repository carry the application, signed by a key in a secret

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** the repository's owner
- **Supersedes:** none

## Context

[ADR 0021](0021-a-native-android-application-packs-the-recipes-and.md) makes the recipes an Android application. A reader has to get it onto a phone, and Android installs an update only when it is signed with the key of the application that is already there. So the application needs a place it is published at and a signing key. The key is a secret, and [SECURITY.md](../../SECURITY.md#what-must-never-be-committed) forbids committing one. It is the first secret this repository needs.

**How a reader gets the application.** The session read the rules below on Google's, GitHub's and F-Droid's own pages on 2026-12-23. The alternatives were:
- **Google Play.** Updates arrive by themselves. It costs 25 US dollars once and a government identity document. A new personal account runs a test with 12 testers for 14 days before its first release. Each release is reviewed, which can take seven days or longer. It asks for a page with a privacy policy and a form about data, though the application collects nothing, and for a newer Android to be targeted every year. The listing shows the owner's legal name, their country and an email address. Google holds the signing key. A second host would then publish the recipes and count who installs them, which goes beyond what [ADR 0005](0005-publish-from-a-public-repository-to-a-public.md) decides.
- **F-Droid.** It takes free software only, and builds and signs it itself. The [LICENSE](../../LICENSE) of this repository reserves all rights.
- **A file from this repository's releases.** It needs no new account, no fee and no review, and publishes nothing new about the owner. It never updates itself.

**Where the key is kept.** The alternatives were:
- **Only on the owner's computer.** No secret is on GitHub. Every release then depends on that one machine, on the Android tools installed there and on the owner running the build.
- **In a secret of this repository, with a copy of the owner's own.** A workflow signs, so a release can be made from any device. The key is then as safe as the owner's GitHub account and the workflow files.

**Google's developer verification.** Google is bringing in a rule that an Android phone installs an application only from a developer who has registered with Google. As read on 2026-12-23, it does not yet cover a file that a reader downloads. Google says it begins everywhere in January 2027 with seven application stores, and reaches every way of installing over several months. No date is given for a country in the EU. Once it covers a downloaded file, an application that is not registered installs only after the reader turns on a switch among the phone's developer options and waits 24 hours, or from a computer. Registering is free for up to 50 devices that the developer invites, and gives Google the developer's legal name and address. The full registration costs 25 US dollars and an identity document. Both give Google the application's identifier and the fingerprint of its key.

The pages that were read, each on its owner's site:
- Google Play's help for a developer account: [the fee and the identity document](https://support.google.com/googleplay/android-developer/answer/6112435), [the test before a first release](https://support.google.com/googleplay/android-developer/answer/14151465), [what a listing shows of a developer](https://support.google.com/googleplay/android-developer/answer/13628312) and [the review](https://support.google.com/googleplay/android-developer/answer/9859751);
- Android's pages on [developer verification](https://developer.android.com/developer-verification/guides), with its [questions and answers](https://developer.android.com/developer-verification/guides/faq) and the [registration for a few devices](https://developer.android.com/developer-verification/guides/limited-distribution);
- Android's page on [signing an application](https://developer.android.com/studio/publish/app-signing);
- F-Droid's [inclusion policy](https://f-droid.org/docs/Inclusion_Policy/).

## Decision

**Where the application is published**

- **The application is published as a file attached to a release of this repository on GitHub,** and nowhere else. A release is public, as everything committed is (ADR 0005).
- **It is not offered on Google Play, on F-Droid or in any other collection of applications.** Offering it in one is a new ADR, which also says how it stands to ADR 0005.
- **A release can be downloaded only while the repository is public.** The addendum to ADR 0005 lets the repository be private. While it is, no reader can get the application or an update.
- **Each release has a version that only rises,** and says what changed. The [CHANGELOG](../../CHANGELOG.md) is the home of what a release changed.
- **The site says where the application is.** A guide tells a reader how to install it, what the phone asks them to allow, and that it does not update itself.
- **An unfinished application is published as a pre-release,** which GitHub marks as one.

**Who makes a release**

- **The owner makes a release, by starting a workflow on GitHub by hand.** No push, no merge and no schedule makes one.
- **A release is built from `main`,** from a commit that the checks passed on.
- **No session makes a release,** starts the workflow, or is given the key.

**The signing key**

- **The owner makes the key on their own computer,** as a guide in this repository says. It is never made in a session, and never typed or pasted into one, into a pull request, an issue or a commit.
- **The key is kept in two places, and in no other:**
  - in the secrets of a GitHub environment of this repository, which only `main` may use;
  - in a copy of the owner's own, with its password, where the owner keeps their passwords.
- **Only the workflow that makes a release names that environment.** A workflow that runs for a pull request or a push never sees the key.
- **The job that holds the key runs no code of the build.** One job builds the application with no secret. A second job signs the file that the first one built, with Android's own signing tool, and attaches it to the release. So no library that the build downloads runs where the key is.
- **The actions that the signing job uses are pinned to a commit.**
- **A build that is no release is signed with a throwaway key, under another identifier.** It installs beside the released application and can never replace it. A pull request's checks make such a build.
- **The names of the secrets are documented.** Their values are nowhere but in the two places above.

**When the key is lost, or known to someone else**

- **A lost key ends the updates.** With both copies gone, no release can be installed over the application on a phone. The next release is signed with a new key. Its notes and the guide tell a reader to copy their list's link, uninstall the application and install the new one. The identifier stays.
- **A key that someone else may know is replaced in the same way,** and at once. Whoever holds it could sign a file that a phone takes as an update.
- **The owner's copy is what keeps a lost secret from being a lost key.** GitHub shows a secret to nobody, the owner among them.

**Google's developer verification**

- **The application is not registered with Google now.**
- **When the rule reaches a downloaded file where the application's readers are, the owner chooses:** to register, which gives Google their legal name and address, the identifier and the key's fingerprint, or to lead the readers through the phone's own switch. Google's pages are read on that day. Nothing is done on a memory of them.

This ADR adds to ADR 0005, and changes nothing that it decides: the site is published as before, by GitHub and no other host. So it supersedes none.

## Consequences

- **Easier:**
  - A reader needs no account, and nothing but a browser. A link to the release is enough.
  - The owner pays nothing, shows no identity document, and publishes nothing new about themselves.
  - A release is made from any device, in a few minutes, and needs no Android tools on the owner's computer.
  - The key never passes through a session, and no downloaded library runs beside it.
- **Harder:**
  - The application never updates itself, and it can't ask whether there is a release (ADR 0021). A reader learns of one from the owner, or by looking.
  - A reader allows their browser to install applications, and may be asked by Play Protect to have the file scanned. That scan is the phone's, and sends details of the file to Google.
  - Once Google's rule covers a downloaded file, the owner registers or each reader goes through the phone's switch and waits a day.
  - The repository has a secret. Whoever can change a workflow on `main`, or the settings of the environment, can sign a release. That is the owner, and every pull request the owner merges.
  - A key lost in both places costs every reader their installed application, and their list unless they copied its link.
  - Making the repository private takes the application away from every reader who has not installed it yet.
  - An old release stays on GitHub with what it packs, until the owner deletes it. A store's shelves that were taken away (ADR 0020) are still in it.
- **Must change together from now on:**
  - the release workflow, the names of the secrets, the guide to making a release and SECURITY.md;
  - the application's version, its release and the CHANGELOG;
  - where the application is published: this ADR, the guide to installing it, the README and the site's link to it.
- **What a later change could accidentally break:**
  - A step in the signing job that builds, installs or downloads something. It then runs beside the key.
  - Naming the environment in a workflow that a pull request starts. A change in a pull request could then read the key.
  - Printing a secret in a workflow's log, or writing the key to a file that is uploaded with the build.
  - A workflow that makes a release on every push to `main`. A release that nobody chose to make then reaches readers, and a half-finished change with it.
  - Committing a key "only for test builds". A reader can't tell it from the real one, and SECURITY.md forbids it.
  - Signing a build of a pull request with the real key. It could then replace the released application on a phone.
  - Deleting the owner's copy because "GitHub has it". GitHub gives no secret back.
  - Registering with Google, or uploading the application to Google Play or to F-Droid, without a new ADR.
