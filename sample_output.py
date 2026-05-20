import json

with open("boericke_remedies.json", "r", encoding="utf-8") as f:
    data = json.load(f)

with open("sample_output.json", "w", encoding="utf-8") as f:
    json.dump(data[:5], f, indent=2, ensure_ascii=False)

print("sample_output.json created")