cpp_path = r'D:\Projet IA\Gemini\Mod dual screen zelda totk\eden-duo-companions\native\modules\0100F2C0115B6000.cpp'
with open(cpp_path, 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace(r'\xa8ches', r'\xa8" "ches')
with open(cpp_path, 'w', encoding='utf-8') as f:
    f.write(text)
print('Fixed hex escape')
