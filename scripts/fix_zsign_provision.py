"""Fix inconsistent provisioning retention in the pinned Zsign dependency.
Preserve all certificate and signature checks. Apply before compiling.
"""
from pathlib import Path
import subprocess

root = Path("Zsign")
expected = "c4ba9da4283031c07efa03bce42c4b8602d22e73"
actual = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
if actual != expected:
    raise SystemExit("Unexpected Zsign revision; review provisioning patch before updating.")
p = root / "src/bundle.cpp"
s = p.read_text()
old = "if (!pSignAsset->m_strProvData.empty()) {\n\t\tif (bRemoveProvision) {"
new = "if (!pSignAsset->m_strProvData.empty()) {\n\t\tif (!bRemoveProvision) {"
if s.count(old) == 1 and s.count(new) == 0:
    s = s.replace(old, new, 1)
elif s.count(old) != 0 or s.count(new) != 1:
    raise SystemExit("Unexpected provisioning write logic")
# Resource sealing already removes the profile only when removal is requested.
assert 'if (m_bRemoveProvision && strKey == "embedded.mobileprovision")' in s
assert "m_bRemoveProvision = bRemoveProvision;" in s
assert s.count(new) == 1
p.write_text(s)
print("Zsign: retain supplied provisioning profile when removal is disabled.")
