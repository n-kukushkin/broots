# Security

broots is an Early Access version. Only the latest release and `main` are supported.

## Reporting

Use **Security → Report a vulnerability** on the GitHub page of this repository. If that button is missing, open an issue that says only "security contact needed", without details. Never attach real family data. We hope to answer within a week; one person maintains broots, so this is no promise. We name you in the release notes if you like. What happens then: [incidents](docs/INCIDENT_RESPONSE.md).

## What counts

- A program that shows, copies or sends data it promises to protect: a hidden person in a book, a write outside the chosen folder, a changed archive.
- A family file that makes a program run code, read other files or stop for ever.
- An instruction in `SKILL.md` or a guide that could make an agent harm its user, or that a document could abuse.
- A way to change a release, its files, or what `upstream` installs.

## In short

- **Your documents are data.** Programs never run what a file says, and they show hidden signs in a text instead of passing them on. Your agent can still be misled by a sentence in a scan or on a web page. Give it the rights you would give a stranger, and approve letters, payments and publishing yourself.
- **broots sends no letter and pays nothing.** Feedback goes to GitHub only as the text you have seen, after your yes. The few places that use the network are in [privacy](PRIVACY.md).
- **Releases are made on GitHub**, not on somebody's computer, and can be [checked](docs/SECURITY_ARCHITECTURE.md#check-a-release).
- **A withdrawn version says so:** `broots about --online` prints STOP, and which version to take.
- **Keep a copy:** `broots backup copy.zip`, then `broots backup --check copy.zip`. The file is not encrypted.

More: [what can go wrong, and who prevents it](docs/THREAT_MODEL.md) · [how broots is protected](docs/SECURITY_ARCHITECTURE.md).
