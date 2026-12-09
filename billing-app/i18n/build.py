"""Build the translation bundle and embed it in index.html.

keys.txt holds the English text, one phrase per line. Each <lang>.txt holds the
translation of the same line, in the same order. Run:  python3 i18n/build.py
"""
import json, os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
keys = open(os.path.join(here, 'keys.txt'), encoding='utf-8').read().rstrip('\n').split('\n')
assert len(keys) == len(set(keys)), 'duplicate keys: ' + str([k for k in keys if keys.count(k) > 1])
bundle, bad = {}, False
for f in sorted(os.listdir(here)):
    if not f.endswith('.txt') or f == 'keys.txt':
        continue
    lang = f[:-4]
    lines = open(os.path.join(here, f), encoding='utf-8').read().rstrip('\n').split('\n')
    if len(lines) != len(keys):
        print(f'{lang}: {len(lines)} lines, expected {len(keys)}')
        bad = True
        continue
    bundle[lang] = {k: v for k, v in zip(keys, lines) if v.strip() and v != k}
    print(f'{lang}: ok ({len(bundle[lang])} phrases)')
if bad or '--check' in sys.argv:
    sys.exit(1 if bad else 0)

js = 'window.I18N=' + json.dumps(bundle, ensure_ascii=False, separators=(',', ':')) + ';'
page = os.path.join(here, '..', 'index.html')
html = open(page, encoding='utf-8').read()
block = '<script id="i18n">' + js + '</script>'
if '<script id="i18n">' in html:
    html = re.sub(r'<script id="i18n">.*?</script>', lambda m: block, html, flags=re.S)
else:
    html = html.replace('\n<script>\n\'use strict\';', '\n' + block + '\n<script>\n\'use strict\';', 1)
    assert block in html, 'could not find the main script'
open(page, 'w', encoding='utf-8').write(html)
print('embedded', len(js) // 1024, 'KB into index.html')
