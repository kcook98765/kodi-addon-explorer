# Add-on Explorer acceptance plan

Source: the owner's Add-on Explorer project. This add-on complements, rather than replaces, Kodi's Add-on Manager. It runs independently of Kodi Lab, AI and cloud accounts. Features below are not support claims until verified.

| Release slice | Acceptance |
| --- | --- |
| Native browse | Use a standalone full-screen remote-friendly Kodi window; readable at TV distance. List installed add-ons and their enabled state without changing them. Search by name or ID, combine category/status/location filters, sort, reset filters without losing search, open details and exit with Back. Never guess the repository from a path. |
| Offline documentation | Open the selected add-on's own README or HELP on demand. Limit reads, confine paths to that add-on, treat text as untrusted, label missing or truncated docs, and keep details useful offline. |
| Rich metadata and docs | Show declared forum, developer contact, website, license, dependencies and assets when reliably available. Distinguish unknown provenance and documentation versions. Add native heading/navigation support rather than a general HTML browser. |
| Optional public doc retrieval | Off by default until qualified. Start with declared public GitHub sources over HTTPS; validate redirects and destination, prefer the installed version, bound requests and cache, and handle disabled networking gracefully. No telemetry or inventory uploads. |
| Images, video and support | Lazy screenshots and local documentation images first. Qualify optional YouTube integration, playable direct media and absent-provider fallbacks. QR codes are on hold; external browser actions are outside the current scope. Never automatically execute links. |
| Compatibility and media | First verify Omega 21.3 on managed Linux. Later qualify other Kodi generations, skins and devices independently. Capture accurate PNGs and a short walkthrough from the exact verified version. Review before publishing. |

## First custom-window evidence

- Clean install/update of a uniquely versioned ZIP on disposable managed Omega; record exact source/ZIP identity.
- Stock inventory, search, details, local documentation and Back, using a native remote-control path, with a synthetic or self-documenting add-on for predictable results.
- Test empty/invalid metadata, offline behavior, safe file resolution, oversized Markdown and no unapproved network access.
- Save screenshots and video only from the qualified lane, with readable UI and no personal details. Update the private README only when artifacts match the implementation.

## 0.5.5 browsing preview

- Packaged runtime launched in network-isolated Kodi 21.3 Omega/Estuary on Linux. Verified stock filtering from Kodi’s own installed records and official and third-party filtering from explicit synthetic origin records. The manually installed Explorer remained in Manual / unknown.
- Remote keys updated the image/description as focus moved, without entering the preview pane. OK opened the selected item’s detail window. Local docs and Resources opened from that window; Back restored the same item and page. Verified the second page from stock results and exit to Kodi Home.
- 32 offline tests and release ZIP reproducibility checks passed. The Windows and Shield remote flow, standard manual ZIP install UI for this preview, and live installs from the respective third-party repositories were not exercised.

## 0.5.6 scrolling preview

- Tested the packaged add-on in isolated Kodi 21.3 Omega/Estuary with 32 entries. The browser shows nine rows and scrolls continuously to the last entry, without paging or wrapping at the bottom.
- The preview followed the selected row while scrolling. OK opened details past the initial viewport; Back restored the same selection and scroll position. Left entered the filters; Down returned to the selected row.
- An empty search left the toolbar usable; clearing it restored the list. Filtering to a single official-source fixture kept that result selected. Back exited to Kodi Home without a dedicated exit button.
- 33 offline regression tests and reproducible ZIP verification passed. Shield was not exercised.

## 0.5.7 dependency preview

- Verified in disposable Kodi 21.3 Omega with synthetic manifests. Screenshots show enabled and disabled states, a required and optional dependency, and an installed dependent. The dependent remained visible after it was disabled and excluded by the Source filter.
- Details shows direct imports and direct dependents with their IDs when a friendly name differs. These are declarations from Kodi’s installed inventory, not evidence of runtime use.
- All 36 offline tests and package checks passed.

## 0.5.8 inline screenshot preview

- Tested the packaged preview offline in Kodi 21.3. Moving onto Add-on Explorer displayed its first packaged screenshot and the compact description; moving to an add-on without screenshots restored the full-width description and removed the image. OK and Back preserved the selection and preview.
- The screenshot reader prefers valid local manifest assets and falls back to supported local README image references. Tests cover skipping online or escaping paths, avoiding a README read when unnecessary, and deduplicating gallery images.
- 38 offline tests passed and the ZIP matched the tested package.

## 0.5.9 inline details and filter shortcuts

- Verified in disposable Kodi 21.3: Right moved focus to details in the same window; Down scrolled to developer metadata; Resources opened from the pane. Left and Back both returned to the highlighted row and restored the preview. Back from the list exited Kodi Explorer.
- The direct Disabled filter combined with a specific third-party repository and returned exactly the one matching fixture. Offline tests also cover distinct repository IDs and resetting the source without changing status.
- All 40 offline tests passed. The checked ZIP matched the native-tested package. Shield was not exercised.

## 0.6.0 native management preview

- In disposable Kodi 21.3, pressing Enable in Kodi opened Kodi's own confirmation. Cancel left the synthetic add-on disabled. Confirm enabled it and refreshed Explorer on the same row.
- A synthetic loopback repository offered an update while test Kodi was set to notify only. Explorer showed Update available in Kodi. The Kodi updates action opened the native Available updates screen. Selecting the fixture and pressing Kodi's Update button upgraded it from 2.0.0 to 3.0.0; returning to Explorer kept the selected row and cleared the pending status.
- 42 offline tests passed. The unchanged 0.5.9 release candidate was not repackaged or republished. No real repositories or installed user add-ons were modified.
