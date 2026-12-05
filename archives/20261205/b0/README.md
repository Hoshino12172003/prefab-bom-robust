# Public research archive — b0

This PR archives previously completed local work. It does not rerun, recertify, merge, or authorize any optimization. Failures, conditional conclusions and negative findings are retained.

`file_manifest.csv` records original and public SHA-256, original repository path, public storage path and ZIP entry. Small source/report files are reviewable at their paths; bulky solver evidence is stored in bounded ZIPs with original relative entry names. Read every ZIP and hash-check entries before extraction. Never extract into an existing certified workspace. `preexisting_local_snapshot/` entries are older uncommitted local variants, not replacements of remote production code.

The existing `docs/public_release.md` policy is preserved: third-party papers, fulltext extracts/caches, private attachments, licenses, temporary test trees and redundant clean exports remain local or are separately linked. Public copies redact machine paths and license identifiers. A public copy may not pass the original byte-identity gate; original files and frozen hashes remain untouched locally. Do not rewrite original manifests to make redacted copies pass.

Items identical on another existing remote PR are not uploaded a second time. The Scenario Agent archive starts from the existing formal-results branch (#16, with #14/#15 dependencies); other archives use a separate explicit stack. No historical PR is auto-merged.

B0 transport uses 8 MiB ZIP parts to avoid unstable large API uploads. `transport_parts.csv` records ordered pieces and both part/full-ZIP SHA-256. Concatenate pieces in numeric order and verify the full ZIP SHA before opening entries. Full ZIPs remain local and are not duplicated in the public tree.
