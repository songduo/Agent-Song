#!/usr/bin/env python3
import zipfile, os, json

zip_path = "/Users/songmacbookairm5/Desktop/AgentNew/agent_skills/crm-assistant.zip"
output_dir = "/Users/songmacbookairm5/Desktop/AgentNew/agent_skills/crm-assistant"

# Step 1: List contents
with zipfile.ZipFile(zip_path, 'r') as zf:
    print("=== ZIP FILE CONTENTS ===")
    for info in zf.infolist():
        print(f"  {info.file_size:>8}  {info.filename}")

    # Step 2: Extract
    zf.extractall(output_dir)
    print(f"\n=== EXTRACTED TO: {output_dir} ===")

# Step 3: List directory structure
print("\n=== DIRECTORY STRUCTURE ===")
for root, dirs, files in os.walk(output_dir):
    level = root.replace(output_dir, '').count(os.sep)
    indent = '  ' * level
    print(f"{indent}{os.path.basename(root)}/")
    subindent = '  ' * (level + 1)
    for file in files:
        fpath = os.path.join(root, file)
        fsize = os.path.getsize(fpath)
        print(f"{subindent}{file} ({fsize} bytes)")

# Step 4: Read SKILL.md if it exists
skill_md_path = os.path.join(output_dir, "SKILL.md")
if os.path.exists(skill_md_path):
    with open(skill_md_path, 'r') as f:
        content = f.read()
    print(f"\n=== SKILL.md CONTENT ===")
    print(content)
else:
    print(f"\n=== SKILL.md NOT FOUND ===")

# List ALL files
print("\n=== ALL FILES (with paths) ===")
for root, dirs, files in os.walk(output_dir):
    for file in files:
        full_path = os.path.join(root, file)
        rel_path = os.path.relpath(full_path, output_dir)
        print(f"  {rel_path}")
