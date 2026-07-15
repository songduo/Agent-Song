#!/usr/bin/env python3
"""Extract crm-assistant.zip and write results to a report file."""
import zipfile, os

zip_path = "/Users/songmacbookairm5/Desktop/AgentNew/agent_skills/crm-assistant.zip"
output_dir = "/Users/songmacbookairm5/Desktop/AgentNew/agent_skills/crm-assistant"
report_path = "/Users/songmacbookairm5/Desktop/AgentNew/agent_skills/extract_report.txt"

lines = []

# Step 1: List zip contents
with zipfile.ZipFile(zip_path, 'r') as zf:
    lines.append("=== ZIP FILE CONTENTS ===")
    for info in zf.infolist():
        compress_ratio = (1 - info.compress_size / info.file_size) * 100 if info.file_size > 0 else 0
        lines.append(f"  Size: {info.file_size:>8} bytes  (compressed: {info.compress_size:>8} bytes)  {info.filename}")
    
    # Also print raw listing
    lines.append("\n--- Name-only listing ---")
    for name in zf.namelist():
        lines.append(f"  {name}")

    # Step 2: Extract all
    os.makedirs(output_dir, exist_ok=True)
    zf.extractall(output_dir)
    lines.append(f"\n=== EXTRACTED TO: {output_dir} ===")

# Step 3: Full directory structure
lines.append("\n=== DIRECTORY STRUCTURE ===")
for root, dirs, files in os.walk(output_dir):
    level = root.replace(output_dir, '').count(os.sep)
    indent = '  ' * level
    lines.append(f"{indent}{os.path.basename(root) or 'crm-assistant'}/")
    subindent = '  ' * (level + 1)
    for file in sorted(files):
        fpath = os.path.join(root, file)
        fsize = os.path.getsize(fpath)
        lines.append(f"{subindent}{file} ({fsize} bytes)")

# Step 4: Read SKILL.md
skill_md_path = os.path.join(output_dir, "SKILL.md")
if os.path.exists(skill_md_path):
    with open(skill_md_path, 'r') as f:
        skill_content = f.read()
    lines.append(f"\n=== SKILL.md CONTENT ===")
    lines.append(skill_content)
else:
    lines.append(f"\n=== SKILL.md NOT FOUND ===")
    # Look for any .md files
    lines.append("\nLooking for any .md files...")
    for root, dirs, files in os.walk(output_dir):
        for f in files:
            if f.endswith('.md'):
                fp = os.path.join(root, f)
                lines.append(f"  Found: {os.path.relpath(fp, output_dir)}")

# Step 5: List all extracted files with relative paths
lines.append("\n=== ALL EXTRACTED FILES (relative to crm-assistant/) ===")
for root, dirs, files in os.walk(output_dir):
    for file in sorted(files):
        full_path = os.path.join(root, file)
        rel_path = os.path.relpath(full_path, output_dir)
        lines.append(f"  {rel_path}")

with open(report_path, 'w') as f:
    f.write('\n'.join(lines))

print(f"Report written to {report_path}")
