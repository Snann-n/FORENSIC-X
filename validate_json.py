import json

try:
    with open('core/knowledge_base.json', 'r') as f:
        json.load(f)
    print("JSON is valid.")
except json.JSONDecodeError as e:
    print(f"Invalid JSON: {e}")
