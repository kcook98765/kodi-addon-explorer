# Kodi Add-on Explorer

A TV-friendly, offline browser for the add-ons already installed on Kodi. It complements the native Add-on Manager and does not change or install other add-ons.

![Add-on Explorer 0.3.0 showing the custom browse and details window](docs/media/explorer-030-browse.png)

[Watch the 73-second Kodi walkthrough](docs/media/explorer-030-walkthrough.mp4) · [English captions (WebVTT)](docs/media/explorer-030-walkthrough.en.vtt)

The native recording shows browse and details, typed remote-control search and Clear, the document section menu and reader, local screenshot preview, Developer info, paging, and Back.

## Try 0.3.0

Verified on **Kodi 21.3 Omega**, Estuary, in a managed Linux test profile. Build a ZIP that contains the single top-level `script.addonexplorer/` directory, install it from Kodi's Add-on Manager, and launch **Add-on Explorer** under Program add-ons. Kodi Lab and AI are used for development and testing, not required at runtime.

| Control | What it does |
| --- | --- |
| Browse, Search, Clear | Inspect installed entries, filter by name or ID, restore the list, or page through the inventory. |
| Local docs | Choose a section or read the entire packaged README or HELP, when present. |
| Resources | Preview supported bundled PNG/JPEG images, or review documentation and tutorial references as inert text. |
| Developer info | Read declared provider, website, forum, source, email, license, and required add-ons when supplied. |
| Back | Close the current viewer or return to Kodi. |

![Native section navigator](docs/media/explorer-030-doc-sections.png)

![Native local screenshot preview](docs/media/explorer-030-gallery.png)

## Scope and verification

- The exact 0.3.0 build installed and ran on native Omega. The Explorer listed 32 entries, accepted typed search through remote-style actions, restored the inventory with Clear, opened a named README section, displayed a genuinely packaged screenshot, showed declared developer information, changed inventory page, and returned to Kodi. The runtime was stopped and the test lease released.
- Twelve offline tests cover inventory RPC, search, bounded document and metadata reads, unsafe XML, escaped symlinks and paths, Markdown section handling, link bounds, and the XML control contract.
- The reader is a deliberate Markdown subset, not an HTML browser. The app does not fetch remote documentation, open links, or play remote tutorials. Unknown provenance is not guessed. Other Kodi versions, devices and skins have not yet been qualified.
- Spark Qwen4 drafted the layout, source and Markdown reader using isolated OpenCode. Integration corrections, safety checks and native acceptance were independently reviewed.

See the [acceptance plan](docs/acceptance.md) for the remaining public-documentation, multimedia and compatibility work. Run checks with `python3 -m unittest discover -s tests -v`.
