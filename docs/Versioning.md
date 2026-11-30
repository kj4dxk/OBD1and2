# Versions and releases

ALDLai uses the `YYYY.MM.DD.HHmm` version format,
using America/New_York time, including daylight saving time.
For example, `2026.11.28.2053` means November 28, 2026 at 20:53 Eastern.
This is date-based versioning, not a compatibility promise.

`g2500_aldl/version.txt` is the single source for the release identifier.
The Python package and package metadata read this file. Packaging tools may
normalize leading zeroes in the numeric components; Git tags preserve them.

For each release, set a new timestamp, update release notes, run the checks,
and commit the matching source. Create an annotated tag exactly matching the
version, then build the portable EXE from that commit and publish a GitHub Release with
the EXE, portable ZIP, source ZIP, and SHA-256 checksums.
Never move a published tag or reuse a version for changed source. Wait for a
later minute if necessary. Previous historical source versions remain unchanged.

Releases include Python source and a portable Windows x64 executable. They do
not include the FTDI driver, user credentials, or vehicle recordings.
