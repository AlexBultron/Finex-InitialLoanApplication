import json
from pathlib import Path
GROUPS=json.loads(Path(__file__).with_name('industry.json').read_text())
ITEMS={r['id']:r['name'] for g in GROUPS.values() for r in g['requirements']}
CLIENT_IDS={k for k in ITEMS if k.startswith('E') and int(k[1:])<=18 or k.startswith('C') and int(k[1:])<=9}
CLIENT_FILES={'req_'+k.lower():ITEMS[k] for k in sorted(CLIENT_IDS)}
CI_FILES={'ci_'+k.lower():ITEMS[k] for k in ['V03','V04','V05','V06']}
