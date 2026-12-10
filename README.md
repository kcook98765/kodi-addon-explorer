# Add-on Explorer for Kodi

Browse the add-ons already installed in Kodi, see what they do, and read their documentation without leaving your TV. Add-on Explorer complements Kodi's built-in Add-on Manager. It doesn't install, update, enable, or disable other add-ons.

## Install Add-on Explorer

### Preferred: install from kcook-lab-repo

Add-on Explorer 0.5.4 is available for **Kodi 21 Omega** in the [kcook-lab-repo catalog](https://kcook98765.github.io/kcook-lab-repo/). Kodi can find future updates when you install through the repository.

1. Follow the setup instructions on the catalog page if you haven't already installed kcook-lab-repo in Kodi.
2. Go to **Add-ons → Install from repository → kcook-lab-repo → Program add-ons → Add-on Explorer** and select **Install**.
3. Open **Add-ons → Program add-ons → Add-on Explorer**.

Already installed through the repository? Kodi offers 0.5.4 as an update. On a remote or keyboard, press Right to move from the add-on list to **Resources**, then Right again for **Developer info**. Press Left twice to return to the same add-on.

### Alternative: install the standalone ZIP

**[Download the Add-on Explorer 0.5.4 ZIP](https://github.com/kcook98765/kcook-lab-repo/releases/download/addon-explorer-0.5.4/script.addonexplorer-0.5.4.zip)** · [SHA-256 checksum](https://github.com/kcook98765/kcook-lab-repo/releases/download/addon-explorer-0.5.4/script.addonexplorer-0.5.4.zip.sha256) · [Source repository copy](https://raw.githubusercontent.com/kcook98765/kodi-addon-explorer/main/downloads/script.addonexplorer-0.5.4.zip)

Use the installable ZIP, not GitHub's generated source-code archive. Save it somewhere Kodi can read, then choose **Add-ons → Add-on browser → Install from zip file**. If Kodi asks you to turn on **Unknown sources**, enable it only if you trust the file and turn it off again afterward if you don't need it.

![Published 0.5.4: Add-on Explorer showing the Programs filter and installed add-on details](docs/media/explorer-053-programs.png)

Tested on **Kodi 21.3 Omega on Linux, with Estuary**. Other Kodi versions, operating systems, and skins haven't been verified for this release. You don't need Kodi Lab, an AI service, or an account to use the add-on.

## 0.5.9 development preview

The 0.5.9 test ZIP is separate from the published 0.5.4 catalog release. This preview does not change how users get the current public release above.

- Highlight an add-on to see its image and description without leaving the list. Press **Right** or **OK** to focus the right pane, then **Up/Down** to scroll the full description, installation facts, support links and dependencies. **Left** or **Back** returns to the same add-on and list position, without opening a separate window.
- The preview displays the first supported local screenshot when available. It does not download images. From the details pane, press **Right** to reach **Read local docs** and **Resources**. Choose **Resources → Local screenshots** for the gallery.
- The right pane shows Enabled or Disabled, its direct dependencies, and which installed add-ons declare it as a dependency. Optional relationships are labeled. The preview shows a short list; press Right for the full lists.
- **Status** filters enabled or disabled add-ons directly. **Source** can also select a specific recorded third-party repository and filters broadly by **Stock Kodi**, **Official Kodi repository**, **Third-party repository**, or **Manual / unknown**. The source reflects Kodi’s own recorded installation source, not the add-on name, developer, or whether it’s listed on a website. A manual ZIP can be an official add-on, so Explorer does not label an unverified ZIP as third-party. If the origin record is unavailable, only the Kodi installation folder is used as a stock fallback.
- **Search** finds names and IDs. **More filters** adds category, enabled status, install location and sort order. **Clear search** leaves filters in place. Scroll continuously with Up and Down. Press Left to reach the filters from anywhere in the list, or Back to exit.
- The details screen keeps **Read local docs** and **Resources** together. Packaged README/HELP, screenshots, documentation links and tutorials remain available where the add-on provides them.

![0.5.9 preview: installed add-ons, with the selected icon and description on the right](docs/media/explorer-059-preview.png)

![0.5.9 preview: detailed add-on overview, with installation facts and developer information](docs/media/explorer-059-details.png)

## Published 0.5.4 controls

- Search by name or add-on ID. Use **Filters** to narrow by category, enabled status, or install location, or change the sort order. **Clear** removes the search text without clearing your filters.
- Read packaged README or HELP files by section. **Developer info** shows the website, forum, license, and other details when the selected add-on declares them. The install location doesn't tell you which repository supplied an add-on.
- Under **Resources**, preview supported local images, view documentation links, or play a bundled tutorial when one is available.
- Optionally look up a README from a declared public GitHub repository. Explorer asks before contacting GitHub and tries the installed version first. A default-branch README is optional and may not match your version. YouTube tutorials require a separately installed, enabled Kodi YouTube add-on; that playback path hasn't been verified live.

The inventory, filters, and local resources work offline. Explorer doesn't contact a server in the background or send your add-on inventory to GitHub.

[Watch the 73-second walkthrough of an earlier build](docs/media/explorer-030-walkthrough.mp4) · [English captions](docs/media/explorer-030-walkthrough.en.vtt)

## Help and source

If something fails, [open an issue](https://github.com/kcook98765/kodi-addon-explorer/issues) with your Kodi version, device or operating system, and the steps that led to the problem. Please remove account details, keys, and private paths from logs and screenshots.

Contributors can run `python3 -m unittest discover -s tests` and `python3 scripts/build_zip.py --check` from the repository root. Original Add-on Explorer code and documentation are [MIT-licensed](LICENSE). Kodi and the Estuary interface are shown for demonstration; this project is not affiliated with Team Kodi.
