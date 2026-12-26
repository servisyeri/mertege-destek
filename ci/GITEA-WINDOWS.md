# Gitea Windows source verification

Canonical source: https://git.mertege.cloud/platform/mertege-destek

The initial workflow runs only on main pushes and manual dispatch, never on fork
pull requests. It selects the dedicated `mertege-destek-windows` label. Do not
retarget it to another project's runner. The initial executor is the disposable
MERTEGE-LAB guest; no physical client profile is read by the job.

The workflow downloads the exact Gitea source SHA over verified HTTPS using the
short-lived job token in memory. It checks archive paths, then verifies the
preserved source manifest and nine-file branding overlay. No Node checkout
action or PowerShell execution-policy change is required.

This is source verification on Windows, not compilation, binary signing,
application acceptance or a production deployment. The existing `build-lab/`
recipes remain separate until an isolated Windows build job is implemented and
accepted. The GitHub source-integrity template remains inactive.

Runner admission must use repository scope, the dedicated label and bounded
execution; no production credentials or physical device paths. The current
trial uses an ephemeral runner identity and EFS-encrypted SYSTEM-only storage
inside the disposable guest. Runner daemon termination and identity state must
be checked after the single job; one successful trial is not an always-on CI
service or reboot-persistence acceptance.


## Unsigned candidate compilation

The third step invokes `ci/build_windows_lab.py`. It verifies every preserved
source member against the exact downloaded commit before using the existing
lab compiler workspace. It applies only the verified nine-file R6b overlay,
runs Cargo, Flutter and portable packaging, restores the prior sources and
verifies the full preserved source corpus again. Own native PE metadata must
pass for the wrapper, runner and Rust DLL. A run-specific `ci-artifacts/`
directory contains only the unsigned EXE, native metadata and provenance.

Existing toolchain and build caches are reused; this is not a clean-room or
bit-reproducible build claim. The script does not start the support client,
read physical device profiles, install a service, sign a binary or publish a
customer release. Artifact custody/upload after the job remains a separate
recorded step until the native artifact integration is accepted.
