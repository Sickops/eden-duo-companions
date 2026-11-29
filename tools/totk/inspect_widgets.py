with open('eden-duo/src/core/mods/mod_manifest.cpp', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('void ParseImageStyleKeys')
if idx != -1:
    print(text[idx:idx+2000])

idx2 = text.find('src_names')
if idx2 != -1:
    print("=== src_names ===\n", text[idx2-100:idx2+500])
