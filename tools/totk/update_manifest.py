import json

manifest_path = 'eden-duo-companions/packages/TearsOfTheKingdom/dualscreen/manifest.json'

with open(manifest_path, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update SHA256
old_sha = '"sha256": "99f2465e3ec07660a700aa43314460bed2e305152e76a673ad5fe14a398ce130"'
new_sha = '"sha256": "650432a14f9a8dd976b0df9e73cdb3ef8dad4e3bf677b4258eba4a19179bb440"'
if old_sha in text:
    text = text.replace(old_sha, new_sha, 1)
    print("1. SHA256 updated")
else:
    print("1. Old SHA256 not found!")

# 2. Update enforce & enforce_gate
old_enforce = '  "enforce": [],'
new_enforce = '''  "enforce_gate": {
    "point": "totk.pulse_gate",
    "max": 10
  },
  "enforce": [
    { "action": "pulse_menu", "every_ms": 16 },
    { "action": "pulse_minus", "every_ms": 16 },
    { "action": "pulse_a", "every_ms": 16 }
  ],'''
if old_enforce in text:
    text = text.replace(old_enforce, new_enforce, 1)
    print("2. enforce_gate and enforce updated")
else:
    print("2. old_enforce not found!")

# 3. Add pulse_minus and pulse_a actions
old_actions = '''    "pulse_menu": {
      "kind": "button",
      "button": "Plus",
      "frames": 6,
      "repeat": 2,
      "gap": 55,
      "enabled_bind": "totk.pulse_menu"
    },'''

new_actions = '''    "pulse_menu": {
      "kind": "button",
      "button": "Plus",
      "frames": 6,
      "repeat": 2,
      "gap": 50,
      "enabled_bind": "totk.pulse_menu"
    },
    "pulse_minus": {
      "kind": "button",
      "button": "Minus",
      "frames": 6,
      "repeat": 1,
      "enabled_bind": "totk.pulse_minus"
    },
    "pulse_a": {
      "kind": "button",
      "button": "A",
      "frames": 6,
      "repeat": 1,
      "enabled_bind": "totk.pulse_a"
    },'''

if old_actions in text:
    text = text.replace(old_actions, new_actions, 1)
    print("3. pulse_minus and pulse_a actions added")
else:
    print("3. old_actions not found!")

with open(manifest_path, 'w', encoding='utf-8') as f:
    f.write(text)

# Validate JSON parses correctly
with open(manifest_path, 'r', encoding='utf-8') as f:
    parsed = json.load(f)
print("manifest.json validated as valid JSON! Actions count:", len(parsed["actions"]))
