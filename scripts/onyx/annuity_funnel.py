"""Honorbrook Onyx: annuity and life lead upgrades (Dec 3, 2026). Owner goal: organic annuity leads (fixed, fixed indexed, MYGA,
income annuities, 401(k)/403(b)/457(b)/TSP/IRA/CD/1035 rollovers) and life leads.

Runs after the form passes in lifeleads.py (the forms do not exist yet when the patch groups in data/patches are applied) and
before seo.tech, so the new script gets a hashed version like the others. Wording fixes for the same task are the patch group
data/patches/annuity_funnel_dec3.json.

1. Annuity quote forms (/annuities, /retirement-rollover-annuity, /single-premium-annuities, /retirement-calculator): where the
   money is now, when to move it, about how much. data-hot on "within 30 days", "1 to 3 months" and $100,000 or more, so the
   email subject starts with "HOT lead:" (assets/chat.js). All three are optional.
2. The 21 annuity posts (body data-line="annuity"): a short rollover form inside the "Next step" box (name, phone, optional email,
   ZIP, where the money is now; the post topic goes only in the hidden Topic field). Same form markup, consent text and submit handling
   (chat.js) as the page forms.
3. Retirement and life insurance calculators: "Have an agent check this" and "Or schedule a time" (PlanEnroll, new tab) under the
   result. The calculator numbers go into the quote form as a hidden "Calculator numbers" field only after that click, and the
   form says so, with a way to leave them out (assets/hb-calc-agent.js).
4. Term, whole, GUL, /life-insurance and the state life pages (not Florida, on hold): coverage amount and when it is needed
   ("within 30 days" is hot). Long-term care form: who it is for; its age question is relabeled to the person to be covered.
No health questions anywhere. Every insertion must find its anchor exactly once, or the build stops.
"""
import glob
import os
import re
import shutil

from lifeleads import _sel, _rows

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = 'https://www.planenroll.com/?purl=Luay-Sadqi'
CONSENT_ANCHOR = '      <label class="consent">'
SKIP_PAGES = {'florida-life-insurance.html'}   # Florida stays on hold until the owner confirms it

MONEY = ['401(k)', '403(b)', '457(b)', 'TSP', 'IRA', 'CD or savings', 'Annuity (1035 exchange)', 'Other']
WHEN = [('Within 30 days', True), ('1 to 3 months', True), '3 to 12 months', 'Just researching']
AMOUNT = ['Under $25,000', '$25,000 to $100,000', ('$100,000 to $250,000', True), ('$250,000 to $500,000', True), ('$500,000 or more', True)]
LIFE_AMT = ['Under $50,000', '$50,000 to $100,000', '$100,000 to $250,000', '$250,000 to $500,000', '$500,000 to $1 million', '$1 million or more', 'Not sure yet']
LIFE_WHEN = [('Within 30 days', True), '1 to 3 months', '3 to 12 months', 'Just researching']
LTC_WHO = ['Myself', 'My spouse or partner', 'Myself and my spouse', 'A parent or relative']

ANNUITY_PAGES = ['annuities.html', 'retirement-rollover-annuity.html', 'single-premium-annuities.html', 'retirement-calculator.html']
LIFE_PAGES = ['term-life-insurance.html', 'whole-life-insurance.html', 'guaranteed-universal-life.html', 'life-insurance.html']
CALC_PAGES = ['retirement-calculator.html', 'life-insurance-calculator.html']

# post file name -> the post's topic, sent only in the hidden Topic field. The "Where is the money now?" question always starts on
# "Choose one" (review, Dec 3): a preset answer the visitor never touched would put an untrue fact in the lead record.
PRESET = {
    'can-i-roll-over-my-tsp-to-an-ira-or-401k': 'TSP',
    'tsp-vs-ira-after-retirement-fees-fund-choices-and-withdrawals': 'TSP',
    'can-i-roll-my-403b-into-an-annuity': '403(b)',
    '457b-rollover-to-an-annuity-governmental-vs-non-governmental': '457(b)',
    '1035-exchange-annuity-the-180-day-rule-explained': '1035 exchange',
    'fixed-indexed-annuity-vs-cd-vs-bond-where-does-an-fia-fit': 'CD or savings',
    'ira-rollover-into-an-annuity-what-to-ask-first': 'IRA',
    'inherited-ira-and-annuities-spouse-vs-non-spouse-rollover-rules': 'IRA',
    'simple-ira-and-sep-ira-rollover-to-an-annuity-the-two-year-rule': 'IRA',
    'what-to-do-with-your-401k-when-you-retire-or-leave-a-job': '401(k)',
    'age-55-rule-what-you-lose-rolling-a-401k-into-an-ira-annuity': '401(k)',
    'turning-65-with-a-401k-medicare-and-retirement-savings': '401(k)',
}


def _money(i):
    return _sel(i, 'Where is the money now?', 'Where the money is now', MONEY)


def _form_span(s, page, pred):
    """(start, end) of the one Formspree quote form on the page whose opening tag passes pred."""
    hits = []
    for m in re.finditer(r'<form\b[^>]*>', s):
        tag = m.group(0)
        if 'formspree.io' in tag and 'data-inline' not in tag and pred(tag):
            hits.append((m.start(), s.index('</form>', m.end())))
    if len(hits) != 1: raise SystemExit('annuity_funnel: %s: expected 1 quote form, found %d' % (page, len(hits)))
    return hits[0]


def _before_consent(s, page, pred, block):
    a, b = _form_span(s, page, pred)
    f = s[a:b]
    if f.count(CONSENT_ANCHOR) != 1: raise SystemExit('annuity_funnel: %s: consent line not found once in the form' % page)
    return s[:a] + f.replace(CONSENT_ANCHOR, block + CONSENT_ANCHOR, 1) + s[b:]


def _rw(out, page, fn):
    p = os.path.join(out, page)
    if not os.path.exists(p): raise SystemExit('annuity_funnel: missing page ' + page)
    s = open(p, encoding='utf-8').read(); t = fn(s)
    if t == s: raise SystemExit('annuity_funnel: no change on ' + page)
    open(p, 'w', encoding='utf-8').write(t)


def _annuity_forms(out):
    blk = _rows([_money('asrc'), _sel('awhen', 'When do you want to move it?', 'When to move it', WHEN), _sel('aamt', 'About how much?', 'About how much', AMOUNT)])
    for pg in ANNUITY_PAGES:
        _rw(out, pg, lambda s, pg=pg: _before_consent(s, pg, lambda t: 'data-line="annuity"' in t, blk))
    return len(ANNUITY_PAGES)


def _life_forms(out):
    blk = _rows([_sel('lamt', 'Coverage amount', 'Coverage amount', LIFE_AMT), _sel('lwhen', 'When do you need it?', 'Coverage needed by', LIFE_WHEN)])
    pages = list(LIFE_PAGES)
    for p in sorted(glob.glob(os.path.join(out, '*-life-insurance.html'))):
        b = os.path.basename(p)
        s = open(p, encoding='utf-8').read()
        if b in SKIP_PAGES or b in pages: continue
        if 'value="Quote request: Life insurance in ' in s and 'data-line="life"' in s: pages.append(b)   # the state life pages
    for pg in pages:
        _rw(out, pg, lambda s, pg=pg: _before_consent(s, pg, lambda t: 'data-line="life"' in t, blk))
    # long-term care: who it is for, and the age question is about that person
    def ltc(s):
        s = _before_consent(s, 'long-term-care-insurance.html', lambda t: True, _rows([_sel('ltcwho', 'Who is it for?', 'Coverage for', LTC_WHO)]))
        a, b = _form_span(s, 'long-term-care-insurance.html', lambda t: True)
        f = s[a:b]
        if f.count('">Your age</label>') != 1: raise SystemExit('annuity_funnel: LTC age label not found once')
        return s[:a] + f.replace('">Your age</label>', '">Age of the person to be covered</label>') + s[b:]
    _rw(out, 'long-term-care-insurance.html', ltc)
    return len(pages) + 1


POST_P = '<p>The button opens a short form. Send it and a licensed agent will call you back. To talk sooner, call'
POST_P_NEW = '<p>Send this short form and a licensed agent will call you back. To talk sooner, call'
# the form sits straight inside the "Next step" box: no second border, background or padding (review, Dec 3)
POST_CSS = ('.hb-next .hb-quote{margin:14px 0 18px;padding:0;max-width:none;border:0;border-top:0;background:none;box-shadow:none;border-radius:0}\n'
            '.hb-next .hb-quote label{margin-top:12px}\n.hb-next .hb-quote form>label:first-of-type{margin-top:0}\n'
            '.hb-next a[href^="tel:"],.hb-next a[href^="sms:"]{white-space:nowrap}\n')


def _style_block(out):
    """The quote form styles exactly as the product pages carry them (one source, so the post form looks the same)."""
    s = open(os.path.join(out, 'annuities.html'), encoding='utf-8').read()
    m = re.search(r'<style>\n\.hb-quote\{.*?</style>', s, re.S)
    if not m: raise SystemExit('annuity_funnel: quote form styles not found on annuities.html')
    return m.group(0).replace('</style>', POST_CSS + '</style>')


def _consent(out):
    s = open(os.path.join(out, 'annuities.html'), encoding='utf-8').read()
    m = re.search(r'      <label class="consent">.*?</label>\n', s, re.S)
    if not m: raise SystemExit('annuity_funnel: consent text not found')
    return m.group(0)


def _post_form(title, topic, style, consent):
    sub = 'Quote request: Rollover review, blog post: %s (Honorbrook website)' % title.replace('"', '&quot;')
    topic = 'Annuity rollover review' + (' (post topic: %s)' % topic if topic else '')
    return ('%s\n  <div class="hb-quote sans">\n'
            '    <form data-line="annuity" data-thanks="/thank-you-life?t=annuity" action="https://formspree.io/f/xgobjlba" method="POST">\n'
            '      <input type="hidden" name="_subject" value="%s">\n'
            '      <input type="hidden" name="Topic" value="%s">\n'
            '      <input type="text" name="_gotcha" style="display:none" tabindex="-1" autocomplete="off">\n'
            '      <label for="qp-name">Full name</label>\n'
            '      <input id="qp-name" type="text" name="Name" autocomplete="name" required>\n'
            '      <div class="row2">\n'
            '        <div><label for="qp-phone">Mobile phone</label>\n'
            '        <input id="qp-phone" type="tel" name="Phone" autocomplete="tel" required></div>\n'
            '        <div><label for="qp-zip">ZIP code</label>\n'
            '        <input id="qp-zip" type="text" name="ZIP" inputmode="numeric" autocomplete="postal-code" maxlength="5" required></div>\n'
            '      </div>\n'
            '      <label for="qp-email">Email (optional)</label>\n'
            '      <input id="qp-email" type="email" name="Email" autocomplete="email">\n'
            '      %s\n'
            '%s'
            '      <button class="btn-primary sans" type="submit" style="margin-top:18px;width:100%%">Send my request</button>\n'
            '    </form>\n  </div>\n') % (style, sub, topic, _money('psrc'), consent)


def _posts(out):
    style, consent = _style_block(out), _consent(out)
    n = 0; preset_used = 0
    for p in sorted(glob.glob(os.path.join(out, 'blog', '*.html'))):
        s = open(p, encoding='utf-8').read()
        if '<body data-line="annuity">' not in s: continue
        slug = os.path.basename(p)[:-5]; page = 'blog/' + slug + '.html'
        if s.count('<div class="hb-book hb-next">') != 1: raise SystemExit('annuity_funnel: %s: next-step box not found once' % page)
        a = s.index('<div class="hb-book hb-next">'); b = s.index('<div class="hb-book-cta sans">', a)
        box = s[a:b]
        if box.count(POST_P) != 1: raise SystemExit('annuity_funnel: %s: next-step text changed' % page)
        pe = box.index('</p>', box.index(POST_P)) + len('</p>\n')
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        title = re.sub(r'<[^>]+>', '', h1.group(1)).strip() if h1 else slug
        preset = PRESET.get(slug); preset_used += bool(preset)
        box = box[:pe].replace(POST_P, POST_P_NEW) + _post_form(title, preset, style, consent) + '      ' + box[pe:].lstrip(' ')
        # the inline form replaces the "opens a short form" button; the page and booking links stay
        cta_end = s.index('</div>', b)
        cta = s[b:cta_end]
        cta2 = re.sub(r'<a class="btn-primary" href="/(annuities|retirement-rollover-annuity|single-premium-annuities)#quote">[^<]*</a>', '', cta, count=1)
        if cta2 == cta: raise SystemExit('annuity_funnel: %s: next-step button not found' % page)
        s = s[:a] + box + cta2 + s[cta_end:]
        open(p, 'w', encoding='utf-8').write(s); n += 1
    if n != 21: raise SystemExit('annuity_funnel: expected 21 annuity posts, found %d' % n)
    return n, preset_used


CALC_CSS = ('<style>.calc-actions .calc-agent{flex:1 1 100%;text-align:center;box-sizing:border-box}.calc-actions a.calc-sec{text-decoration:none;display:inline-block}@media(max-width:560px){.calc-actions .calc-agent{padding-left:10px;padding-right:10px;font-size:16px}}.hb-calc-note{font-size:14px;line-height:1.45;color:#a7adb7;margin:14px 0 0}'
            '.hb-calc-drop{background:none;border:0;padding:0;color:inherit;font:inherit;text-decoration:underline;cursor:pointer}</style>\n')


def _calcs(out):
    A = os.path.join(out, 'assets')
    shutil.copy(os.path.join(HERE, 'calc_agent.js'), os.path.join(A, 'hb-calc-agent.js'))
    for pg in CALC_PAGES:
        def f(s, pg=pg):
            if s.count('id="quote"') != 1 or len(re.findall(r'<form[^>]* data-calc=', s)) != 1: raise SystemExit('annuity_funnel: %s: calculator or quote form not found once' % pg)
            if s.count('</body>') != 1: raise SystemExit('annuity_funnel: %s: </body> not found once' % pg)
            return s.replace('</body>', CALC_CSS + '<script src="/assets/hb-calc-agent.js" defer></script>\n</body>', 1)
        _rw(out, pg, f)
    return len(CALC_PAGES)


def apply(out):
    r = {'annuity forms': _annuity_forms(out), 'life forms': _life_forms(out)}
    r['annuity posts'], r['posts with topic'] = _posts(out)
    r['calculators'] = _calcs(out)
    return r
