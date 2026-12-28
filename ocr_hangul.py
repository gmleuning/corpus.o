"""
OCRmyPDF plugin used by ocr_worker.py for Korean.
Tesseract's page layout (hOCR) gives Korean one syllable at a time, and OCRmyPDF counts Korean among the languages written
without spaces, so a phrase could not be found in the finished PDF. Tesseract's plain text of the same page has the words
right: this puts the syllables back together by it, and marks the paragraphs so that spaces are written between words.
"""
import logging, re
from xml.etree import ElementTree as ET
from ocrmypdf import hookimpl
from ocrmypdf.builtin_plugins.tesseract_ocr import TesseractOcrEngine

log = logging.getLogger(__name__)
BOX = re.compile(r'bbox (-?\d+) (-?\d+) (-?\d+) (-?\d+)')


def box(el):
    m = BOX.search(el.get('title', ''))
    return [int(v) for v in m.groups()] if m else None


def join_words(hocr, text):
    tree = ET.parse(hocr)
    root = tree.getroot()
    lines = []
    for el in root.iter():
        words = [w for w in list(el) if w.get('class') == 'ocrx_word']
        if words: lines.append((el, words))
    chars = lambda w: re.sub(r'\s', '', ''.join(w.itertext()))
    # starts[i]: the i-th printed character of the page begins a word
    starts, fresh = [], True
    for ch in text:
        if ch.isspace(): fresh = True
        else: starts.append(fresh); fresh = False
    same = ''.join(chars(w) for _, ws in lines for w in ws) == re.sub(r'\s', '', text)
    if not same: log.info('Korean: text and layout differ, words joined by the gaps between syllables')
    at = 0
    for line, words in lines:
        prev = None
        for w in words:
            t, b = chars(w), box(w)
            if not t or not b: at += len(t); continue
            if prev is None: joined = False
            elif same: joined = not starts[at]
            else: joined = b[0] - prev[1][2] < 0.35 * max(b[3] - b[1], prev[1][3] - prev[1][1])
            at += len(t)
            if joined:
                pw, pb = prev
                pb = [min(pb[0], b[0]), min(pb[1], b[1]), max(pb[2], b[2]), max(pb[3], b[3])]
                s = chars(pw) + t
                for c in list(pw): pw.remove(c)
                pw.text = s
                pw.set('title', BOX.sub('bbox {} {} {} {}'.format(*pb), pw.get('title')))
                line.remove(w)
                prev = (pw, pb)
            else: prev = (w, b)
    for el in root.iter():
        if el.get('lang') == 'kor': el.set('lang', 'und')
    if root.tag.startswith('{'): ET.register_namespace('', root.tag[1:].split('}')[0])
    tree.write(hocr, encoding='utf-8', xml_declaration=True)


class HangulEngine(TesseractOcrEngine):
    @staticmethod
    def generate_hocr(input_file, output_hocr, output_text, options):
        TesseractOcrEngine.generate_hocr(input_file, output_hocr, output_text, options)
        try:
            with open(output_text, encoding='utf-8') as f: join_words(str(output_hocr), f.read())
        except Exception as e:                              # the page keeps the text as Tesseract gave it
            log.warning('Korean words not joined: %s', e)


@hookimpl
def get_ocr_engine():
    return HangulEngine()
