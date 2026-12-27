"""Rebuilds the "download everything" packages of the website, docs/downloads/openatc-modular-*.zip.

Run it from anywhere after a change to a printed part, a macro or a page of the site:

    python docs/make_package.py            print the guides to PDF, build both ZIP files, refresh the ?v= codes of the pages
    python docs/make_package.py --check    only say whether the ZIP files are up to date (exit code 1 if not)

It needs Python 3.9 and Chrome or Chromium, nothing else. Set CHROME to its path if it is not found.
"""
import glob, hashlib, os, re, shutil, subprocess, sys, tempfile, zipfile

DOCS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(DOCS)
SITE = 'https://gwenoler.github.io/OpenATC/'
VERSION = r'\?v=[0-9a-f]{8}'

# Printed parts: file in hardware/stl, quantity in English, quantity in French
PARTS = {
    ('1-print-first', '1-imprimer-en-premier'): [
        ('modular/OpenATC-Dovetail-test-coupon', '1', '1'),
        ('modular/OpenATC-Head-dovetail-test-coupon', '1', '1')],
    ('2-each-pocket', '2-chaque-poste'): [
        ('modular/OpenATC-Modular-Base-holder', '1 per pocket', '1 par poste'),
        ('modular/OpenATC-Modular-Top-main-body', '1 per pocket', '1 par poste'),
        ('modular/OpenATC-Cover-pocket', '1 per pocket', '1 par poste'),
        ('OpenATC-Bottom-main-body', '1 per pocket', '1 par poste'),
        ('OpenATC-ER20-A-Nut-holder', '1 per pocket', '1 par poste'),
        ('OpenATC-Base-bottom-cover', '1 per pocket', '1 par poste'),
        ('OpenATC-Body-top-cover', '1 per pocket', '1 par poste')],
    ('3-once-per-row', '3-une-fois-par-rangee'): [
        ('modular/OpenATC-Head-left', '1', '1'),
        ('modular/OpenATC-End-cap-right', '1', '1'),
        ('modular/OpenATC-Sensor-prop', '2', '2'),
        ('modular/OpenATC-Screw-plug', '5', '5'),
        ('modular/OpenATC-Button-wrench', '1, a tool', '1, un outil')],
    ('4-optional-tpu', '4-option-tpu'): [
        ('OpenATC-Shock-absorber', '8 per pocket, in TPU, only if you do not use the belt',
         '8 par poste, en TPU, seulement si tu ne prends pas la courroie')],
}
MACROS = ['fluidnc/openatc_change.nc', 'linuxcnc/openatc_change.ngc']
# Page, name of its PDF in English, in French
GUIDES = [('build', '1-get-started', '1-demarrer'), ('manual', '2-assembly-manual', '2-manuel-de-montage'),
          ('setup', '3-setup', '3-reglages'), ('zero', '4-set-the-z-zero', '4-regler-le-z')]

README = ['''OpenATC modular: everything to build and set up a row

CAD and simulation only. Nothing has been printed, wired or run on a machine yet.
Print the two test coupons first, and make the first tests without a cutter.

guides/   start with 1-get-started.pdf: print settings and parts to buy
stl/      parts to print, in PETG unless noted, in millimetres, already turned the right way: do not rotate them
          Only Top-main-body and Bottom-main-body need supports
macros/   one macro for FluidNC, the same one for LinuxCNC: use only yours

Parts to print:
{parts}
Latest version, 3D view and source files: {site}
Original design by sn3ro, https://github.com/sn3ro/OpenATC
MIT License, see LICENSE.txt. You build and use it at your own risk.
''', '''OpenATC modulaire : tout pour fabriquer et régler une rangée

CAO et simulation seulement. Rien n'a encore été imprimé, câblé ni lancé sur une machine.
Imprime d'abord les deux éprouvettes, et fais les premiers essais sans fraise.

guides/   commence par 1-demarrer.pdf : réglages d'impression et pièces à acheter
stl/      pièces à imprimer, en PETG sauf mention contraire, en millimètres, déjà dans le bon sens : ne les retourne pas
          Seuls le corps haut (Top-main-body) et le corps bas (Bottom-main-body) demandent des supports
macros/   une macro pour FluidNC, la même pour LinuxCNC : ne prends que la tienne

Pièces à imprimer :
{parts}
Dernière version, vue 3D et fichiers sources : {site}fr/
Dessin d'origine de sn3ro, https://github.com/sn3ro/OpenATC
Licence MIT, voir LICENSE.txt. Tu fabriques et utilises tout cela à tes risques.
''']


def read(path):
    with open(path, 'rb') as f:
        return f.read()


def page(name, fr):
    return os.path.join(DOCS, 'fr' if fr else '', name + '.html')


def package(fr):
    return os.path.join(DOCS, 'downloads', f'openatc-modular-{"fr" if fr else "en"}.zip')


def sources(fr):
    """One code for everything the package is made from. The ?v= codes are left out: they follow the package itself."""
    files = [os.path.join(ROOT, 'hardware/stl', p[0] + '.stl') for parts in PARTS.values() for p in parts]
    files += [os.path.join(ROOT, 'cnc-config', m) for m in MACROS] + [os.path.join(ROOT, 'LICENSE'), os.path.abspath(__file__)]
    files += [page(g[0], fr) for g in GUIDES] + [os.path.join(DOCS, 'assets/site.css')]
    files += sorted(glob.glob(os.path.join(DOCS, 'assets/manual/*.png'))) + [os.path.join(DOCS, 'assets/pocket-exploded.png')]
    code = hashlib.sha256()
    for f in files:
        data = read(f)
        if f.endswith(('.html', '.css')):
            data = re.sub(VERSION.encode(), b'', data)
        code.update(hashlib.sha256(data).digest())
    return code.hexdigest().encode()


def chrome():
    names = [os.environ.get('CHROME'), 'google-chrome', 'chromium', 'chromium-browser', 'chrome',
             '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', r'C:\Program Files\Google\Chrome\Application\chrome.exe']
    found = next((shutil.which(n) for n in names if n and shutil.which(n)), None)
    return found or sys.exit('Chrome or Chromium not found: set CHROME to its path')


def print_page(name, fr):
    """The page as a PDF, with its links to other pages pointing to the website."""
    source = page(name, fr)
    html = read(source).decode()
    base = SITE + ('fr/' if fr else '')
    html = re.sub(r'(<a [^>]*?href=")(?!https?:|#)', lambda m: m[1] + base, html).replace(' loading="lazy"', '')
    with tempfile.TemporaryDirectory() as tmp:
        # The copy sits next to the page, so that it finds its images
        copy, pdf = source[:-5] + '.print.html', os.path.join(tmp, 'page.pdf')
        try:
            with open(copy, 'w', encoding='utf-8') as f:
                f.write(html)
            root = ['--no-sandbox'] if getattr(os, 'geteuid', lambda: 1)() == 0 else []
            subprocess.run([chrome(), '--headless', *root, '--disable-gpu', '--no-pdf-header-footer', '--virtual-time-budget=10000',
                            '--user-data-dir=' + os.path.join(tmp, 'profile'), '--print-to-pdf=' + pdf, 'file://' + copy],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        finally:
            os.remove(copy)
        return read(pdf)


def build(fr):
    files, lines = {}, ''
    for folders, parts in PARTS.items():
        lines += f'\n  {folders[fr]}\n'
        for part in parts:
            name = part[0].split('/')[-1] + '.stl'
            files[f'stl/{folders[fr]}/{name}'] = read(os.path.join(ROOT, 'hardware/stl', part[0] + '.stl'))
            lines += f'    {name:<42} {part[1 + fr]}\n'
    for macro in MACROS:
        files['macros/' + macro] = read(os.path.join(ROOT, 'cnc-config', macro))
    for guide in GUIDES:
        pdf = print_page(guide[0], fr)
        files[f'guides/{guide[1 + fr]}.pdf'] = pdf
        if guide[0] == 'manual':    # the manual also has its own download button
            with open(os.path.join(DOCS, f'assets/manual/openatc-modular-manual-{"fr" if fr else "en"}.pdf'), 'wb') as f:
                f.write(pdf)
    files['LICENSE.txt'] = read(os.path.join(ROOT, 'LICENSE'))
    # Byte order mark and Windows line ends: Notepad then shows the accents and the lines
    files['LISEZMOI.txt' if fr else 'README.txt'] = README[fr].format(parts=lines, site=SITE).replace('\n', '\r\n').encode('utf-8-sig')
    os.makedirs(os.path.dirname(package(fr)), exist_ok=True)
    folder = 'openatc-modulaire/' if fr else 'openatc-modular/'
    with zipfile.ZipFile(package(fr), 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in sorted(files.items()):
            z.writestr(folder + name, data)
        z.comment = sources(fr)


def stamp():
    """Puts the code of each local file after its ?v=, so that browsers do not keep an old copy."""
    pages = [os.path.join(DOCS, p) for p in ('assets/hero.js', 'assets/site.css', 'viewer/index.html')]
    for p in pages + glob.glob(os.path.join(DOCS, '*.html')) + glob.glob(os.path.join(DOCS, 'fr/*.html')):
        def code(m):
            f = os.path.join(os.path.dirname(p), m[1])
            return f'{m[1]}?v={hashlib.sha256(read(f)).hexdigest()[:8]}' if os.path.isfile(f) else m[0]
        old = read(p)
        new = re.sub(r'([\w./-]+)' + VERSION, code, old.decode()).encode()
        if new != old:
            with open(p, 'wb') as f:
                f.write(new)


def fresh(fr):
    if not os.path.isfile(package(fr)):
        return False
    with zipfile.ZipFile(package(fr)) as z:
        return z.comment == sources(fr)


if __name__ == '__main__':
    if '--check' in sys.argv:
        old = [os.path.basename(package(fr)) for fr in (0, 1) if not fresh(fr)]
        sys.exit(f'Out of date: {", ".join(old)}. Run python docs/make_package.py' if old else 0)
    for fr in (0, 1):
        build(fr)
    stamp()
    for fr in (0, 1):
        print(os.path.relpath(package(fr), ROOT), f'{os.path.getsize(package(fr)) / 1e6:.1f} MB')
