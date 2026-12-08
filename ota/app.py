"""Private, temporary HTTPS OTA hosting for legitimately signed iOS packages."""
import hmac, os, pathlib, plistlib, re, secrets, shutil, tempfile, threading, time, zipfile
from urllib.parse import urlencode
from flask import Flask, Response, abort, jsonify, request, send_file

app = Flask(__name__)
MAX = 100 * 1024 * 1024
TTL = 15 * 60
app.config["MAX_CONTENT_LENGTH"] = MAX
root = pathlib.Path(tempfile.mkdtemp(prefix="ipastore-ota-"))
lock = threading.Lock()
token = os.environ.get("OTA_UPLOAD_TOKEN", "")
base = os.environ.get("OTA_PUBLIC_URL", os.environ.get("RENDER_EXTERNAL_URL", "")).rstrip("/")
def authorized():
    return bool(token) and hmac.compare_digest(request.headers.get("Authorization", ""), "Bearer " + token)
def sweep():
    for folder in root.iterdir():
        if folder.is_dir() and time.time() - folder.stat().st_mtime > TTL:
            shutil.rmtree(folder, ignore_errors=True)
def folder_for(key):
    if not re.fullmatch(r"[a-f0-9]{64}", key): abort(404)
    with lock:
        sweep()
        folder = root / key
        if not (folder / "manifest.plist").is_file(): abort(404)
        return folder
@app.after_request
def headers(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
@app.get("/")
def health():
    return jsonify(service="IPAStore OTA", configured=bool(token and base.startswith("https://")), retention_seconds=TTL)
@app.post("/v1/packages")
def upload():
    if not authorized(): abort(401)
    if not base.startswith("https://"): abort(503)
    if request.content_type != "application/octet-stream": abort(415)
    if request.content_length is None or not 0 < request.content_length <= MAX: abort(413)
    key = secrets.token_hex(32)
    with lock:
        sweep()
        if len(list(root.iterdir())) >= 4: abort(429)
        folder = root / key
        folder.mkdir(mode=0o700)
    try:
        ipa = folder / "app.ipa"
        with ipa.open("wb") as out:
            remaining = request.content_length
            while remaining:
                chunk = request.stream.read(min(remaining, 65536))
                if not chunk: raise ValueError("Incomplete upload")
                out.write(chunk)
                remaining -= len(chunk)
        with zipfile.ZipFile(ipa) as z:
            names = set(z.namelist())
            infos = [n for n in names if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", n)]
            if len(infos) != 1 or z.getinfo(infos[0]).file_size > 1024 * 1024: raise ValueError("Invalid application")
            prefix = infos[0].rsplit("/", 1)[0]
            if prefix + "/_CodeSignature/CodeResources" not in names or prefix + "/embedded.mobileprovision" not in names:
                raise ValueError("A signed and provisioned IPA is required")
            info = plistlib.loads(z.read(infos[0]))
            identifier = info["CFBundleIdentifier"]
            version = info["CFBundleVersion"]
            title = info.get("CFBundleDisplayName", info.get("CFBundleName", identifier))
            if not all(isinstance(v, str) and 0 < len(v) < 256 for v in (identifier, version, title)): raise ValueError("Invalid metadata")
        url = base + "/v1/packages/" + key
        manifest = {"items":[{"assets":[{"kind":"software-package","url":url+"/app.ipa"}],"metadata":{"bundle-identifier":identifier,"bundle-version":version,"kind":"software","title":title}}]}
        (folder/"manifest.plist").write_bytes(plistlib.dumps(manifest))
        return jsonify(manifestURL=url+"/manifest.plist",expiresIn=TTL), 201
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        return jsonify(error="Invalid or unsupported IPA; supply an authorized signed and provisioned app."), 400
@app.get("/v1/packages/<key>/manifest.plist")
def manifest(key):
    return send_file(folder_for(key)/"manifest.plist", mimetype="application/xml")
@app.get("/v1/packages/<key>/app.ipa")
def package(key):
    return send_file(folder_for(key)/"app.ipa", mimetype="application/octet-stream", conditional=True)
