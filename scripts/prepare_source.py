"""Apply initial IPAStore changes to the pinned upstream source.
Run after import. Does not replace artwork or internal Swift identifiers.
"""
from pathlib import Path
import json

def replace(path, before, after):
    p = Path(path)
    text = p.read_text()
    if after in text:
        return
    if before not in text:
        raise SystemExit(f"Expected upstream pattern missing in {path}")
    p.write_text(text.replace(before, after))

replace("Feather.xcconfig", "FEATHER_PRODUCT_BUNDLE_IDENTIFIER=thewonderofyou.Feather", "FEATHER_PRODUCT_BUNDLE_IDENTIFIER=com.ipastore.app")
replace("Feather.xcodeproj/project.pbxproj", "INFOPLIST_KEY_CFBundleDisplayName = Feather;", "INFOPLIST_KEY_CFBundleDisplayName = IPAStore;")
replace("AltSourceKit/Sources/AltSourceKit/Models/ASRepository.swift",
        "self.apps = apps",
        'self.apps = apps.filter { $0.id?.lowercased() != "thewonderofyou.feather" }')
source = "Feather/Views/Sources/SourcesAddView.swift"
anchor = '"https://raw.githubusercontent.com/claration/Feather/refs/heads/main/app-repo.json",'
replace(source, anchor, anchor + '\n\t\t"https://github.com/spaceshipgameemail-alt/IPAStore/releases/latest/download/ipastore.json",\n\t\t"https://dl.yattee.stream/altstore.json",')
print("Initial name, bundle ID, source list and catalog filter updated. Artwork and remaining localization review still required.")

# Replace visible brand names in localized string values while preserving lookup keys,
# upstream repository URLs, attribution, and technical identifiers.
import re
catalog = Path("Feather/Resources/Localizable.xcstrings")
data = json.loads(catalog.read_text())
def branded(value):
    if not isinstance(value,str) or "http" in value or "GPL" in value or "copyright" in value.lower(): return value
    return re.sub(r"\bFeather\b","IPAStore",value)
def update_values(obj):
    if isinstance(obj,dict):
        for k,v in obj.items():
            if k=="value" and isinstance(v,str): obj[k]=branded(v)
            else: update_values(v)
    elif isinstance(obj,list):
        for v in obj: update_values(v)
for key, item in data.get("strings",{}).items():
    update_values(item)
    new=branded(key)
    if new!=key:
        item.setdefault("localizations",{}).setdefault("en",{})["stringUnit"]={"state":"translated","value":new}
catalog.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
print("Localized IPAStore display names updated; original source references and licenses retained.")
