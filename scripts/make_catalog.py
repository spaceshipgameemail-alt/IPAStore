"""Generate a catalog for an actual IPAStore build and authorized developer feeds."""
import argparse, datetime, json, pathlib, plistlib, re, urllib.request, zipfile
p = argparse.ArgumentParser()
p.add_argument("ipa", type=pathlib.Path)
p.add_argument("--base-url", required=True)
p.add_argument("--output", type=pathlib.Path, required=True)
a = p.parse_args()
if not a.base_url.startswith("https://"):
    p.error("HTTPS required")
with zipfile.ZipFile(a.ipa) as z:
    matches = [n for n in z.namelist() if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", n)]
    if len(matches) != 1: p.error("Expected one main app")
    info = plistlib.loads(z.read(matches[0]))
if info.get("CFBundleDisplayName") != "IPAStore" or info.get("CFBundleIdentifier") != "com.ipastore.app":
    p.error("IPAStore branding and identifier must be present")
base = a.base_url.rstrip("/")
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
version = {"version": str(info["CFBundleShortVersionString"]), "date": now, "size": a.ipa.stat().st_size, "downloadURL": base+"/IPAStore.ipa"}
apps = [{"name":"IPAStore","bundleIdentifier":"com.ipastore.app","developerName":"IPAStore contributors","iconURL":base+"/IPAStore.png","localizedDescription":"Independent GPL-3.0 Feather fork.","versions":[version],**version,"versionDate":now,"appPermissions":{}}]
seen = {"com.ipastore.app","thewonderofyou.feather"}
for source in json.loads(pathlib.Path("catalog/sources.json").read_text()):
    req = urllib.request.Request(source["url"], headers={"User-Agent":"IPAStore catalog builder"})
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            if not res.url.startswith("https://"): raise ValueError("Non-HTTPS redirect")
            data = json.load(res)
        if not isinstance(data,dict): raise ValueError("Invalid source")
    except (OSError, ValueError) as exc:
        print(f"Skipping unavailable developer feed: {source['url']} ({type(exc).__name__})")
        continue
    for app in data.get("apps",[]):
        bundle = str(app.get("bundleIdentifier","")).lower()
        if not bundle or bundle in seen or app.get("name") not in source["names"] or app.get("marketplaceID"): continue
        versions = app.get("versions") or []
        if not str(app.get("iconURL","")).startswith("https://"): continue
        if versions and not all(str(v.get("downloadURL","")).startswith("https://") for v in versions): continue
        if not versions and not str(app.get("downloadURL","")).startswith("https://"): continue
        apps.append(app)
        seen.add(bundle)
a.output.write_text(json.dumps({"name":"IPAStore Official","identifier":"com.ipastore.app.source","iconURL":base+"/IPAStore.png","apps":apps,"news":[]},indent=2,ensure_ascii=False)+"\n")
