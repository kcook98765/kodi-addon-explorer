# Kodi Add-on Explorer

A TV-friendly, offline browser for the add-ons already installed on Kodi. It complements the native Add-on Manager and does not change or install other add-ons.

![Add-on Explorer 0.5.0 showing the Programs filter and an installed add-on’s details](docs/media/explorer-050-programs.png)

[Watch the 73-second Kodi walkthrough](docs/media/explorer-030-walkthrough.mp4) · [English captions (WebVTT)](docs/media/explorer-030-walkthrough.en.vtt)

The **0.3.0** native recording shows browse and details, typed remote-control search and Clear, the document section menu and reader, local screenshot preview, Developer info, paging, and Back.

## Try 0.5.0

Verified on **Kodi 21.3 Omega**, Estuary, in a managed Linux test profile. Build a ZIP that contains the single top-level `script.addonexplorer/` directory, install it from Kodi's Add-on Manager, and launch **Add-on Explorer** under Program add-ons. Kodi Lab and AI are used for development and testing, not required at runtime.

| Control | What it does |
| --- | --- |
| Browse, Search, Clear | Inspect installed entries, search by name or ID, and page through matches. Clear removes the search text, not the filters. |
| Filters | Combine category, enabled status, and install location. Sort by name (A-Z or Z-A), category, or add-on ID. Reset filters and sort keeps the search text. Selections last until you exit the add-on. |
| Local docs | Choose a section or read the entire packaged README or HELP, when present. |
| Resources | Preview bundled PNG/JPEG images, review inert documentation links, play a tutorial, or explicitly request a public GitHub README. |
| Developer info | Read declared provider, website, forum, source, email, license, and required add-ons when supplied. |
| Back | Close the current viewer or return to Kodi. |

Location comes from the installed path reported by [Kodi’s add-on API](https://kodi.wiki/view/JSON-RPC_API/v13.5#Addons.GetAddons). It identifies the Kodi installation folder or user add-ons folder when unambiguous, not the repository or who installed it.

![Native filter and sort menu](docs/media/explorer-050-filters.png)

![Native section navigator](docs/media/explorer-030-doc-sections.png)

![Native local screenshot preview](docs/media/explorer-030-gallery.png)

## Optional online features

- **Resources → GitHub README (online)** asks before contacting GitHub. It sends only the declared public repository and installed version; no credentials or inventory. The installed version’s named refs are checked first. If none match, the default branch is a separate opt-in and is labeled version-unverified. Non-GitHub or undeclared sources are not fetched.
- **Resources → Play a tutorial** plays supported local MP4/WebM files bundled inside the selected add-on. Eligible YouTube links use Kodi's already installed and enabled YouTube add-on after an additional prompt; Explorer does not configure or install it. Arbitrary remote files and plugin URLs are not executed.

![Native bundled tutorial chooser](docs/media/explorer-040-tutorial.png)

## Scope and verification

- The exact 0.3.0 build installed and ran on native Omega. The Explorer listed 32 entries, accepted typed search through remote-style actions, restored the inventory with Clear, opened a named README section, displayed a genuinely packaged screenshot, showed declared developer information, changed inventory page, and returned to Kodi. The runtime was stopped and the test lease released.
- The 0.4.0 native test refused an add-on without a declared source, played the packaged MP4 in Kodi’s fullscreen video player, and restored the stopped runtime. The public GitHub helper fetched Kodi’s README at the exact `21.3-Omega` ref from the MS-A2 host; online retrieval inside Kodi and live YouTube playback were not qualified.
- The exact 0.5.0 package (SHA-256 `fd8b12ac793bc93d56bdbd19faa21c7799d4ecb3451709aa817b47bcc214d3b3`) was installed on Omega. Remote controls applied a category and a location, handled zero matches with combined filters, reset filters, reversed the name order, typed and cleared a search, and returned to Kodi. The test runtime was stopped and its lease released.
- Twenty-six offline tests cover combined inventory filters, sort order, menu and search cancellation, empty-list focus recovery, location boundaries, and the existing document and media protections.
- The reader is a deliberate Markdown subset, not an HTML browser. The app does not fetch or play anything automatically; its supported online actions are listed above. Unknown provenance is not guessed. Other Kodi versions, devices and skins have not yet been qualified.
- Spark Qwen4 drafted the layout, source and Markdown reader using isolated OpenCode. Integration corrections, safety checks and native acceptance were independently reviewed.

See the [acceptance plan](docs/acceptance.md) for remaining multimedia, compatibility and expanded documentation work. Run checks with `python3 -m unittest discover -s tests -v`.
