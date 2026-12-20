# Maintaining signed releases

The workflow builds the Linux x64 executable, Windows x64 executable and Python zip app. The tag job prepares a **draft** for review. Publishing remains manual. The source checkout includes only the public modulus. The private key must stay outside the checkout.

## One-time setup

Use an RSA-3072 key with exponent 65537 dedicated to Spying Eye. From a trusted machine outside the checkout, generate it in a private directory if you do not have one.

```sh
umask 077
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out release.pem
openssl rsa -in release.pem -noout -modulus | cut -d= -f2
```

1. Store only the 768 hex digits from the second command in the GitHub Actions repository variable `UPDATE_RSA_MODULUS`. The build embeds this public value in every artifact.
2. Store the complete unencrypted PEM as the Actions secret `UPDATE_RSA_PRIVATE_KEY`. Restrict release tags and workflow edits to trusted maintainers. Keep an offline backup of the key. Never commit it or share it in logs.
3. Keep this key stable. A new public key requires a trusted migration for existing users. Local maintainers can run `python tools/release.py pin` with the same public environment variable before building from source. This verifies the configured public value against the committed key in `spying_eye/trust.py`. A mismatch fails the build.

## Preparing an update

Change `VERSION` in `spying_eye/__init__.py` and update the changelog and `docs/RELEASE.md`. Validate the public key against both installers with `python3 -m unittest test_release`. Use a stable three-part number. Test before tagging. After approval, a push of the matching tag such as `v2.5.1` builds the assets. Only the signing step receives the private key. Missing keys, a mismatched tag or a failed signature verification stop release creation. Check the draft assets before manually publishing as Latest.

The first line of `SHA256SUMS` binds the repository and release tag. The remaining lines bind each exact filename to its SHA-256 digest. `SHA256SUMS.sig` is a binary RSA PKCS#1 v1.5 signature over those exact bytes with SHA-256. To verify the draft on Linux using the trusted key, download all five assets into one directory and run the following commands there.

```sh
openssl rsa -in /private/path/release.pem -pubout -out public.pem
openssl dgst -sha256 -verify public.pem -signature SHA256SUMS.sig SHA256SUMS
sha256sum -c SHA256SUMS
```

The GitHub latest endpoint provides discovery. Clients reject drafts, prereleases, nonnumeric tags, mismatched signed tags, missing checksums and invalid signatures. Signed metadata authenticates the installer payload. It cannot prevent a network outage or a server withholding newer releases.

## Recovery

The original hash-named hook target remains the launcher. Immutable releases live alongside it. The updater verifies the current and candidate files, probes the candidate version and atomically switches a per-launcher JSON file. The previous executable stays available for offline rollback. A local OS file lock serializes updates. Normal failures clean up staged files. A hard kill may leave an unreferenced file. Old versions can consume disk space. Recovery from a deleted launcher requires running a trusted download with `install` again.

## Before promotion

- Confirm the owner approves publishing the exact candidate. Record the review of character and media permissions, the Microsoft runtime distribution terms, and dependency notices. The MIT grant covers only original code.
- Check the Git history for author metadata, review the staged file list and confirm that signing keys and development references remain outside the repository. Protect release tags and the signing environment.
- Run the candidate workflow on the reviewed commit before tagging. Validate both native packages, their notices, the Python bundle, the version and the one-command installers. Exercise a native Windows upgrade with an older instance open.
- Review the release draft, verify the detached signature and hashes using a separately trusted key, then obtain approval before making it public. After publication, re-download the files via Latest and exercise upgrade, rollback and uninstall with isolated profiles.
