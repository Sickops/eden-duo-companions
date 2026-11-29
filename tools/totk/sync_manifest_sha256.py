import hashlib, json

so_path = 'eden-duo-companions/packages/TearsOfTheKingdom/dualscreen/modules/android-arm64-v8a/0100F2C0115B6000.so'
with open(so_path, 'rb') as f:
    current_sha256 = hashlib.sha256(f.read()).hexdigest()

print(f"Calculated SHA256 of .so: {current_sha256}")

mf_path = 'eden-duo-companions/packages/TearsOfTheKingdom/dualscreen/manifest.json'
with open(mf_path, 'r', encoding='utf-8') as f:
    mf = json.load(f)

# Update sha256 in manifest
mf['module']['libraries']['android-arm64-v8a']['sha256'] = current_sha256

with open(mf_path, 'w', encoding='utf-8') as f:
    json.dump(mf, f, indent=2, ensure_ascii=False)

print(f"Updated {mf_path} with new sha256!")
