# Add-on Explorer acceptance plan

Source: the owner's Add-on Explorer project. This add-on complements, rather than replaces, Kodi's Add-on Manager. It runs independently of Kodi Lab, AI and cloud accounts. Features below are not support claims until verified.

| Release slice | Acceptance |
| --- | --- |
| Native browse | Use a standalone full-screen remote-friendly Kodi window; readable at TV distance. List installed add-ons and their enabled state without changing them. Search by name or ID, clear search, open details and exit with Back. |
| Offline documentation | Open the selected add-on's own README or HELP on demand. Limit reads, confine paths to that add-on, treat text as untrusted, label missing or truncated docs, and keep details useful offline. |
| Rich metadata and docs | Show declared forum, developer contact, website, license, dependencies and assets when reliably available. Distinguish unknown provenance and documentation versions. Add native heading/navigation support rather than a general HTML browser. |
| Optional public doc retrieval | Off by default until qualified. Start with declared public GitHub sources over HTTPS; validate redirects and destination, prefer the installed version, bound requests and cache, and handle disabled networking gracefully. No telemetry or inventory uploads. |
| Images, video and support | Lazy screenshots and local documentation images first. Qualify optional YouTube integration, playable direct media and absent-provider fallbacks. Consider QR/external browser actions separately; never automatically execute links. |
| Compatibility and media | First verify Omega 21.3 on managed Linux. Later qualify other Kodi generations, skins and devices independently. Capture accurate PNGs and a short walkthrough from the exact verified version. Review before publishing. |

## First custom-window evidence

- Clean install/update of a uniquely versioned ZIP on disposable managed Omega; record exact source/ZIP identity.
- Stock inventory, search, details, local documentation and Back, using a native remote-control path, with a synthetic or self-documenting add-on for predictable results.
- Test empty/invalid metadata, offline behavior, safe file resolution, oversized Markdown and no unapproved network access.
- Save screenshots and video only from the qualified lane, with readable UI and no personal details. Update the private README only when artifacts match the implementation.
