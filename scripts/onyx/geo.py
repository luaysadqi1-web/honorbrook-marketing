"""Honorbrook Onyx: on-site GEO pass (Dec 3, 2026). Owner: "ensure we are building for ai models to recommend us".

Applies the on-site part of the Dec 3 GEO audit (spec: scratchpad county2/states_geo/geo_spec.json; data copied to data/geo/):
1. One agency entity and one person entity. The InsuranceAgency node (@id #organization) on the home, about and contact pages is
   replaced by data/geo/entity.json: 17-market areaServed, knowsLanguage, agency NPN, annuity lines, no "free" and no carrier count,
   sameAs limited to profiles checked Dec 3. The Person node (@id #luay-sadqi) sits on the home and about pages; every other
   reference is by @id. His personal LinkedIn and a founding date are held until the owner confirms them.
2. Home FAQ: "our help is 100% free" -> no fee wording (house rule: no "free" framing).
3. /about: a facts table (id="facts") with the same facts as the schema.
4. llms.txt: rewritten from data/geo/llms.txt (annuities first, annuities by state, Wealth booking). Every site link must resolve.
Runs after seo.tech (the last pass), so nothing later rewrites these nodes.
"""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data', 'geo')
SITE = 'https://honorbrook-insurance.com/'
ORG_ID = SITE + '#organization'
PERSON_ID = SITE + '#luay-sadqi'
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)


def _entity():
    d = json.load(open(os.path.join(DATA, 'entity.json'), encoding='utf-8'))
    org, person = d['organization'], d['person']
    for o in (org, person):
        t = json.dumps(o).lower()
        for bad in ('free', '90+', 'guaranty', 'best '):
            if bad in t: raise SystemExit('geo: entity data contains "%s"' % bad)
    return org, person


def _strip_ctx(o):
    o = dict(o); o.pop('@context', None); return o


def _swap(s, page, org, person, add_person):
    hits = 0; has_person = False
    def fix(m):
        nonlocal hits, has_person
        try: j = json.loads(m.group(2))
        except ValueError: raise SystemExit('geo: %s: invalid JSON-LD' % page)
        if isinstance(j, dict) and j.get('@id') == ORG_ID:
            hits += 1; j = dict(org)
        elif isinstance(j, dict) and j.get('@type') == 'Person' and j.get('@id') == PERSON_ID:
            has_person = True; j = dict(person)
        else:
            return m.group(0)
        return m.group(1) + '\n' + json.dumps(j, indent=2, ensure_ascii=False) + '\n' + m.group(3)
    s = LD.sub(fix, s)
    if hits != 1: raise SystemExit('geo: %s: expected 1 organization node, found %d' % (page, hits))
    if add_person and not has_person:
        s = s.replace('</head>', '<script type="application/ld+json">\n%s\n</script>\n</head>' % json.dumps(person, indent=2, ensure_ascii=False), 1)
    if not add_person and '"@type": "Person"' in s and '"name": "Luay Sadqi"' in s and PERSON_ID not in s:
        raise SystemExit('geo: %s: an unlinked Luay Sadqi person node is left' % page)
    return s


ABOUT_FIXES = [   # Dec 3 review: no "free", and no claim that the commission never affects what you get (not provable for annuities)
    ('Insurance carriers pay us directly when you choose a plan, and that payment is the same whether you call them yourself, use a website, or work with us. '
     'Hiring an independent broker doesn\u2019t add a dollar to your premium \u2014 it just gives you someone whose job is to read the fine print on your behalf and explain it in plain English.',
     'Insurance companies pay us a commission when you choose a plan; you do not pay us a fee. What you get is someone whose job is to read the fine print on your behalf and explain it in plain English.'),
    ('>Schedule a free consultation<', '>Book a time<')]
ABOUT_CSS = ('<style>.agent-intro img{max-height:440px;object-fit:cover;object-position:center top}'
             '@media(max-width:760px){.agent-intro img{max-width:260px;max-height:340px;margin:0 auto}}</style>\n')
FREE_FIXES = [('Correct — our help is 100% free.', 'Correct. There is no fee to talk with us.'),
              ('with the same free, no-pressure guidance.', 'with the same no-pressure guidance.')]


def _facts_html():
    d = json.load(open(os.path.join(DATA, 'about_facts.json'), encoding='utf-8'))
    def cell(t):
        t = html.escape(t)
        return re.sub(r'(https://[^\s;,)]+)', lambda m: '<a href="%s" target="_blank" rel="noopener">%s</a>' % (m.group(1), m.group(1).split('//')[1].rstrip('/')), t)
    rows = ''.join('          <tr><th scope="row">%s</th><td>%s</td></tr>\n' % (html.escape(r[0]), cell(r[1])) for r in d['rows'])
    rows += ('          <tr><th scope="row">Annuity appointments</th><td>Book a Wealth appointment on PlanEnroll (choose Wealth): '
             '<a href="https://www.planenroll.com/schedule-appointment?purl=Luay-Sadqi#preferMeet" target="_blank" rel="noopener" data-hb-wealth="about facts">Book a Wealth appointment</a></td></tr>\n')
    return ('    <h2 id="facts">%s</h2>\n    <div class="table-wrap">\n      <table class="compare">\n        <tbody>\n%s        </tbody>\n      </table>\n    </div>\n'
            % (html.escape(d['heading']), rows))


def _llms(out):
    t = open(os.path.join(DATA, 'llms.txt'), encoding='utf-8').read()
    for bad in ('free', '90+', 'guaranty', 'best '):
        if bad in t.lower(): raise SystemExit('geo: llms.txt contains "%s"' % bad)
    miss = []
    for u in re.findall(r'\]\((https://honorbrook-insurance\.com/[^)]*)\)', t):
        p = u.split('honorbrook-insurance.com/', 1)[1].split('#')[0].rstrip('/')
        if p and not (os.path.exists(os.path.join(out, p + '.html')) or os.path.exists(os.path.join(out, p, 'index.html')) or os.path.exists(os.path.join(out, p))):
            miss.append(p)
    if miss: raise SystemExit('geo: llms.txt links to pages not in the build: ' + ', '.join(miss[:10]))
    open(os.path.join(out, 'llms.txt'), 'w', encoding='utf-8').write(t)
    return t.count('](https://honorbrook-insurance.com/')


def apply(out):
    org, person = _entity()
    n = {}
    for page, add_person in (('index.html', True), ('about.html', True), ('contact.html', False)):
        p = os.path.join(out, page); s = open(p, encoding='utf-8').read(); o = s
        s = _swap(s, page, org, person, add_person)
        if page == 'contact.html':   # the inline founder object becomes a reference to the one person entity
            s = LD.sub(lambda m: m.group(0) if '"founder"' not in m.group(2) else m.group(1) + '\n' + json.dumps(
                _fix_founder(json.loads(m.group(2))), indent=2, ensure_ascii=False) + '\n' + m.group(3), s)
        if page == 'index.html':
            for a, b in FREE_FIXES:
                if a not in s: raise SystemExit('geo: index.html: wording not found: ' + a)
                s = s.replace(a, b)
        if page == 'about.html':
            s = re.sub(r'Insurance carriers pay us directly when you choose a plan, and that payment is the same whether[^<]*?plain English\.', lambda m: ABOUT_FIXES[0][1], s)
            for x, y in ABOUT_FIXES:
                if x in s: s = s.replace(x, y)
                elif y not in s: raise SystemExit('geo: about.html: wording not found: ' + x[:60])
            if '.agent-intro img{max-height' not in s: s = s.replace('</head>', ABOUT_CSS + '</head>', 1)
        if page == 'about.html' and 'id="facts"' not in s:
            k = s.find('<div class="hb-verify" id="verify-license">')
            if k < 0: raise SystemExit('geo: about.html: license block not found')
            s = s[:k] + _facts_html().lstrip() + '\n    ' + s[k:]
        n[page] = s != o
        open(p, 'w', encoding='utf-8').write(s)
    n['llms.txt links'] = _llms(out)
    return n


def _fix_founder(j):
    if isinstance(j, dict):
        for k in ('founder', 'employee'):
            if isinstance(j.get(k), dict) and j[k].get('name') == 'Luay Sadqi': j[k] = {"@id": PERSON_ID}
    return j
