#!/usr/bin/env python3
"""Publish only weekly posts whose scheduled time has arrived."""
import hashlib
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

def main():
    queue = Path(sys.argv[1])
    root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path('.')
    now = datetime.now(timezone.utc)
    manifest = json.loads((queue / 'manifest.json').read_text(encoding='utf-8'))
    changed = []
    published = []

    # Validate everything before writing.
    pending = []
    for item in manifest:
        when = datetime.fromisoformat(item['publish_at'])
        if when.tzinfo is None:
            raise SystemExit('Missing timezone for week %s' % item['week'])
        dest_path = Path(item['destination'])
        if dest_path.is_absolute() or '..' in dest_path.parts or dest_path.parent != Path('weekly'):
            raise SystemExit('Unsafe destination: %s' % dest_path)
        dest = root / dest_path
        data = (queue / item['source']).read_bytes()
        if hashlib.sha256(data).hexdigest() != item['sha256']:
            raise SystemExit('Checksum mismatch for week %s' % item['week'])
        if when <= now:
            published.append(item)
            if dest.exists():
                if dest.read_bytes() != data:
                    print('Keeping existing edited file: %s' % dest)
            else:
                pending.append((dest, data, item))
        elif dest.exists():
            raise SystemExit('Future post already exists at publication path: %s' % dest)

    if not pending:
        print('No newly due posts.')
        return

    (root / 'weekly').mkdir(exist_ok=True)
    for dest, data, item in pending:
        dest.write_bytes(data)
        changed.append(item)
        print('Published week %s: %s' % (item['week'], item['destination']))

    entries = []
    for item in reversed(published):
        when = datetime.fromisoformat(item['publish_at'])
        entries.append('<li><a href="%s">%s</a> — <time datetime="%s">%s</time></li>' % (
            html.escape(Path(item['destination']).name, quote=True),
            html.escape(item['title']),
            html.escape(item['publish_at'], quote=True),
            '%d %s' % (when.day, when.strftime('%B %Y'))))
    template = (queue / 'index_template.html').read_text(encoding='utf-8')
    (root / 'weekly' / 'index.html').write_text(template.replace('{{ITEMS}}', '\n'.join(entries)), encoding='utf-8')

if __name__ == '__main__':
    main()
