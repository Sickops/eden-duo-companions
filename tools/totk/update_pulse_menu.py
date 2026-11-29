manifest_path = r'eden-duo-companions/packages/TearsOfTheKingdom/dualscreen/manifest.json'
with open(manifest_path, 'r', encoding='utf-8') as f:
    text = f.read()

target = '''    "pulse_menu": {
      "kind": "button",
      "button": "Plus",
      "frames": 6,
      "repeat": 2,
      "gap": 50,
      "enabled_bind": "totk.pulse_menu"
    },'''

replacement = '''    "pulse_menu": {
      "kind": "button",
      "button": "Plus",
      "frames": 6,
      "repeat": 1,
      "enabled_bind": "totk.pulse_menu"
    },'''

assert target in text, "target not found"
text = text.replace(target, replacement)

with open(manifest_path, 'w', encoding='utf-8') as f:
    f.write(text)

print("SUCCESS: manifest.json updated!")
