from pathlib import Path

path = Path('addons/maintenance_tracker/data/maintenance_demo_data.xml')
text = path.read_text(encoding='utf-8')
lines = text.splitlines()
out = []
inside_ticket = False
for line in lines:
    stripped = line.strip()
    if stripped.startswith('<record') and 'model="maintenance.ticket"' in stripped:
        inside_ticket = True
        out.append(line)
        continue
    if inside_ticket and stripped.startswith('</record>'):
        inside_ticket = False
        out.append(line)
        continue
    if inside_ticket and (stripped.startswith('<field name="name">MT') or stripped.startswith('<field name="tracking_code">')):
        continue
    out.append(line)

path.write_text('\n'.join(out) + '\n', encoding='utf-8')
print('Seeder fixed.')
