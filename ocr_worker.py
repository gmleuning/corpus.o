"""
CORE's OCR worker: lists the PDFs in the vault, splits two-page scans, and gives scanned pages a text layer.
Started by the OCR queue tab in CORE (main.js, "the OCR queue"); it can also be run by hand:

  python ocr_worker.py scan                 look at every PDF (read only) and write ocr-results.json
  python ocr_worker.py run                  work through the queue, one file at a time
  python ocr_worker.py restore "<path>"     put a file's original back

Four files beside this one, each written by one side only, so the queue can be edited while a run is going:
  ocr-queue.json    written by CORE: what to do and in what order, and the "stop after this file" flag
  ocr-results.json  written here: what the scan found in each PDF, and what happened to each one that was run
  ocr-status.json   written here: what is being done now
  ocr-worker.log    written here: the full output, for diagnosis

A PDF is changed only at the very end of its turn. The work is done on a copy in <home>/.core-ocr/work; the result is
checked (page count, text, highlights); the original is copied to the originals folder and the copy compared; then the
result takes the original's place under the same name, so links to it still hold. A failure or a stop at any earlier
point leaves the PDF as it was.

Needs Python 3.13 with ocrmypdf, pikepdf, PyMuPDF and numpy; Tesseract; Ghostscript. Languages beyond English come from
the models NAPS2 has downloaded.
"""
import argparse, ctypes, hashlib, json, os, re, shutil, subprocess, sys, threading, time, traceback, unicodedata
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get('CORE_OCR_HOME') or Path.home() / '.core-ocr')
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
TEXT_MIN = 25          # characters for a page to count as having text
WIDE = 1.15            # width / height from which a page can be a two-page scan
LANGS = {'eng', 'kor', 'fra', 'deu', 'spa', 'chi_sim', 'jpn_vert', 'grc'}
SKIP_DIRS = {'_del', 'node_modules', '_snapshots'}
for d in (r'C:\Program Files\Tesseract-OCR', r'C:\Program Files\gs\gs10.08.1\bin'):
    if os.path.isdir(d) and d.lower() not in os.environ.get('PATH', '').lower():
        os.environ['PATH'] = os.environ.get('PATH', '') + os.pathsep + d

nfc = lambda s: unicodedata.normalize('NFC', s)
now = lambda: int(time.time() * 1000)


def lp(p):
    """A path Windows takes at any length."""
    p = os.path.abspath(str(p))
    return p if os.name != 'nt' or p.startswith('\\\\') else '\\\\?\\' + p


def read_json(p, default):
    for i in range(5):
        try:
            with open(p, encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return default
        except (PermissionError, json.JSONDecodeError):   # being replaced this moment
            time.sleep(0.2)
    raise RuntimeError(f'{p} cannot be read')


def write_json(p, data):
    tmp = f'{p}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    for i in range(50):
        try:
            return os.replace(tmp, p)
        except PermissionError:                            # CORE is reading it
            time.sleep(0.1)
    os.replace(tmp, p)


# ---------------------------------------------------------------- looking at a PDF
def gutter(gray):
    """Where the two pages of a spread meet: (position as a fraction of the width, how much text runs through it).
    Printed text makes a column of pixels change often from top to bottom; a blank margin or an even shadow does not.
    0 is a clean gutter, 1 is as busy as the text itself; None means the page is too empty to say."""
    import numpy as np
    h, w = gray.shape
    g = gray[int(h * .1):int(h * .9)].astype(np.int16)
    busy = (np.abs(np.diff(g, axis=0)) > 40).mean(axis=0)
    k = max(1, w // 100)
    busy = np.convolve(busy, np.ones(k) / k, mode='same')
    left, right = np.median(busy[int(w * .15):int(w * .4)]), np.median(busy[int(w * .6):int(w * .85)])
    ref = max(left, right)
    if ref < 0.01:
        return 0.5, None, False
    lo, hi = int(w * .42), int(w * .58)
    best = busy[lo:hi].min()
    ok = busy <= best + 0.1 * ref
    cols = [c for c in range(lo, hi) if ok[c]]
    c = min(cols, key=lambda c: abs(c - w / 2))
    a = b = c
    while a > int(w * .3) and ok[a - 1]: a -= 1
    while b < int(w * .7) and ok[b + 1]: b += 1
    return (a + b) / 2 / w, float(best / ref), bool(min(left, right) >= 0.01)


def page_gray(page, px=700):
    import fitz, numpy as np
    z = px / max(1, page.rect.width)
    pm = page.get_pixmap(matrix=fitz.Matrix(z, z), colorspace=fitz.csGRAY, alpha=False, annots=False)
    return np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.stride)[:, :pm.width]


def spread(n, k):
    return sorted({round(i * (n - 1) / max(1, k - 1)) for i in range(k)}) if n > k else list(range(n))


def guess_lang(name, sample, script=''):
    t = name + ' ' + sample
    n = lambda pat: len(re.findall(pat, t))
    if script == 'Latin':                                  # the page itself is in Latin letters, whatever the file name is in
        rest = re.sub('[^\x00-\u024f]+', ' ', name)
        if re.search('[\uac00-\ud7a3]', name): return 'eng' if len(re.findall('[A-Za-z]{3,}', rest)) >= 2 else 'kor+eng'
        t = rest
    hangul, kana, han, greek = n('[\uac00-\ud7a3]'), n('[\u3040-\u30ff]'), n('[\u4e00-\u9fff]'), n('[\u0370-\u03ff\u1f00-\u1fff]')
    if hangul >= 2 or script in ('Hangul', 'Korean'): return 'kor'       # with English added, Hangul words are misread as Latin ones
    if kana >= 2 or script == 'Japanese': return 'jpn_vert+eng'
    if han >= 2 or script == 'Han': return 'chi_sim+eng'
    if greek > 40 or script == 'Greek': return 'grc+eng'
    words = re.findall(r"[^\W\d_]+", t.lower())
    if not words: return 'eng'
    share = lambda s: sum(w in s for w in words) / len(words)
    en = share({'the', 'of', 'and', 'in', 'to', 'a', 'is', 'for', 'an', 'on', 'with'})
    best = max((share({'le', 'la', 'les', 'des', 'du', 'et', 'une', 'un', 'dans', 'au', 'aux', 'sur', 'l', 'd', 'qui', 'que'}), 'fra+eng'),
               (share({'der', 'die', 'das', 'und', 'den', 'von', 'zur', 'zum', 'ist', 'ein', 'eine', 'des', 'nicht'}), 'deu+eng'),
               (share({'el', 'los', 'las', 'y', 'del', 'una', 'en', 'por', 'que', 'para', 'con', 'la', 'de'}), 'spa+eng'))
    return best[1] if best[0] >= 0.15 and best[0] > 1.5 * en else 'eng'


def page_script(page):
    """The writing system Tesseract sees on a page: 'Latin', 'Hangul', 'Han'… or ''."""
    try:
        png = page.get_pixmap(dpi=150, annots=False).tobytes('png')
        r = subprocess.run(['tesseract', 'stdin', 'stdout', '--psm', '0'], input=png, capture_output=True, timeout=40, creationflags=NO_WINDOW)
        out = r.stdout.decode('utf-8', 'replace')
        s, c = re.search(r'Script: (\S+)', out), re.search(r'Script confidence: ([\d.]+)', out)
        return s.group(1) if s and c and float(c.group(1)) >= 1 else ''
    except Exception:
        return ''


def open_pdf(path):
    import fitz
    fitz.TOOLS.mupdf_display_errors(False)
    if len(str(path)) < 250:
        return fitz.open(str(path))
    with open(lp(path), 'rb') as f:
        return fitz.open(stream=f.read(), filetype='pdf')


def look(path, name, want_script=True):
    """What one PDF is: pages, text layer, wide pages, highlights, and what it seems to need."""
    out = {}
    with open(lp(path), 'rb') as f:
        if b'%PDF' not in f.read(1024):
            return {'problem': 'not a PDF inside (perhaps an online-only or damaged file)'}
    doc = open_pdf(path)
    try:
        if doc.needs_pass:
            return {'problem': 'needs a password to open'}
        n = doc.page_count
        if not n:
            return {'problem': 'has no pages'}
        wide, marks = [], 0
        for i in range(n):
            r = doc.load_page(i).rect
            if r.height and WIDE <= r.width / r.height <= 2.4: wide.append(i)
            marks += sum(1 for a in doc.page_annot_xrefs(i) if a[1] in (0, 2, 8, 9, 10, 11, 15))
        text = scans = blank = 0
        sample, first_scan = [], None
        idx = spread(n, 24)
        for i in idx:
            p = doc.load_page(i)
            t = p.get_text()
            if len(t.strip()) >= TEXT_MIN:
                text += 1; sample.append(t[:1500])
            elif p.get_images():
                scans += 1
                if first_scan is None or abs(i - n / 2) < abs(first_scan - n / 2): first_scan = i
            else: blank += 1
        need = scans / max(1, scans + text)
        layer = 'none' if not text and scans else 'partial' if need >= 0.1 else 'full' if text else 'none'
        out.update(pages=n, layer=layer, need=round(need, 2), wide=len(wide), marks=marks, sampled=len(idx))
        if not text and not scans: out['note'] = 'no text and no page images found'
        # two pages to a sheet? Only for pages that are pictures: a slide or a landscape page made on a computer is not one
        if len(wide) >= max(1, n * 0.3):
            good = seen = 0
            for i in [wide[j] for j in spread(len(wide), 7)][:7]:
                p = doc.load_page(i)
                if not p.get_images(): continue
                if any(s['type'] != 3 for s in p.get_texttrace()): continue
                at, through, both = gutter(page_gray(p))
                if through is None: continue
                seen += 1; good += through < 0.4 and both
            out['double'] = bool(seen and good >= seen * 0.6)
        script = ''
        if want_script and layer == 'none' and first_scan is not None:
            script = page_script(doc.load_page(first_scan))
        out['lang'] = guess_lang(name, ' '.join(sample), script)
        return out
    finally:
        doc.close()


def look_safe(path, name):
    try:
        return look(path, name)
    except Exception as e:
        return {'problem': f'could not be read: {e}'[:300]}


# ---------------------------------------------------------------- splitting
def split_box(box, rotate, f):
    """The unrotated boxes of the left and right halves, as they look on screen, of a page cut at fraction f of its shown width."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    r = rotate % 360
    if r == 0: c = x0 + f * w; return (x0, y0, c, y1), (c, y0, x1, y1)
    if r == 180: c = x1 - f * w; return (c, y0, x1, y1), (x0, y0, c, y1)
    if r == 90: c = y0 + f * h; return (x0, y0, x1, c), (x0, c, x1, y1)
    c = y1 - f * h
    return (x0, c, x1, y1), (x0, y0, x1, c)


def split_pdf(src, dst, order):
    """Cut every wide page in two. Nothing is redrawn: each half is the same page image behind a narrower window.
    order: 'lr' left page first, 'rl' right page first. Returns the new page count and the sheets whose gutter was unclear."""
    import pikepdf
    from pikepdf import Array, Name
    doc = open_pdf(src)
    cuts, weak = {}, []
    for i in range(doc.page_count):
        p = doc.load_page(i)
        if not p.rect.height or not WIDE <= p.rect.width / p.rect.height <= 2.4: continue
        at, through, _ = gutter(page_gray(p))
        cuts[i] = None if through is None or through > 0.5 else at
        if through is not None and through > 0.5: weak.append(i + 1)
    doc.close()
    if not cuts: raise RuntimeError('there are no wide pages to split')
    known = sorted(v for v in cuts.values() if v is not None)
    usual = known[len(known) // 2] if known else 0.5       # where the gutter is unclear, cut where the other sheets were cut
    with pikepdf.open(src) as pdf:
        for i in sorted(cuts, reverse=True):
            page = pdf.pages[i]
            m, c = [float(v) for v in page.mediabox], [float(v) for v in page.cropbox]
            norm = lambda b: (min(b[0], b[2]), min(b[1], b[3]), max(b[0], b[2]), max(b[1], b[3]))
            m, c = norm(m), norm(c)
            box = (max(m[0], c[0]), max(m[1], c[1]), min(m[2], c[2]), min(m[3], c[3]))
            node, rotate = page.obj, 0
            while node is not None:
                if Name.Rotate in node: rotate = int(node.Rotate); break
                node = node.get(Name.Parent)
            halves = split_box(box, rotate, cuts[i] if cuts[i] is not None else usual)
            if order == 'rl': halves = halves[::-1]
            annots = list(page.obj.get(Name.Annots, []) or [])
            pdf.pages.insert(i + 1, page)                  # a second page object over the same contents
            for k, b in enumerate(halves):
                q = pdf.pages[i + k].obj
                q.MediaBox = Array([round(v, 3) for v in b]); q.CropBox = q.MediaBox
                for key in (Name.TrimBox, Name.BleedBox, Name.ArtBox):
                    if key in q: del q[key]
                mine = []
                for a in annots:
                    try: r = [float(v) for v in a.Rect]
                    except Exception: r = None
                    x, y = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2) if r else (b[0], b[1])
                    inside = b[0] <= x < b[2] and b[1] <= y < b[3]
                    if inside or (k == 0 and not any(h[0] <= x < h[2] and h[1] <= y < h[3] for h in halves)): mine.append(a)
                if mine: q.Annots = pdf.make_indirect(Array(mine))
                elif Name.Annots in q: del q[Name.Annots]
        n = len(pdf.pages)
        pdf.save(dst)
    return n, weak


# ---------------------------------------------------------------- OCR
def tessdata(langs):
    """One folder with Tesseract's own settings and every language model on this laptop."""
    d = HOME / 'tessdata'
    d.mkdir(parents=True, exist_ok=True)
    exe = shutil.which('tesseract')
    if not exe: raise RuntimeError('Tesseract is not installed')
    own = Path(exe).parent / 'tessdata'
    naps = Path(os.environ.get('APPDATA', '')) / 'NAPS2' / 'components' / 'tesseract4'
    for sub in ('configs', 'tessconfigs'):
        if (own / sub).is_dir() and not (d / sub).is_dir(): shutil.copytree(own / sub, d / sub)
    for f in ['pdf.ttf', 'osd.traineddata'] + [f'{l}.traineddata' for l in langs]:
        if (d / f).is_file(): continue
        # NAPS2 keeps a "best" and a "fast" model of each language. "fast" is used: as accurate on these scans, quicker, and
        # for Korean, Chinese and Japanese "best" puts a space between all characters, so that words can't be searched for.
        for at in (own,) if f in ('pdf.ttf', 'osd.traineddata') else (naps / 'fast', own):
            if (at / f).is_file():
                shutil.copy2(at / f, d / (f + '.part')); os.replace(d / (f + '.part'), d / f); break
        else:
            raise RuntimeError(f'there is no Tesseract model for "{f.split(".")[0]}": in NAPS2, add the language under OCR settings')
    return str(d)


def unclip_text(path):
    """OCRmyPDF (16.10) clips the text it adds to the page's own box, but in the text's coordinates, which start at 0,0. On a
    page whose corner is elsewhere (every right half of a split sheet, and cropped PDFs) or that is shown rotated, that hides
    some or all of the text. Widen the clip."""
    import pikepdf
    from pikepdf import Array, Name
    fixed = 0
    with pikepdf.open(path, allow_overwriting_input=True) as pdf:
        for page in pdf.pages:
            b = [float(v) for v in page.mediabox]
            m = max(abs(b[2] - b[0]), abs(b[3] - b[1])) * 1.05
            for key, x in (page.obj.get(Name.Resources, {}).get(Name.XObject, {}) or {}).items():
                if str(key).startswith('/OCR-') and Name.BBox in x: x.BBox = Array([0, 0, round(m, 2), round(m, 2)]); fixed += 1
        if fixed: pdf.save(path)
    return fixed


def facts(path):
    """Pages, pages with text, characters and marks, over the whole file."""
    doc = open_pdf(path)
    try:
        chars = [len(re.sub(r'\s', '', doc.load_page(i).get_text())) for i in range(doc.page_count)]
        marks = sum(1 for i in range(doc.page_count) for a in doc.page_annot_xrefs(i) if a[1] in (0, 2, 8, 9, 10, 11, 15))
        return {'pages': len(chars), 'withText': sum(c >= TEXT_MIN for c in chars), 'chars': sum(chars), 'marks': marks}
    finally:
        doc.close()


def sha(p):
    h = hashlib.sha1()
    with open(lp(p), 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


class Worker:
    def __init__(self, a):
        self.vault = Path(a.vault).resolve()
        self.state = Path(a.state).resolve()
        self.folders = [f.strip().strip('/') for f in a.folders.split('|') if f.strip()]
        self.originals = a.originals.strip('/')
        self.logfile = a.log
        self.jobs = max(1, a.jobs)
        self.queue_p, self.results_p = self.state / 'ocr-queue.json', self.state / 'ocr-results.json'
        self.status_p, self.log_p = self.state / 'ocr-status.json', self.state / 'ocr-worker.log'
        self.status = {}
        self.lock = threading.Lock()

    # ---- what is going on now
    def say(self, **kw):
        with self.lock:
            self.status.update(kw, beat=now(), pid=os.getpid())
            try: write_json(self.status_p, self.status)
            except OSError: pass

    def beat(self):
        while True:
            time.sleep(5)
            if not self.status.get('running'): return
            self.say()

    def log(self, msg):
        with open(self.log_p, 'a', encoding='utf-8') as f:
            f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}\n')

    def begin(self, what):
        """One worker at a time. The lock is the system's own, so it goes when the process does, however it ends."""
        HOME.mkdir(parents=True, exist_ok=True)
        self.lockf = open(self.state / 'ocr-worker.lock', 'a+')
        if os.name == 'nt':
            import msvcrt
            self.lockf.seek(0)
            try: msvcrt.locking(self.lockf.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                print('The OCR worker is already running.', file=sys.stderr); sys.exit(3)
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)   # below normal: the laptop stays usable
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)                                    # no sleep while it works
        if self.log_p.exists() and self.log_p.stat().st_size > 5_000_000: os.replace(self.log_p, f'{self.log_p}.old')
        was = read_json(self.status_p, {})                 # a run that was cut off while saving can leave its temporary file
        if was.get('running') and was.get('current'):
            for t in (self.vault / was['current']).parent.glob('.ocr-*.tmp'): t.unlink(missing_ok=True)
        self.status = {'running': what, 'started': now(), 'current': '', 'phase': '', 'done': 0, 'total': 0}
        self.say()
        threading.Thread(target=self.beat, daemon=True).start()

    def real(self, rel):
        """The file on disk for a vault path; accents and Hangul may be stored composed or decomposed."""
        p = self.vault / rel
        if os.path.exists(lp(p)): return p
        d = self.vault
        for part in rel.split('/'):
            hit = d / part
            if not os.path.exists(lp(hit)):
                try: hit = next(d / x for x in os.listdir(lp(d)) if nfc(x) == nfc(part))
                except (StopIteration, OSError): return None
            d = hit
        return d

    # ---- scan
    def pdfs(self):
        skip = nfc(self.originals)
        for top in self.folders:
            for d, dirs, files in os.walk(self.vault / top):
                rel = nfc(Path(d).relative_to(self.vault).as_posix())
                dirs[:] = [x for x in dirs if not x.startswith('.') and x not in SKIP_DIRS and f'{rel}/{nfc(x)}' != skip]
                for f in files:
                    if f.lower().endswith('.pdf') and not f.startswith('.'):
                        yield f'{rel}/{nfc(f)}', Path(d) / f

    def scan(self):
        res = read_json(self.results_p, {'files': {}})
        old, new, todo = res['files'], {}, []
        for rel, p in self.pdfs():
            try: st = os.stat(lp(p))
            except OSError: continue
            sig = [st.st_size, int(st.st_mtime)]
            if rel in new: continue
            if rel in old and old[rel].get('sig') == sig: new[rel] = old[rel]
            else:
                new[rel] = {'sig': sig}
                if rel in old and 'run' in old[rel]: new[rel]['run'] = old[rel]['run']
                todo.append((rel, p))
        # a file that was moved or renamed keeps what is known about it
        gone = {tuple(e['sig']): e for r, e in old.items() if r not in new and e.get('sig')}
        for rel, p in list(todo):
            e = gone.get(tuple(new[rel]['sig']))
            if e and rel not in old: new[rel] = e; todo.remove((rel, p))
        todo.sort(key=lambda t: new[t[0]]['sig'][0])
        self.say(total=len(todo), phase='looking at PDFs')
        self.log(f'scan: {len(new)} PDFs, {len(todo)} new or changed')
        saved = time.time()
        with ProcessPoolExecutor(max_workers=max(2, min(5, (os.cpu_count() or 4) - 3))) as pool:
            jobs = {pool.submit(look_safe, str(p), rel.rsplit('/', 1)[-1]): rel for rel, p in todo}
            for k, j in enumerate(as_completed(jobs), 1):
                rel = jobs[j]
                try: found = j.result()
                except Exception as e: found = {'problem': f'could not be read: {e}'[:300]}
                new[rel] = {**{x: new[rel][x] for x in ('sig', 'run') if x in new[rel]}, **found}
                self.status.update(done=k, current=rel)
                if time.time() - saved > 15:                # what is known so far survives a stop
                    write_json(self.results_p, {'at': now(), 'partial': True, 'files': {r: e for r, e in new.items() if len(e) > 1}}); saved = time.time()
        write_json(self.results_p, {'at': now(), 'files': new})
        return len(new), len(todo)

    # ---- run
    def next_item(self, res, started):
        q = read_json(self.queue_p, {})
        if (q.get('stop') or 0) > started: return None, 0
        items = q.get('items') or {}
        order = [p for p in q.get('order') or [] if p in items]
        left = [p for p in order if items[p].get('state') == 'queued' and items[p].get('at', 0) > (res['files'].get(p, {}).get('run') or {}).get('at', 0)]
        return ((left[0], items[left[0]]) if left else None), len(left)

    def run(self):
        started, done, tried = self.status['started'], 0, set()
        while True:
            res = read_json(self.results_p, {'files': {}})
            item, left = self.next_item(res, started)
            if not item: break
            rel, want = item
            if (rel, want.get('at')) in tried: raise RuntimeError(f'"{rel}" came up twice in one run; is the clock right?')
            tried.add((rel, want.get('at')))
            self.say(current=rel, phase='starting', done=done, total=done + left, fileStarted=now())
            t0 = time.time()
            try:
                out = self.one(rel, want)
            except Exception as e:
                self.log(f'FAILED {rel}\n{traceback.format_exc()}')
                out = {'status': 'failed', 'why': str(e)[:500]}
            facts_now = out.pop('look', None)
            out.update(at=now(), seconds=round(time.time() - t0), lang=want.get('lang', ''), split=want.get('split', ''))
            e = res['files'].setdefault(rel, {})
            if facts_now: e = res['files'][rel] = facts_now
            e['run'] = out
            write_json(self.results_p, res)
            self.log(f'{out["status"]} {rel} ({out["seconds"]} s) {out.get("why", "")}')
            self.note(rel, out)
            done += 1
        return done

    def one(self, rel, want):
        import fitz
        src = self.real(rel)
        if not src: raise RuntimeError('the file is no longer there: it was moved, renamed or deleted')
        langs = [l for l in (want.get('lang') or 'eng').split('+') if l]
        if not langs or any(l not in LANGS for l in langs): raise RuntimeError(f'unknown language: {want.get("lang")}')
        split = want.get('split') if want.get('split') in ('lr', 'rl') else ''
        st = os.stat(lp(src))
        if shutil.disk_usage(HOME).free < st.st_size * 5 + 2_000_000_000: raise RuntimeError('not enough free disk space')
        work = HOME / 'work'
        shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
        try:
            a, b, c = work / 'in.pdf', work / 'split.pdf', work / 'out.pdf'
            shutil.copyfile(lp(src), a)
            self.say(phase='reading')
            before = facts(a)
            weak, pages = [], before['pages']
            if split:
                self.say(phase='splitting')
                pages, weak = split_pdf(str(a), str(b), split)
            else: b = a
            # A split sheet still carries the text of both its pages behind each half, so that hidden text is made again.
            redo = bool(split and before['chars'])
            self.say(phase=f'OCR of {pages} pages', pages=pages)
            env = {**os.environ, 'TESSDATA_PREFIX': tessdata(langs), 'PYTHONUTF8': '1', 'TMP': str(work), 'TEMP': str(work)}
            cmd = [sys.executable, '-m', 'ocrmypdf', '-l', '+'.join(langs), '--output-type', 'pdf', '--jobs', str(self.jobs), '--optimize', '1',
                   '--max-image-mpixels', '600', '--tesseract-timeout', '300', *(['--redo-ocr'] if redo else ['--skip-text', '--rotate-pages']),
                   *(['--plugin', str(HERE / 'ocr_hangul.py'), '--pdf-renderer', 'hocr'] if 'kor' in langs else []), str(b), str(c)]
            with open(self.log_p, 'a', encoding='utf-8') as lf:
                lf.write(f'--- {rel}\n'); lf.flush()
                r = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.PIPE, timeout=max(3600, pages * 90), creationflags=NO_WINDOW)
                err = r.stderr.decode('utf-8', 'replace')
                lf.write(err)
            if r.returncode:
                last = [l for l in err.strip().splitlines() if l.strip()]
                raise RuntimeError({8: 'the PDF is protected against changes', 4: 'OCRmyPDF made a file that failed its own check'}.get(r.returncode, (last or ['OCRmyPDF stopped'])[-1]))
            self.say(phase='checking')
            unclip_text(str(c))
            after = facts(c)
            if after['pages'] != pages: raise RuntimeError(f'the result has {after["pages"]} pages, not {pages}')
            if after['marks'] < before['marks']: raise RuntimeError(f'{before["marks"] - after["marks"]} highlights or notes would be lost')
            if not split and after['withText'] < before['withText']: raise RuntimeError('pages that had text would lose it')
            if redo and after['chars'] < before['chars'] * 0.5: raise RuntimeError('the new text is much shorter than the old')
            s2 = os.stat(lp(src))
            if (s2.st_size, s2.st_mtime_ns) != (st.st_size, st.st_mtime_ns): raise RuntimeError('the file was changed while it was being worked on')
            kept = self.keep_original(rel, src)
            self.say(phase='saving')
            self.put(c, src)
            poor = after['withText'] < pages * 0.7
            found = look_safe(str(src), rel.rsplit('/', 1)[-1])
            s3 = os.stat(lp(src))
            out = {'status': 'poor' if poor else 'done', 'pagesBefore': before['pages'], 'pages': pages, 'withText': after['withText'], 'original': kept,
                   'look': {'sig': [s3.st_size, int(s3.st_mtime)], **found}}
            if weak: out['weak'] = weak[:200]
            if poor: out['why'] = f'only {after["withText"]} of {pages} pages have readable text'
            return out
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def keep_original(self, rel, src):
        """Copy the original away, under a name of its own so that links by file name still find the working copy."""
        d, name = rel.rsplit('/', 1)
        stem = name[:-4]
        for k in range(1, 100):
            to = f'{self.originals}/{d}/{stem} (before OCR{"" if k == 1 else " " + str(k)}).pdf'
            if not os.path.exists(lp(self.vault / to)): break
        dst = self.vault / to
        os.makedirs(lp(dst.parent), exist_ok=True)
        shutil.copy2(lp(src), lp(dst))
        if sha(src) != sha(dst):
            os.remove(lp(dst)); raise RuntimeError('the original could not be copied safely')
        return to

    def put(self, new, dst):
        tmp = Path(dst).parent / f'.ocr-{os.getpid()}.tmp'
        try:
            shutil.copyfile(lp(new), lp(tmp))
            for i in range(20):
                try: return os.replace(lp(tmp), lp(dst))
                except PermissionError: time.sleep(1)
            raise RuntimeError('the PDF is open in another program; close it and queue it again')
        finally:
            if os.path.exists(lp(tmp)): os.remove(lp(tmp))

    def note(self, rel, out):
        """A line in the OCR log in the vault."""
        if not self.logfile: return
        p = self.vault / self.logfile
        what = {'done': 'done', 'poor': 'CHECK', 'failed': 'FAILED', 'restored': 'original put back'}[out['status']]
        bits = [what]
        if out.get('pages'): bits.append(f'{out["pagesBefore"]} sheets split into {out["pages"]} pages' if out['pages'] != out['pagesBefore'] else f'{out["pages"]} pages')
        if out.get('lang') and out['status'] != 'restored': bits.append(out['lang'])
        if out.get('weak'): bits.append('unclear gutter on sheets ' + ', '.join(map(str, out['weak'][:20])))
        if out.get('why'): bits.append(out['why'])
        try:
            fresh = not p.exists()
            os.makedirs(p.parent, exist_ok=True)
            with open(p, 'a', encoding='utf-8') as f:
                if fresh: f.write('# OCR log\n\nWritten by the OCR queue in CORE, one line for each PDF it has worked on.\n\n')
                f.write(f'- {time.strftime("%Y-%m-%d %H%M")} `{rel}`: {"; ".join(bits)}\n')
        except OSError as e: self.log(f'OCR log not written: {e}')

    def restore(self, rel):
        res = read_json(self.results_p, {'files': {}})
        e = res['files'].get(rel) or {}
        kept = (e.get('run') or {}).get('original')
        if not kept: raise RuntimeError('no original is recorded for this file')
        src, dst = self.vault / kept, self.real(rel)
        if not os.path.exists(lp(src)): raise RuntimeError(f'the original is not at {kept}')
        if not dst: raise RuntimeError('the file is no longer there')
        self.put(src, dst)
        if sha(src) != sha(dst): raise RuntimeError('the original did not copy back exactly')
        s = os.stat(lp(dst))
        out = {'status': 'restored', 'at': now(), 'original': kept}
        res['files'][rel] = {'sig': [s.st_size, int(s.st_mtime)], **look_safe(str(dst), rel.rsplit('/', 1)[-1]), 'run': out}
        write_json(self.results_p, res)
        self.note(rel, out)


def main():
    ap = argparse.ArgumentParser(description='The OCR worker behind CORE\'s OCR queue.')
    ap.add_argument('what', choices=['scan', 'run', 'restore'])
    ap.add_argument('path', nargs='?')
    ap.add_argument('--vault', default=str(HERE.parents[2]))
    ap.add_argument('--state', default=str(HERE))
    ap.add_argument('--folders', default='0_Sources|2_Research')
    ap.add_argument('--originals', default='0_Sources/0_0 RAWTEXT/_RAW/OCR originals')
    ap.add_argument('--log', default='_Dome/_Organization/OCR log.md')
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    w = Worker(a)
    w.begin(a.what)
    msg = ''
    try:
        if a.what == 'scan':
            n, k = w.scan(); msg = f'{n} PDFs, {k} looked at'
        elif a.what == 'run':
            n = w.run(); msg = f'{n} files worked on'
        else:
            w.restore(nfc(a.path or '')); msg = 'original put back'
    except Exception as e:
        w.log(f'{a.what} failed\n{traceback.format_exc()}')
        msg = f'stopped: {e}'
        print(msg, file=sys.stderr)
        w.say(running='', phase='', current='', ended=now(), message=msg, error=True)
        sys.exit(1)
    w.say(running='', phase='', current='', ended=now(), message=msg, error=False)
    print(msg)


if __name__ == '__main__':
    main()
