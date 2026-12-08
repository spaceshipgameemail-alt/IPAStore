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
