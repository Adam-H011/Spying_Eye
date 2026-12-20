# Security policy

Use the latest stable release. Older versions may lack fixes. This project makes no guaranteed support or response-time commitment.

## Report privately

Use [GitHub private vulnerability reporting](https://github.com/Adam-H011/Spying_Eye/security/advisories/new) when available. If disabled, ask the maintainer to enable it without including vulnerability details in public. Include affected versions, platform, impact and a minimal reproduction in a disposable profile. Omit tokens, private keys, personal details, audio and full configuration dumps.

## Installation and updates

The initial installer and the key it contains are trust decisions. Inspect the script from a trusted revision before running it. Use the installed updater for subsequent upgrades. It verifies signed metadata, the selected artifact digest and the candidate version. [Signing and recovery](docs/UPDATES.md) describes the trust model.

If verification fails, stop. Check the clock, certificate store and release URL. Keep TLS checks enabled. Report discrepancies privately. If a signing key may have leaked, suspend publishing, revoke access, review workflow history and arrange an independently trusted replacement key and bootstrap.

Pulse analyzes playback locally. Disable it with `spying-eye pulse off`. Daily version checks contact GitHub. `update --no-auto` disables installation while retaining checks.
