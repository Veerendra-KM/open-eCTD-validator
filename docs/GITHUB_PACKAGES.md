# GitHub Packages distribution

Open eCTD Validator is a Python desktop/CLI project. GitHub Packages does not
provide a native PyPI-compatible Python package registry. The repository
therefore publishes its runnable CLI environment as an OCI container image to
GitHub Container Registry (GHCR), which is part of GitHub Packages.

## Published image

```text
ghcr.io/veerendra-km/open-ectd-validator:latest
```

The publishing workflow runs on pushes to `main`, version tags matching
`v*`, and manual workflow dispatch. Main-branch builds publish `latest`
and an immutable commit-SHA tag. Version tags publish the matching tag plus
semantic-version aliases when the tag follows the `vMAJOR.MINOR.PATCH` form.

## Pull and run

Install Docker or another OCI-compatible container runtime, then run:

```bash
docker pull ghcr.io/veerendra-km/open-ectd-validator:latest

# Display the CLI help
docker run --rm ghcr.io/veerendra-km/open-ectd-validator:latest --help

# List the profiles bundled in the image
docker run --rm ghcr.io/veerendra-km/open-ectd-validator:latest --list-profiles
```

To inspect a local dossier, mount it read-only and pass the container path to
the CLI command supported by the installed version:

```bash
docker run --rm \
  -v "$PWD/my-submission:/submission:ro" \
  ghcr.io/veerendra-km/open-ectd-validator:latest \
  --help
```

Use the CLI help to select the exact validation command and arguments. The
container does not upload dossier content; mounted submission data remains
local to the Docker host. The image is a CLI runtime, not a packaged graphical
desktop session.

## Python wheel distribution

For direct Python installation, build the wheel from a trusted source checkout:

```bash
python -m pip install .
```

A native Python package registry is not offered by GitHub Packages. Do not use
the GHCR image URL as a pip index.

## Package visibility and permissions

The first GHCR publication may create the package with private visibility.
After the first successful workflow run, open the package under the
repository's **Packages** tab and change its visibility to **Public** if you
want anonymous pulls. Confirm that the package is linked to this repository.
The workflow uses the repository-scoped `GITHUB_TOKEN` with
`packages: write`; no personal access token or secret is required.

## Scope and safety

The container is an execution/distribution convenience, not evidence of
regulatory completeness. Supported checks remain profile- and criterion-
specific. Unsupported, ambiguous or evidence-dependent checks must not be
interpreted as passed or as authority acceptance. The container is built from
the repository source and installs its Python dependencies during image
creation.
