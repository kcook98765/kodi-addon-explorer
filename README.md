# Kodi Add-on Explorer

Browse the add-ons already installed on Kodi from a TV-friendly custom window. Select a row to see its version, enabled state and summary, or open its bundled README or HELP without leaving Kodi.

![Add-on Explorer showing the custom browse and details window](docs/media/explorer-browse.png)

## Try the prototype

This is a private prototype, verified on Kodi 21.3 Omega with Estuary on a managed Linux test profile. Build a ZIP containing the single top-level `script.addonexplorer/` directory. Install it from Kodi's Add-on Manager and launch **Add-on Explorer** under Program add-ons.

- Use the directional controls to select an add-on; its details update as focus moves.
- Choose **Search** to filter by add-on name or ID, **Clear** to restore the full inventory, or **Previous page** and **Next page** to browse.
- Choose **Local docs** to open a README or HELP packaged with the selected add-on. The plain-text viewer reads a bounded file; it does not retrieve remote content or follow links.
- Choose **Developer info** for declared provider, license, website, forum, source, email and dependencies when present. These are shown as text; they are not opened or used to infer provenance.
- **Back** closes the current dialog or exits the Explorer.

![Add-on Explorer filtering installed add-ons after on-screen keyboard input](docs/media/explorer-search.png)

![Add-on Explorer reading its bundled local documentation](docs/media/explorer-local-docs.png)

![Native Developer info displaying declared provider and dependencies](docs/media/explorer-developer-info.png)

[Download the 17-second native walkthrough of 0.2.2](docs/media/explorer-walkthrough.mp4) · H.264, 1280×720, 5 fps.

## Scope and verification

- Native on Omega: installed and launched 0.2.2; verified 32 entries, focus-driven details, opening the selected add-on's local README and returning to the custom browser. The walkthrough shows those actions. Runtime stopped and test lease released.
- On 0.2.3, the native Developer info dialog displayed the selected add-on’s real provider and declared dependency. Local docs still opened; two Back actions returned via Explorer to Kodi Home.
- Nine offline tests cover the Kodi RPC shape, case-insensitive search, malformed metadata handling at the response boundary, bounded local reads, escaping symlinks and the XML control contract. Using only remote-style directions and Select on native Omega, the on-screen keyboard found 24 of 32 add-ons for `o`, returned no matches for `===`, and Clear restored all 32. Back returned to Kodi Home. Alternate devices and skins have not been qualified.
- Spark Qwen4 generated the initial layout and Python in isolated OpenCode. Conformance fixes and native acceptance were independently reviewed.
- The add-on is standalone at runtime, has no network dependency or telemetry, and does not alter other add-ons.

See the [acceptance plan](docs/acceptance.md) for remaining rich metadata, optional public documentation, multimedia and compatibility work. Run checks with `python3 -m unittest discover -s tests -v`.
