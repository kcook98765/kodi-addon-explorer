# Kodi Add-on Explorer

This experimental standalone Kodi add-on complements Kodi’s native Add-on Manager with a remote-friendly, read-only inventory and documentation browser.

## First checkpoint · Kodi Omega

- List and search installed add-ons using Kodi JSON-RPC, including enabled and disabled entries.
- Open a native details view for the selected add-on. Show available metadata and report unknown provenance honestly.
- Read a bounded local README or HELP file on demand, with metadata fallback when documentation is absent. No network or telemetry in this checkpoint.
- Verify the ZIP, unit tests, and native installation and behavior on a managed Kodi 21.3 Omega profile. Broader compatibility is unverified.

Keep the add-on independent of Kodi Lab, the Toolkit, cloud accounts, and AI at runtime. No background services, Kodi database access, changes to other add-ons, or execution of content from documentation. Public GitHub documentation, images, videos, QR codes, and releases are later work. This repository is private during the test.

## Verified implementation checkpoint

The 0.1.0 prototype lists installed add-ons and opens a native details dialog. Search and the local README/HELP viewer are planned, not yet implemented. Run the offline fixture tests with `python3 -m unittest discover -s tests -v`.

On managed Kodi 21.3 Omega the exact ZIP was admitted, installed and launched. The native selector showed 32 installed items on the test profile. Selecting an item opened a native text viewer showing its name, ID, version, enabled state and summary; Back returned to Kodi Home. Omega was stopped and the test lease released. Disabled labeling and RPC errors were tested with fixtures; no Windows or other Kodi version is claimed.

The Spark Qwen4 retry used isolated OpenCode with a 300-second request timeout, thinking disabled, a 4,096-token output ceiling, and one file per request. Its first source attempt incorrectly used HTTP. A targeted correction produced the in-process JSON-RPC implementation; the manifest metadata and fixture tests were independently reviewed. The successful calls finished well below 300 seconds, so the evidence does not isolate the timeout increase as the cause. The normal OpenCode settings were not changed.
