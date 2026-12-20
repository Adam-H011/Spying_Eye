# Contributing

Start with a minimal reproduction or a short proposal. Keep the runtime dependency-free and preserve existing theme identifiers, configuration defaults, terminal restoration and the single shared Pulse stream.

## Local checks

Run these from the checkout with Python 3.9 or later.

```sh
python3 -m unittest
python3 -m spying_eye.bundle
python3 dist/spying-eye.pyz preview --theme observer
```

Use [validation commands](docs/VALIDATION.md) for terminal changes. Test narrow and wide windows, resize, click, quit, reduced motion and a working shell below the panel. Use temporary profiles for installer work. For performance changes, report hardware, Python version, dimensions and measured output.

## Pull requests

Describe the change, what you actually tested and remaining limits. Include a small and a large render when proposing an [original theme](docs/GALLERY.md#adding-a-theme). Only submit material you can distribute. Keep private references, recordings, credentials and personal paths out of patches. Discuss licensing with the maintainer before contributing code. Report vulnerabilities [privately](SECURITY.md).
