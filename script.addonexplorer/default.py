import json
import xbmc
import xbmcgui


def get_installed_addons():
    request = {"jsonrpc": "2.0", "id": 1, "method": "Addons.GetAddons", "params": {"installed": True, "enabled": "all", "properties": ["name", "version", "enabled", "summary"]}}
    response = json.loads(xbmc.executeJSONRPC(json.dumps(request)))
    if "result" not in response or "addons" not in response["result"]:
        return []
    addons = response["result"]["addons"]
    addons.sort(key=lambda x: x.get("name", "").lower())
    return addons


def show_addon_info(addon):
    addon_id = addon.get("addonid", "unknown")
    name = addon.get("name", "Unknown")
    version = addon.get("version", "unknown")
    enabled = addon.get("enabled", False)
    summary = addon.get("summary", "No description")

    # Neutralize square brackets in metadata
    addon_id = addon_id.replace("[", "").replace("]", "")
    name = name.replace("[", "").replace("]", "")
    version = version.replace("[", "").replace("]", "")
    summary = summary.replace("[", "").replace("]", "")

    info_text = f"ID: {addon_id}\nName: {name}\nVersion: {version}\nEnabled: {enabled}\nSummary: {summary}"

    dialog = xbmcgui.Dialog()
    dialog.textviewer(name, info_text)


def main():
    try:
        addons = get_installed_addons()
        if not addons:
            xbmcgui.Dialog().notification("Addon Explorer", "No addons found or error occurred")
            return

        addon_list = []
        addon_names = []
        for addon in addons:
            name = addon.get("name", "Unknown")
            enabled = addon.get("enabled", False)
            display_name = name if enabled else f"{name} [DISABLED]"
            # Neutralize square brackets in display
            display_name = display_name.replace("[", "").replace("]", "")
            addon_list.append(display_name)
            addon_names.append(addon)

        dialog = xbmcgui.Dialog()
        selected = dialog.select("Installed Addons", addon_list)

        if selected != -1:
            show_addon_info(addon_names[selected])

    except Exception as e:
        error_msg = str(e).replace("[", "").replace("]", "")
        xbmcgui.Dialog().notification("Addon Explorer Error", error_msg)


if __name__ == "__main__":
    main()
