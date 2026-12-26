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
