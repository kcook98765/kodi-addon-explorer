# Add-on Explorer for Kodi

Browse the add-ons already installed in Kodi, see what they do, and read their documentation without leaving your TV. Add-on Explorer complements Kodi's built-in Add-on Manager. It doesn't install, update, enable, or disable other add-ons.

## Install Add-on Explorer

**Available now:** Install the standalone 0.5.3 ZIP below. **Add-on Explorer is not yet listed in the kcook-lab-repo Kodi catalog.**

### Install now: standalone ZIP

**[Download the Add-on Explorer 0.5.3 ZIP](https://raw.githubusercontent.com/kcook98765/kodi-addon-explorer/main/downloads/script.addonexplorer-0.5.3.zip)** · [SHA-256 checksum](downloads/script.addonexplorer-0.5.3.zip.sha256)

Use this link, not GitHub's green **Code → Download ZIP** button. Kodi needs the packaged add-on, not a ZIP of the source repository.

1. Save the ZIP somewhere your Kodi device can read, such as a USB drive or a file source.
2. In Kodi, go to **Add-ons → Add-on browser → Install from zip file** and choose the downloaded ZIP. If Kodi asks you to enable **Unknown sources**, do so only if you trust the file, and turn it off again afterward if you don't need it.
3. Open **Add-ons → Program add-ons → Add-on Explorer**.

### Install from kcook-lab-repo once Explorer is listed

Check the [live kcook-lab-repo catalog](https://kcook98765.github.io/kcook-lab-repo/) for availability. Once it lists Add-on Explorer for Kodi Omega, this is the preferred installation method because Kodi can find future updates for you:

1. Follow the repository setup instructions on that page if you haven't already added kcook-lab-repo to Kodi.
2. In Kodi, go to **Add-ons → Install from repository → kcook-lab-repo → Program add-ons → Add-on Explorer**, then select **Install**.
3. Open **Add-ons → Program add-ons → Add-on Explorer**.

![Add-on Explorer showing the Programs filter and installed add-on details](docs/media/explorer-053-programs.png)

Tested on **Kodi 21.3 Omega on Linux, with Estuary**. Other Kodi versions, operating systems, and skins haven't been verified for this release. You don't need Kodi Lab, an AI service, or an account to use the add-on.

## What you can do

- Search by name or add-on ID. Use **Filters** to narrow by category, enabled status, or install location, or change the sort order. **Clear** removes the search text without clearing your filters.
- Read packaged README or HELP files by section. **Developer info** shows the website, forum, license, and other details when the selected add-on declares them. The install location doesn't tell you which repository supplied an add-on.
- Under **Resources**, preview supported local images, view documentation links, or play a bundled tutorial when one is available.
- Optionally look up a README from a declared public GitHub repository. Explorer asks before contacting GitHub and tries the installed version first. A default-branch README is optional and may not match your version. YouTube tutorials require a separately installed, enabled Kodi YouTube add-on; that playback path hasn't been verified live.

The inventory, filters, and local resources work offline. Explorer doesn't contact a server in the background or send your add-on inventory to GitHub.

[Watch the 73-second walkthrough of an earlier build](docs/media/explorer-030-walkthrough.mp4) · [English captions](docs/media/explorer-030-walkthrough.en.vtt)

## Help and source

If something fails, [open an issue](https://github.com/kcook98765/kodi-addon-explorer/issues) with your Kodi version, device or operating system, and the steps that led to the problem. Please remove account details, keys, and private paths from logs and screenshots.

Contributors can run `python3 -m unittest discover -s tests` and `python3 scripts/build_zip.py --check` from the repository root. Original Add-on Explorer code and documentation are [MIT-licensed](LICENSE). Kodi and the Estuary interface are shown for demonstration; this project is not affiliated with Team Kodi.
