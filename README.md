# Kodi Add-on Explorer

A TV-friendly, offline browser for the add-ons already installed on Kodi. It complements the native Add-on Manager and does not change or install other add-ons.

![Add-on Explorer 0.3.0 showing the custom browse and details window](docs/media/explorer-030-browse.png)

[Watch the 73-second Kodi walkthrough](docs/media/explorer-030-walkthrough.mp4) · [English captions (WebVTT)](docs/media/explorer-030-walkthrough.en.vtt)

The native recording shows browse and details, typed remote-control search and Clear, the document section menu and reader, local screenshot preview, Developer info, paging, and Back.

## Try 0.4.0

Verified on **Kodi 21.3 Omega**, Estuary, in a managed Linux test profile. Build a ZIP that contains the single top-level `script.addonexplorer/` directory, install it from Kodi's Add-on Manager, and launch **Add-on Explorer** under Program add-ons. Kodi Lab and AI are used for development and testing, not required at runtime.

| Control | What it does |
| --- | --- |
| Browse, Search, Clear | Inspect installed entries, filter by name or ID, restore the list, or page through the inventory. |
| Local docs | Choose a section or read the entire packaged README or HELP, when present. |
| Resources | Preview bundled PNG/JPEG images, review inert documentation links, play a tutorial, or explicitly request a public GitHub README. |
| Developer info | Read declared provider, website, forum, source, email, license, and required add-ons when supplied. |
| Back | Close the current viewer or return to Kodi. |

![Native section navigator](docs/media/explorer-030-doc-sections.png)

![Native local screenshot preview](docs/media/explorer-030-gallery.png)

## Optional online features

- **Resources → GitHub README (online)** asks before contacting GitHub. It sends only the declared public repository and installed version; no credentials or inventory. The installed version’s named refs are checked first. If none match, the default branch is a separate opt-in and is labeled version-unverified. Non-GitHub or undeclared sources are not fetched.
- **Resources → Play a tutorial** plays supported local MP4/WebM files bundled inside the selected add-on. Eligible YouTube links use Kodi's already installed and enabled YouTube add-on after an additional prompt; Explorer does not configure or install it. Arbitrary remote files and plugin URLs are not executed.

![Native bundled tutorial chooser](docs/media/explorer-040-tutorial.png)

## Scope and verification

- The exact 0.3.0 build installed and ran on native Omega. The Explorer listed 32 entries, accepted typed search through remote-style actions, restored the inventory with Clear, opened a named README section, displayed a genuinely packaged screenshot, showed declared developer information, changed inventory page, and returned to Kodi. The runtime was stopped and the test lease released.
- The 0.4.0 native test refused an add-on without a declared source, played the packaged MP4 in Kodi’s fullscreen video player, and restored the stopped runtime. The public GitHub helper fetched Kodi’s README at the exact `21.3-Omega` ref from the MS-A2 host; online retrieval inside Kodi and live YouTube playback were not qualified.
- Eighteen offline tests cover inventory RPC, search, bounded document and metadata reads, unsafe XML, escaped symlinks and paths, Markdown section handling, link bounds, and the XML control contract.
- The reader is a deliberate Markdown subset, not an HTML browser. The app does not fetch or play anything automatically; its supported online actions are listed above. Unknown provenance is not guessed. Other Kodi versions, devices and skins have not yet been qualified.
- Spark Qwen4 drafted the layout, source and Markdown reader using isolated OpenCode. Integration corrections, safety checks and native acceptance were independently reviewed.

See the [acceptance plan](docs/acceptance.md) for remaining multimedia, compatibility and expanded documentation work. Run checks with `python3 -m unittest discover -s tests -v`.
