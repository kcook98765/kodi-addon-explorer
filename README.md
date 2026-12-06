# Kodi Add-on Explorer

This experimental standalone Kodi add-on complements Kodi’s native Add-on Manager with a remote-friendly, read-only inventory and documentation browser.

## First checkpoint · Kodi Omega

- List and search installed add-ons using Kodi JSON-RPC, including enabled and disabled entries.
- Open a native details view for the selected add-on. Show available metadata and report unknown provenance honestly.
- Read a bounded local README or HELP file on demand, with metadata fallback when documentation is absent. No network or telemetry in this checkpoint.
- Verify the ZIP, unit tests, and native installation and behavior on a managed Kodi 21.3 Omega profile. Broader compatibility is unverified.

Keep the add-on independent of Kodi Lab, the Toolkit, cloud accounts, and AI at runtime. No background services, Kodi database access, changes to other add-ons, or execution of content from documentation. Public GitHub documentation, images, videos, QR codes, and releases are later work. This repository is private during the test.
