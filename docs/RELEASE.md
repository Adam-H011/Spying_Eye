## Spying Eye 2.5.1 · Linux update reliability and HD rendering

This maintenance release improves Linux certificate discovery and reduces repeated work when rendering open HD eyes. All 43 themes and existing settings remain available.

- Linux builds use the system trust directories when no custom trust path is set.
- The updater rejects insecure redirects. Release automation checks the pinned public key and packaged notices.
- Native downloads include dependency notices. Run `spying-eye --notices` to read them.

### Upgrade

The Windows x64 build requires the [Microsoft Visual C++ v14 x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170). Install it from Microsoft before setup or upgrade if missing.

Run `spying-eye update`, then `spying-eye --version`. If your existing Fedora executable reports a certificate verification failure and your trust store is in `/etc/pki/tls/certs`, use `SSL_CERT_DIR=/etc/pki/tls/certs spying-eye update` for this upgrade. No uninstall is required.

[Installation guide](https://github.com/Adam-H011/Spying_Eye#quick-install) · [Verification](https://github.com/Adam-H011/Spying_Eye/blob/main/docs/UPDATES.md) · [Known limitations](https://github.com/Adam-H011/Spying_Eye#compatibility-and-troubleshooting)

Use tmux on Linux for a live panel above the shell. Native Windows uses a static shell logo and live standalone preview. Windows desktop behavior is experimental.
