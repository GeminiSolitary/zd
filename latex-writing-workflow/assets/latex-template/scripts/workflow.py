"""Portable report workflow. Python 3.9+, standard library only."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOP = ('AGENTS.md', 'README.md', 'project.json', '.gitignore', 'init.ps1',
       'build.ps1', 'check.ps1')
DIRS = ('latex', 'scripts', 'docs')
GENERATED = ('.aux', '.log', '.bcf', '.bbl', '.blg', '.out', '.run.xml', '.synctex.gz', '.fls', '.fdb_latexmk')


def fail(message):
    raise RuntimeError(message)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def files(root):
    result = [root / n for n in TOP if (root / n).is_file()]
    for name in DIRS:
        result.extend(p for p in (root / name).rglob('*') if p.is_file()
                      and '__pycache__' not in p.parts and p.suffix != '.pyc'
                      and not p.name.endswith(GENERATED)
                      and p != root / 'latex/main.pdf' and p.name != 'project-meta.tex')
    for p in result:
        if p.is_symlink() or any(q.is_symlink() for q in p.parents if q != root.parent):
            fail('Source symlinks are not supported: ' + str(p))
    return sorted(result)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(root):
    return {str(p.relative_to(root)).replace('\\', '/'): digest(p) for p in files(root)}


def config(root):
    c = read_json(root / 'project.json')
    allowed = {'title', 'author', 'student_id', 'course', 'report_type', 'short_title',
               'output_name', 'bibliography', 'pages'}
    if set(c) != allowed:
        fail('project.json fields must be: ' + ', '.join(sorted(allowed)))
    for key in allowed - {'bibliography', 'pages'}:
        if not isinstance(c[key], str) or any(ord(ch) < 32 for ch in c[key]):
            fail('Metadata must be a single-line string: ' + key)
    if not c['title'].strip():
        fail('title must not be empty')
    name = c['output_name']
    if not name.lower().endswith('.pdf') or re.search(r'[<>:"/\\|?*]', name) or name.endswith((' ', '.')):
        fail('output_name must be a safe PDF filename, without directories')
    if name.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL'} | {f'{n}{i}' for n in ('COM', 'LPT') for i in range(1, 10)}:
        fail('Reserved output filename')
    if type(c['bibliography']) is not bool:
        fail('bibliography must be true or false')
    bounds = c['pages']
    if bounds is not None:
        if not isinstance(bounds, dict) or set(bounds) - {'min', 'max'} or not bounds:
            fail('pages must be null or an object with min and/or max')
        if any(type(v) is not int or v < 1 for v in bounds.values()):
            fail('Page bounds must be positive integers')
        if bounds.get('min', 1) > bounds.get('max', sys.maxsize):
            fail('pages.min exceeds pages.max')
    return c


def escape(text):
    mapping = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$',
               '&': r'\&', '#': r'\#', '%': r'\%', '_': r'\_',
               '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(mapping.get(ch, ch) for ch in text)


def metadata(c):
    course = c['course'].strip()
    while course.startswith('《') and course.endswith('》'):
        course = course[1:-1].strip()
    line = (f'《{course}》' if course else '') + c['report_type']
    identity = ''.join(r'\quad ' + label + escape(c[key])
                       for key, label in [('student_id', '学号：'), ('author', '姓名：')] if c[key])
    values = {'Title': escape(c['title']), 'Author': escape(c['author']),
              'CourseLine': escape(line), 'ShortTitle': escape(c['short_title']), 'Identity': identity}
    result = '\n'.join(r'\newcommand{\Report' + key + '}{' + value + '}' for key, value in values.items())
    return result + '\n' + r'\newif\ifReportBibliography' + '\n' + (
        r'\ReportBibliographytrue' if c['bibliography'] else r'\ReportBibliographyfalse') + '\n'


def tool(name):
    value = shutil.which(name)
    if not value:
        fail('Missing required executable on PATH: ' + name)
    return value


def run(args, cwd, log=None):
    # Pass an argument list directly; no shell interpolation or quoting tricks.
    p = subprocess.run([str(a) for a in args], cwd=str(cwd), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
    if log:
        log.write_text(p.stdout, encoding='utf-8')
    if p.returncode:
        fail(f'Command failed ({p.returncode}): {args[0]}. See {log or p.stdout[-2500:]}')
    return p.stdout


def doctor(root):
    c = config(root)
    names = ['xelatex', 'pdfinfo', 'pdftoppm', 'kpsewhich']
    if c['bibliography']:
        names.append('biber')
    found = {n: tool(n) for n in names}
    packages = ['ctexart.cls', 'fontspec.sty', 'tikz.sty', 'fancyhdr.sty', 'tabularx.sty', 'enumitem.sty']
    if c['bibliography']:
        packages += ['biblatex.sty', 'gb7714-2015.bbx']
    for package in packages:
        if not run([found['kpsewhich'], package], root).strip():
            fail('Missing TeX component: ' + package)
    print(json.dumps(found, ensure_ascii=False, indent=2))
    return found


def init(args):
    source = Path(args.template).resolve() if args.template else ROOT
    dest = Path(args.destination).resolve()
    if dest == source or source in dest.parents or dest in source.parents:
        fail('Template and destination must be separate, non-nested directories')
    listed = files(source)
    if not (source / 'project.json').is_file() or not (source / 'latex/main.tex').is_file():
        fail('Not a complete template: ' + str(source))
    # Refuse symlink/junction targets so a merge cannot write outside the chosen directory.
    for ancestor in (dest, *dest.parents):
        if ancestor.is_symlink() or (hasattr(ancestor, 'is_junction') and ancestor.is_junction()):
            fail('Destination links/junctions are unsupported: ' + str(ancestor))
    relative = [p.relative_to(source) for p in listed]
    collisions = [str(r) for r in relative if (dest / r).exists()]
    if collisions and not args.merge_missing:
        fail('Initialization refused; existing files would be overwritten: ' + ', '.join(collisions))
    for r in relative:
        target = dest / r
        for ancestor in (target, *target.parents):
            if ancestor == dest.parent:
                break
            if ancestor.is_symlink() or (hasattr(ancestor, 'is_junction') and ancestor.is_junction()):
                fail('Destination links/junctions are unsupported: ' + str(ancestor))
            if ancestor != target and ancestor.exists() and not ancestor.is_dir():
                fail('Destination parent is a file: ' + str(ancestor))
        if target.exists() and not target.is_file():
            fail('Expected file at: ' + str(target))
    changes = {key: getattr(args, key) for key in ('title', 'author', 'student_id', 'course', 'output_name')
               if getattr(args, key) is not None}
    if args.bibliography:
        changes['bibliography'] = True
    if (dest / 'project.json').exists() and changes:
        fail('Existing project.json is protected. Edit it explicitly after inspecting the project.')
    c = config(source)
    c.update(changes)
    # Validate supplied metadata before writing anything.
    if any(not isinstance(v, str) or any(ord(ch) < 32 for ch in v) for k, v in changes.items() if k != 'bibliography'):
        fail('Metadata must be single-line strings')
    if 'output_name' in changes and (not c['output_name'].endswith('.pdf') or re.search(r'[<>:"/\\|?*]', c['output_name'])):
        fail('Invalid output filename')
    added = []
    try:
        for p, r in zip(listed, relative):
            target = dest / r
            if target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as f:
                f.write(p.read_bytes())
            added.append(target)
        if dest / 'project.json' in added:
            write_json(dest / 'project.json', c)
        config(dest)
    except Exception:
        for p in reversed(added):
            p.unlink(missing_ok=True)
        raise
    print(f'Initialized: {dest}; added {len(added)} files; preserved {len(collisions)} existing files')


FATAL = re.compile(r'Citation .+ undefined|Reference .+ undefined|There were undefined references|'
                   r'Missing character:|Overfull \\[hv]box|Please \(re\)run Biber|'
                   r'Rerun to get cross-references right|Label\(s\) may have changed|'
                   r'Multiply defined|multiply-defined labels|LaTeX Error:|Package .+ Error:')


def inspect(root, folder, c):
    log = (folder / 'main.log').read_text(encoding='utf-8', errors='replace')
    errors = [line for line in log.splitlines() if FATAL.search(line)]
    blg = folder / 'main.blg'
    if blg.exists():
        errors += [line for line in blg.read_text(encoding='utf-8', errors='replace').splitlines()
                   if re.search(r'\b(?:ERROR|WARN)\s+-', line)]
    if errors:
        fail('Checks failed:\n' + '\n'.join(errors) + '\nLog: ' + str(folder / 'main.log'))
    info = run([tool('pdfinfo'), 'main.pdf'], folder, folder / 'pdfinfo.txt')
    match = re.search(r'^Pages:\s+(\d+)', info, re.M)
    if not match:
        fail('Could not determine page count')
    pages = int(match[1])
    bounds = c['pages']
    if bounds and not bounds.get('min', 1) <= pages <= bounds.get('max', sys.maxsize):
        fail(f'Page count {pages} is outside configured bounds {bounds}; revise content or requirements.')
    preview = folder / 'preview'
    preview.mkdir(exist_ok=True)
    run([tool('pdftoppm'), '-r', '110', '-png', 'main.pdf', 'preview/page'], folder, folder / 'render.log')
    images = sorted(preview.glob('page-*.png'))
    if len(images) != pages:
        fail('Incomplete PDF rendering')
    warnings = [line for line in log.splitlines() if 'Warning' in line or 'Underfull' in line]
    report = {'pages': pages, 'page_bounds': bounds, 'warnings_for_visual_review': warnings,
              'images': [str(p) for p in images], 'pdf_sha256': digest(folder / 'main.pdf')}
    write_json(folder / 'checks.json', report)
    print(f'Checks passed: {pages} pages; {len(warnings)} warnings for visual review. Preview: {preview}')
    return report


def build(args):
    root = Path(args.project).resolve()
    c = config(root)
    tools = doctor(root)
    before = manifest(root)
    build_id = dt.datetime.now().strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:8]
    folder = root / '.work' / 'runs' / build_id
    folder.mkdir(parents=True)
    # The run is a snapshot. Unicode paths remain outside Biber's relative job arguments.
    shutil.copytree(root / 'latex', folder, dirs_exist_ok=True)
    (folder / 'project-meta.tex').write_text(metadata(c), encoding='utf-8')
    argv = [tools['xelatex'], '-no-shell-escape', '-interaction=nonstopmode',
            '-halt-on-error', '-file-line-error', 'main.tex']
    run(argv, folder, folder / 'xelatex-1.txt')
    if c['bibliography']:
        run([tools['biber'], 'main'], folder, folder / 'biber.txt')
    for i in (2, 3):
        run(argv, folder, folder / f'xelatex-{i}.txt')
    report = inspect(root, folder, c)
    if before != manifest(root):
        fail('Sources changed during compilation. Rebuild before publishing.')
    receipt = {'run': build_id, 'sources': before, 'pdf_sha256': report['pdf_sha256']}
    write_json(folder / 'receipt.json', receipt)
    pointer = root / '.work' / 'latest.json'
    temp = pointer.with_suffix('.' + uuid.uuid4().hex + '.tmp')
    write_json(temp, receipt)
    os.replace(temp, pointer)
    print('CANDIDATE: ' + str(folder / 'main.pdf'))
    print('Review every rendered page, then run check --publish --reviewed.')


def candidate(root):
    receipt = read_json(root / '.work/latest.json')
    if not re.fullmatch(r'\d{8}-\d{6}-[a-f0-9]{8}', receipt['run']):
        fail('Invalid build receipt')
    folder = root / '.work/runs' / receipt['run']
    if receipt['sources'] != manifest(root):
        fail('Candidate is stale: project sources changed. Rebuild.')
    if receipt['pdf_sha256'] != digest(folder / 'main.pdf'):
        fail('Candidate PDF changed. Rebuild.')
    return folder, receipt


def publish(root, folder, receipt):
    out = root / 'delivery'
    out.mkdir(exist_ok=True)
    c = config(root)
    # Prepare source archive first. Never include logs, personal machine config, or previews.
    nonce = uuid.uuid4().hex
    ziptemp = out / ('.sources-' + nonce + '.tmp')
    pdftemp = out / ('.pdf-' + nonce + '.tmp')
    try:
        with zipfile.ZipFile(ziptemp, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in files(root):
                z.write(p, str(p.relative_to(root)))
        shutil.copyfile(folder / 'main.pdf', pdftemp)
        if receipt['sources'] != manifest(root):
            fail('Sources changed during publication. Rebuild.')
        # Publish source bundle under a unique version before replacing the PDF.
        source_path = out / (Path(c['output_name']).stem + '-sources-' + receipt['run'] + '.zip')
        os.replace(ziptemp, source_path)
        target = out / c['output_name']
        try:
            os.replace(pdftemp, target)
        except PermissionError:
            target = out / (Path(c['output_name']).stem + '-新版本-' + receipt['run'] + '-' + nonce[:6] + '.pdf')
            os.replace(pdftemp, target)
        result = {'pdf': str(target), 'sources': str(source_path), 'run': receipt['run'],
                  'pdf_sha256': digest(target), 'visual_review_confirmed': True}
        write_json(folder / 'published.json', result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        ziptemp.unlink(missing_ok=True)
        pdftemp.unlink(missing_ok=True)


def check(args):
    root = Path(args.project).resolve()
    folder, receipt = candidate(root)
    inspect(root, folder, config(root))
    if args.publish:
        if not args.reviewed:
            fail('Publication requires --reviewed after inspecting every rendered page.')
        publish(root, folder, receipt)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    i = sub.add_parser('init', help='Copy only template sources; never overwrite existing files')
    i.add_argument('destination')
    i.add_argument('--template')
    i.add_argument('--merge-missing', action='store_true')
    for key in ('title', 'author', 'student_id', 'course', 'output_name'):
        i.add_argument('--' + key.replace('_', '-'), dest=key)
    i.add_argument('--bibliography', action='store_true')
    for action in ('build', 'check', 'doctor'):
        parser = sub.add_parser(action)
        parser.add_argument('--project', default=str(ROOT))
        if action == 'check':
            parser.add_argument('--publish', action='store_true')
            parser.add_argument('--reviewed', action='store_true')
    args = p.parse_args()
    try:
        if args.action == 'init':
            init(args)
        elif args.action == 'build':
            build(args)
        elif args.action == 'check':
            check(args)
        else:
            doctor(Path(args.project).resolve())
    except (RuntimeError, OSError, ValueError, KeyError) as e:
        print('ERROR: ' + str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
