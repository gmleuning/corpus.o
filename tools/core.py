"""CORE <-> corpus.o: the same plugin under two names.

CORE is the home install (~/Documents/CORE/.obsidian/plugins/core, id `core`); corpus.o is the release
(this repo, id `corpus-o`). The code is the same; only names differ: CSS classes and view types (core-* / corpus-*),
the obsidian:// handler, the log path in error filters, the wordmark and the name in messages.

    python tools/core.py install          repo -> CORE build, written into the home plugin folder (old files kept as .bak)
    python tools/core.py pull              home CORE -> corpus.o names, written over this repo's main.js and styles.css; the OCR programs are copied
    python tools/core.py to-core IN OUT    convert one file (main.js or styles.css) to CORE names
    python tools/core.py to-corpus IN OUT  convert one file to corpus.o names
"""
import datetime, json, os, re, shutil, sys

HOME = os.path.join(os.path.expanduser('~'), 'Documents', 'CORE', '.obsidian', 'plugins', 'core')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE_MANIFEST = {
    'id': 'core', 'name': 'CORE', 'minAppVersion': '1.5.0',
    'description': 'The writing desk: pieces and their desks, the calendar, desk scripts, alongside library-reader. Home build of corpus.o.',
    'author': 'Grant Leuning', 'isDesktopOnly': True,
}
KEEP = '\0KEEP\0'


def to_core(s, css=False):
    s = s.replace('\r\n', '\n')
    if css:
        s = s.replace('font-size: 120px; line-height: 1;', 'font-size: 170px; line-height: 1;')   # the wordmark: CORE is half as long
        return re.sub(r'\bcorpus-(?=[a-z])', 'core-', s)
    # corpus.o registers both handlers; CORE only its own
    s = s.replace("    this.registerObsidianProtocolHandler('corpus-o', openPara);\n", '')
    s = s.replace("this.registerObsidianProtocolHandler('core', openPara);   // links written before the rename to corpus.o",
                  "this.registerObsidianProtocolHandler('core', openPara);")
    s = s.replace(r'plugins[\\/]corpus-o[\\/]', r'plugins[\\/]core[\\/]')
    s = s.replace('plugins/corpus-o/', 'plugins/core/').replace('obsidian://corpus-o?', 'obsidian://core?')
    s = s.replace(r'(?:CORE|corpus\.o)', KEEP)
    s = re.sub(r'\bcorpus-(?=[a-z])', 'core-', s)
    s = s.replace('__corpus', '__core')
    s = s.replace("for (const ch of 'corpus.o')", "for (const ch of 'CORE')")
    s = s.replace('corpus.o', 'CORE')
    return s.replace(KEEP, r'(?:CORE|corpus\.o)')


def to_corpus(s, css=False):
    s = s.replace('\r\n', '\n')
    if css:
        s = s.replace('font-size: 170px; line-height: 1;', 'font-size: 120px; line-height: 1;')
        return re.sub(r'\bcore-(?=[a-z])', 'corpus-', s)
    s = s.replace("    this.registerObsidianProtocolHandler('core', openPara);\n",
                  "    this.registerObsidianProtocolHandler('corpus-o', openPara);\n"
                  "    this.registerObsidianProtocolHandler('core', openPara);   // links written before the rename to corpus.o\n")
    s = s.replace(r'plugins[\\/]core[\\/]', r'plugins[\\/]corpus-o[\\/]')
    s = s.replace('plugins/core/', 'plugins/corpus-o/').replace('obsidian://core?', 'obsidian://corpus-o?')
    s = s.replace(r'(?:CORE|corpus\.o)', KEEP)
    s = re.sub(r'\bcore-(?=[a-z])', 'corpus-', s)
    s = s.replace('__core', '__corpus')
    s = s.replace("for (const ch of 'CORE')", "for (const ch of 'corpus.o')")
    # "CORE" also names the vault (the backup, the state marker written into notes): those lines keep it
    s = '\n'.join(l if VAULT_CORE.search(l) else re.sub(r'\bCORE\b', 'corpus.o', l) for l in s.split('\n'))
    return s.replace(KEEP, r'(?:CORE|corpus\.o)')


VAULT_CORE = re.compile(r"rewritten by CORE|[Bb]ack ?up|CORE looks|(in|with|scans) CORE\b(?!')|CORE ->|CORE now")


def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8', newline='\n').write(s)


def install():
    version = json.loads(rd(os.path.join(REPO, 'manifest.json')))['version']
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M')
    for name in ('main.js', 'styles.css', 'manifest.json'):
        p = os.path.join(HOME, name)
        if os.path.exists(p): shutil.copy2(p, f'{p}.bak-{stamp}')
    wr(os.path.join(HOME, 'main.js'), to_core(rd(os.path.join(REPO, 'main.js'))))
    wr(os.path.join(HOME, 'styles.css'), to_core(rd(os.path.join(REPO, 'styles.css')), css=True))
    wr(os.path.join(HOME, 'manifest.json'), json.dumps(dict(CORE_MANIFEST, version=version), indent=2) + '\n')
    print(f'CORE {version} installed in {HOME} (old files kept as *.bak-{stamp})')


def pull():
    wr(os.path.join(REPO, 'main.js'), to_corpus(rd(os.path.join(HOME, 'main.js'))))
    wr(os.path.join(REPO, 'styles.css'), to_corpus(rd(os.path.join(HOME, 'styles.css')), css=True))
    for name in ('ocr_worker.py', 'ocr_hangul.py'): shutil.copy2(os.path.join(HOME, name), os.path.join(REPO, name))
    print('CORE pulled into the repo with corpus.o names; check the diff before releasing.')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'install': install()
    elif cmd == 'pull': pull()
    elif cmd in ('to-core', 'to-corpus'):
        src, out = sys.argv[2], sys.argv[3]
        f = to_core if cmd == 'to-core' else to_corpus
        wr(out, f(rd(src), css=src.endswith('.css')))
    else: print(__doc__)
