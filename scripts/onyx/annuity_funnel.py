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


CALC_CSS = ('<style>.calc-actions .calc-agent,.calc-actions .calc-agent-wealth,.calc-actions .calc-wealth-note{flex:1 1 100%;text-align:center;box-sizing:border-box}.calc-actions .calc-wealth-note{margin:0;font-size:14px}.calc-actions a.calc-sec{text-decoration:none;display:inline-block}@media(max-width:560px){.calc-actions .calc-agent{padding-left:10px;padding-right:10px;font-size:16px}}.hb-calc-note{font-size:14px;line-height:1.45;color:#a7adb7;margin:14px 0 0}'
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


# ---------------------------------------------------------------------------------------------------------------------
# Wealth booking (owner, Dec 3 2026: "for annuities they need to schedule wealth appointment through integrity connect ...
# WE NEED BOOKED APPOINTMENTS"). On every annuity surface the first call to action books straight into the IntegrityCONNECT
# calendar through PlanEnroll's scheduling page; the visitor picks Wealth there. The quote form stays as the second choice.
# Clicks fire book_wealth_click (assets/chat.js, data-hb-wealth="<place>") as well as the existing schedule_click.
WEALTH = 'https://www.planenroll.com/schedule-appointment?purl=Luay-Sadqi#preferMeet'
WEALTH_LABEL = 'Book a Wealth appointment'
WEALTH_NOTE = 'On PlanEnroll, choose Wealth, then pick a time.'
# the sign-in step is said once per page, near the bottom (Dec 3 review: friction beside every button)
WEALTH_NOTE_FULL = 'On PlanEnroll, choose Wealth. It asks you to sign in or make a profile first, then you pick a time.'
CALLBACK_TXT = 'Prefer a call back instead? Send this short form'
WEALTH_CSS = ('<style>.hb-wealth{margin:22px 0}.hb-wealth .hb-wealth-btn,.hero-ctas .hb-wealth-btn{font-size:19px;padding:17px 30px;display:inline-block;text-align:center}'
              '.hb-wealth-note{font-size:15px;line-height:1.45;margin:10px 0 0;opacity:.88}.hb-wealth-alt{font-size:15px;margin:8px 0 0}'
              '.prose,.hb-rules,.faq,.lead{font-variant-ligatures:no-common-ligatures no-discretionary-ligatures no-contextual;font-feature-settings:"liga" 0,"dlig" 0,"calt" 0}'
              '@media(max-width:560px){.hb-wealth .hb-wealth-btn,.hero-ctas .hb-wealth-btn,.hero-ctas .btn-ghost{display:block;width:100%;box-sizing:border-box;padding:16px 14px;text-align:center}}</style>\n')
GENERIC_BOOK = 'https://www.planenroll.com/?purl=Luay-Sadqi'


def wealth_btn(where, cls='btn-primary hb-wealth-btn', label=WEALTH_LABEL):
    return '<a class="%s" href="%s" target="_blank" rel="noopener" data-hb-wealth="%s">%s</a>' % (cls, WEALTH, where, label)


def wealth_block(where, form='#quote', note=WEALTH_NOTE):
    """The big Wealth button, the one plain line under it, and (if the page has a form) the call-back link."""
    alt = '\n      <p class="hb-wealth-alt"><a href="%s">%s</a></p>' % (form, CALLBACK_TXT) if form else ''
    return ('<div class="hb-wealth sans">\n      %s\n      <p class="hb-wealth-note">%s</p>%s\n    </div>' % (wealth_btn(where), note, alt))


def wealth_css(s):
    if '.hb-wealth{' in s: return s
    if s.count('</head>') != 1: raise SystemExit('annuity_funnel: </head> not found once')
    return s.replace('</head>', WEALTH_CSS + '</head>', 1)


_GEN_A = re.compile(r'<a ([^>]*?)href="%s"([^>]*)>([^<]*)</a>' % re.escape(GENERIC_BOOK))
_GEN_TEXT = {'Schedule an appointment': WEALTH_LABEL, 'Schedule an appointment \u2192': WEALTH_LABEL + ' \u2192', 'Schedule a time': 'Book Wealth',
             'Schedule': 'Book Wealth', 'Book an annuity review': WEALTH_LABEL}


def to_wealth(s, page):
    """Every remaining general booking link on an annuity page points to the Wealth booking ('Or schedule a time' links go)."""
    def f(m):
        text = m.group(3).strip()
        if text == 'Or schedule a time': return ''
        if text not in _GEN_TEXT: raise SystemExit('annuity_funnel: %s: booking link text not mapped: %r' % (page, text))
        attrs = (m.group(1) + m.group(2)).replace(' target="_blank"', '').replace(' rel="noopener"', '').strip()
        return '<a %shref="%s" target="_blank" rel="noopener" data-hb-wealth="page">%s</a>' % ((attrs + ' ') if attrs else '', WEALTH, _GEN_TEXT[text])
    return _GEN_A.sub(f, s)


HEAD_RX = re.compile(r'<a class="cta-btn sans" href="[^"]*"[^>]*>[^<]*</a>')


def wealth_header(s, page):
    """The header button on an annuity page books the Wealth appointment."""
    s, k = HEAD_RX.subn(lambda m: '<a class="cta-btn sans" href="%s" target="_blank" rel="noopener" data-hb-wealth="header">Book Wealth</a>' % WEALTH, s, count=1)
    if not k: raise SystemExit('annuity_funnel: %s: header button not found' % page)
    return s


BAND_FREE = '<p>Free consultation \u00b7 No obligation \u00b7 No pressure</p>'
TYPE_OLD = 'choose <strong>Annuities</strong>.'
TYPE_NEW = 'choose <strong>Wealth</strong>. It asks you to sign in or make a profile first, then you pick a time.'
STICKY_QT = '<a class="qt" href="#quote">Get a quote</a>'
HEAD_QT = '<a class="cta-btn sans" href="#quote">Get a quote</a>'


def _hero(s, page):
    ph = s.find('<section class="page-hero"'); pe = s.find('</section>', ph)
    if ph < 0 or pe < 0: raise SystemExit('annuity_funnel: %s: hero not found' % page)
    hero = s[ph:pe]
    m = re.search(r'<div class="hero-ctas sans">.*?</div>', hero, re.S)
    ctas = ('<div class="hero-ctas sans">\n      %s\n      <a class="btn-ghost" href="tel:+13016158289">Call (301) 615-8289</a>\n    </div>\n'
            '    <p class="hb-wealth-note sans">%s</p>' % (wealth_btn('hero'), WEALTH_NOTE))
    if m: hero = hero[:m.start()] + ctas + hero[m.end():]
    else:   # hero without buttons (the calculator): add them after the lead
        j = hero.rfind('</div>'); hero = hero[:j] + '  ' + ctas + '\n  ' + hero[j:]
    alt = ('<p class="hb-hero-alt sans"><a href="sms:+15713540146">Text (571) 354-0146</a><span aria-hidden="true"> &middot; </span>'
           '<a href="#quote">%s</a></p>' % CALLBACK_TXT)
    hero, k = re.subn(r'<p class="hb-hero-alt sans">.*?</p>', lambda mm: alt, hero, count=1, flags=re.S)
    if not k: hero = hero.replace(ctas, ctas + '\n    ' + alt, 1)
    return s[:ph] + hero + s[pe:]


def _quote_h3(s, page):
    q = s.find('<section id="quote"'); e = s.find('</section>', q)
    if q < 0: raise SystemExit('annuity_funnel: %s: quote form section not found' % page)
    blk, k = re.subn(r'<h3>[^<]*</h3>', '<h3>%s</h3>' % CALLBACK_TXT, s[q:e], count=1)
    if not k: raise SystemExit('annuity_funnel: %s: quote form heading not found' % page)
    return s[:q] + blk + s[e:]


CALC_CTA = ('<div class="calc-cta"><h2>Want a licensed agent to check the real numbers?</h2>'
            '<p>Licensed agent Luay Sadqi (NPN 21370662) can go through them with you by phone or video.</p>\n    %s\n    </div>')


def _wealth_page(s, page):
    s = wealth_css(s)
    s = _hero(s, page)
    s = s.replace(TYPE_OLD, TYPE_NEW)
    # the booking box: Wealth button first, the call-back form second
    s = re.sub(r'(<div class="hb-book">.*?)<div class="hb-book-cta sans">.*?</div>',
               lambda m: m.group(1) + '<div class="hb-book-cta sans">%s<a class="hb-book-how" href="#quote">%s</a></div>' % (wealth_btn('booking box'), CALLBACK_TXT),
               s, count=1, flags=re.S)
    # mid-page boxes that opened the form: Wealth first, the form as the plain link under it
    s = re.sub(r'(<div class="cta-strip">(?:(?!</div>).)*?)<a class="btn-primary sans" href="#quote">[^<]*</a>',
               lambda m: m.group(1) + '<p class="sans">%s</p>\n  <p class="hb-wealth-note sans">%s <a href="#quote">%s</a>.</p>' % (wealth_btn('mid-page'), WEALTH_NOTE, CALLBACK_TXT),
               s, flags=re.S)
    if page == 'retirement-calculator.html':
        s, k = re.subn(r'<div class="calc-cta">.*?</div>(?=\s*<section id="quote")', lambda m: CALC_CTA % wealth_block('calculator'), s, count=1, flags=re.S)
        if not k: raise SystemExit('annuity_funnel: retirement-calculator: calc-cta not found')
    s = _quote_h3(s, page)
    s = s.replace(BAND_FREE, '<p>No obligation \u00b7 No pressure</p>')
    s = s.replace(STICKY_QT, '<a class="bk" href="%s" target="_blank" rel="noopener" data-hb-wealth="bottom bar">Book Wealth</a>' % WEALTH, 1)
    s = wealth_header(s, page)
    if page == 'single-premium-annuities.html':   # Dec 3 review: "guaranteed" in the MYGA name needs the caveat beside it
        for x, y in SP_MYGA:
            if x not in s: raise SystemExit('annuity_funnel: single-premium-annuities: MYGA wording not found: ' + x[:50])
            s = s.replace(x, y)
    return to_wealth(s, page)


SP_MYGA = [('commonly 3 to 10 years, with interest tax-deferred</td>',
            'commonly 3 to 10 years, with interest tax-deferred; the rate is backed by the claims-paying ability of the issuing insurer</td>'),
           ('during the term are subject to surrender charges.', 'during the term are subject to surrender charges. The rate is backed by the claims-paying ability of the issuing insurer.')]


POST_BANNER = re.compile(r'<div class="aep-banner sans"><strong>Want to talk through your annuity options\?</strong>.*?</div>', re.S)
POST_BANNER_NEW = ('<div class="aep-banner sans"><strong>Want to talk through your annuity options?</strong> %s '
                   '<a href="%s" target="_blank" rel="noopener" data-hb-wealth="banner">%s &rarr;</a></div>' % (WEALTH_NOTE, WEALTH, WEALTH_LABEL))
POST_P_FORM = '<p>Send this short form and a licensed agent will call you back. To talk sooner, call'
POST_P_WEALTH = '<p><strong>%s.</strong> A licensed agent will call you back. To talk sooner, call' % CALLBACK_TXT


def _wealth_post(s, page):
    s = wealth_css(s)
    s, k = POST_BANNER.subn(lambda m: POST_BANNER_NEW, s, count=1)
    if not k: raise SystemExit('annuity_funnel: %s: annuity banner not found' % page)
    a = s.find('<div class="hb-book hb-next">')
    m = re.compile(r'<h3>Next step: [^<]*</h3>\s*').match(s, s.find('<h3>', a))
    if a < 0 or not m: raise SystemExit('annuity_funnel: %s: next-step heading not found' % page)
    s = s[:m.start()] + '<h3>Next step: book a Wealth appointment</h3>\n      ' + wealth_block('post next step', form='', note=WEALTH_NOTE_FULL) + '\n      ' + s[m.end():]
    if s.count(POST_P_FORM) != 1: raise SystemExit('annuity_funnel: %s: form line not found once' % page)
    s = s.replace(POST_P_FORM, POST_P_WEALTH, 1)
    s = wealth_header(s, page)
    return to_wealth(s, page)


CHAT_TRACK_OLD = "    if(/^tel:/i.test(h)){ ev('phone_click',{place:place(el)}); }"
CHAT_TRACK_NEW = ("    if(el.hasAttribute('data-hb-wealth')){ ev('book_wealth_click',{place:el.getAttribute('data-hb-wealth')||place(el)}); }\n" + CHAT_TRACK_OLD)
CHAT_TY_OLD = "if(m&&t==='annuity'){ m.textContent='Annuities'; }"
CHAT_TY_NEW = ("if(t==='annuity'){ if(m){ m.textContent='Wealth'; } [].forEach.call(document.querySelectorAll('a[href*=\"planenroll.com\"]'),function(a){ "
               "a.href='%s'; a.setAttribute('data-hb-wealth','thank-you'); if(/^Schedule/.test(a.textContent)){ a.textContent=/time/.test(a.textContent)?'Book Wealth':'%s'; } }); }" % (WEALTH, WEALTH_LABEL))


def _wealth_chat(out):
    p = os.path.join(out, 'assets', 'chat.js'); s = open(p, encoding='utf-8').read()
    for a, b in ((CHAT_TRACK_OLD, CHAT_TRACK_NEW), (CHAT_TY_OLD, CHAT_TY_NEW)):
        if s.count(a) != 1: raise SystemExit('annuity_funnel: chat.js anchor not found once: ' + a[:50])
        s = s.replace(a, b, 1)
    open(p, 'w', encoding='utf-8').write(s)


def _wealth(out):
    n = {'pages': 0, 'posts': 0}
    for pg in ANNUITY_PAGES:
        _rw(out, pg, lambda s, pg=pg: _wealth_page(s, pg)); n['pages'] += 1
    for p in sorted(glob.glob(os.path.join(out, 'blog', '*.html'))):
        s = open(p, encoding='utf-8').read()
        if '<body data-line="annuity">' not in s: continue
        page = 'blog/' + os.path.basename(p)
        open(p, 'w', encoding='utf-8').write(_wealth_post(s, page)); n['posts'] += 1
    if n['posts'] != 21: raise SystemExit('annuity_funnel: Wealth booking: expected 21 annuity posts, found %d' % n['posts'])
    _wealth_chat(out)
    return n


def apply(out):
    r = {'annuity forms': _annuity_forms(out), 'life forms': _life_forms(out)}
    r['annuity posts'], r['posts with topic'] = _posts(out)
    r['calculators'] = _calcs(out)
    r['wealth booking'] = _wealth(out)   # Dec 3 owner order: Wealth booking first on every annuity surface
    return r
