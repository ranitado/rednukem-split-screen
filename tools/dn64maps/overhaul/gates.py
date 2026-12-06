"""Texture gate report (overhaul brief 1.3), from out/texmetrics_ours.csv and out/texmetrics_rom.csv (run
texmetrics.py first).  Numbers only.

  python gates.py            pass rates per group (ROM and ours), the set-level medians, and every mall texture
                             that fails a hard gate (with the gates it fails) or more than one soft target; only
                             the mall textures newep1.map uses count (texmetrics' "uses" column)
  python gates.py --all      every mall texture, used or not

A texture passes when it meets every hard gate of its group and misses at most one soft target.  The group
comes from textures.json ("grp").  EXCEPTIONS lists textures that may fail the outline / ink gates on purpose
(hazard stripes, shutter slats): they are reported but not counted as failures."""
import collections
import csv
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')

HARD = {
    'surf': dict(outline=('<=', .04), inkline=('<=', .01), flat3=('<=', .12), hfconc=('<=', .68), lstd=('<=', 45)),
    'sign': dict(outline=('<=', .18), inkline=('<=', .09), flat3=('<=', .27), hfconc=('<=', .72)),
    'sprite': dict(inkline=('<=', .07), flat3=('<=', .16), hfrac=('<=', .32), luma=('<=', 120)),
}
SOFT = {
    'surf': dict(hf=('in', (5, 18)), sat=('<=', .50), luma=('in', (40, 150)), entropy=('>=', 2.4), flat=('<=', .15)),
    'sign': dict(lstd=('<=', 75), entropy=('>=', 3.3), flat=('<=', .20)),
    'sprite': dict(outline=('<=', .28), lstd=('in', (25, 55)), sat=('<=', .60), entropy=('>=', 3.0), flat=('<=', .27)),
}
TARGET = {'surf': .80, 'sign': .75, 'sprite': .70}                  # pass rate per group
SET_MEDIANS = {'surf': dict(lstd=28, sat=.28), 'sprite': dict(luma=70, sat=.38), 'sign': dict(lstd=55)}
EXCEPTIONS = set()          # tile numbers allowed to fail outline / inkline (hazard stripes, shutters), by name


def ok(v, rule):
    op, t = rule
    return (v <= t) if op == '<=' else (v >= t) if op == '>=' else (t[0] <= v <= t[1])


def judge(r):
    g = r['grp']
    hb = [k for k, rule in HARD[g].items() if not ok(float(r[k]), rule)]
    if r.get('tile') and int(r['tile']) in EXCEPTIONS:
        hb = [k for k in hb if k not in ('outline', 'inkline')]
    sb = [k for k, rule in SOFT[g].items() if not ok(float(r[k]), rule)]
    return hb, sb


def main():
    lines = []
    p = lines.append
    res = {}
    for who, fn in (('ROM', 'texmetrics_rom.csv'), ('ours', 'texmetrics_ours.csv')):
        rows = list(csv.DictReader(open(os.path.join(OUT, fn))))
        if who == 'ours' and '--all' not in sys.argv:
            unused = [r['tile'] for r in rows if not int(r.get('uses') or 0)]
            rows = [r for r in rows if int(r.get('uses') or 0)]
        tot, hp, sp = collections.Counter(), collections.Counter(), collections.Counter()
        for r in rows:
            g = r['grp']
            tot[g] += 1
            hb, sb = judge(r)
            hp[g] += not hb
            sp[g] += (not hb and len(sb) <= 1)
        res[who] = (rows, tot, hp, sp)
    if '--all' not in sys.argv:
        p('(%d mall textures newep1.map does not use are left out; --all counts them)' % len(unused))
        p('')
    p('== pass rates (hard gates; hard gates + at most one soft miss)')
    for g in ('surf', 'sign', 'sprite'):
        for who in ('ROM', 'ours'):
            rows, tot, hp, sp = res[who]
            n = tot[g] or 1
            p('  %-6s %-4s hard %3d/%-3d (%3.0f %%)   pass %3d/%-3d (%3.0f %%)%s' % (
                g, who, hp[g], tot[g], 100.0 * hp[g] / n, sp[g], tot[g], 100.0 * sp[g] / n,
                '   target %.0f %%' % (100 * TARGET[g]) if who == 'ours' else ''))
    rows = res['ours'][0]
    p('\n== set-level medians (ours; target)')
    for g, lim in SET_MEDIANS.items():
        for k, t in lim.items():
            v = st.median(float(r[k]) for r in rows if r['grp'] == g)
            p('  %-6s %-5s %7.3f  (<= %g) %s' % (g, k, v, t, 'ok' if v <= t else 'OVER'))
    p('\n== mall textures that fail (hard gates first, then soft misses beyond one)')
    for g in ('surf', 'sign', 'sprite'):
        bad = []
        for r in rows:
            if r['grp'] != g:
                continue
            hb, sb = judge(r)
            if hb or len(sb) > 1:
                bad.append((len(hb), r, hb, sb))
        bad.sort(key=lambda t: (-t[0], -float(t[1]['score'])))
        p('-- %s: %d failing' % (g, len(bad)))
        for nh, r, hb, sb in bad:
            p('  %5s %-28s hard: %-34s soft: %s' % (r['tile'], r['name'][:28], ','.join(hb) or '-', ','.join(sb) or '-'))
    if EXCEPTIONS:
        p('\nexceptions (may fail outline/inkline): %s' % sorted(EXCEPTIONS))
    text = '\n'.join(lines)
    print(text)
    with open(os.path.join(OUT, 'gates_report.txt'), 'w', newline='\n') as f:
        f.write(text + '\n')


if __name__ == '__main__':
    main()
