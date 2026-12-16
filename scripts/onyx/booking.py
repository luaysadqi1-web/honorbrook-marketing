"""Honorbrook Onyx: booking without a PlanEnroll login (Dec 4 2026). The last build step.

Owner, Dec 4 2026: "I want it automated and streamlined"; earlier: "WE NEED BOOKED APPOINTMENTS STOP MAKING ME DO MORE WORK".
Visitors now book a time on Luay's Google Calendar appointment schedule (info@honorbrook-insurance.com): phone call,
30 minutes, Monday to Friday 9am-5pm Eastern, at least 48 hours ahead; the booking form asks name, email, phone and a
required "Topic and state" field. No account or password.

What this pass does to the built site (OUT), after every other step:
1. Every booking link (PlanEnroll's schedule-appointment page, and the bare PlanEnroll page where it was used as a booking
   button) opens the Google booking page. PlanEnroll shopping, enrollment and call-back links stay as they are.
2. Helper text that told people to pick a meeting type on PlanEnroll or warned about its sign-in is rewritten: pick a time,
   no account needed, write your topic and state in the form. Medicare surfaces say a short Scope of Appointment form comes
   before the call. The first open time is at least 2 days ahead.
3. Booking first: on life, Medicare, health, group, state and county pages the hero's solid button, the header button,
   the bottom bar and the mid-page boxes book a time; the on-page quote / call-back form is the second choice (the same
   pattern annuity_funnel.py uses for annuities). No form is removed.
4. The thank-you pages lead with a large "Pick a time" button, then Call and Text.
5. JS assets: funnel, home, calculator, menu and chat scripts book on the Google page; schedule_click, book_click and
   book_wealth_click still fire (they now match the Google page too), with a topic.
6. llms.txt and the FAQ JSON-LD say the same thing.
7. Review fixes (Dec 4 2026): the phone bottom bar is Book, Call, Text with booking solid; "free" wording is replaced
   (no fee / no-pressure; free-look, tax-free, quoted reviews and the state SHIP's free counseling stay); reply-time
   promises say "we aim to"; the AEP banner drops "open now" and "priority list"; the home page video transcript notes
   that booking changed since the video was made.
Asset ?v= hashes are refreshed for the scripts and stylesheet changed here (seo.tech ran earlier).
The /schedule-an-appointment page itself is written by howtobook.py (edited there directly).
"""
import glob
import hashlib
import json
import os
import re

import annuity_funnel

BOOK = ('https://calendar.google.com/calendar/appointments/schedules/'
        'AcZssZ29x7XnWsKaAIxIOeIfgoXQUJIy2-RNRZSWgwXnIGTAfv6HQAWsa5wXqVT2eRRpQPW-7-3SJRWP')
OLD = 'https://www.planenroll.com/schedule-appointment?purl=Luay-Sadqi#preferMeet'
GEN = 'https://www.planenroll.com/?purl=Luay-Sadqi'
LOGIN_MARK = 'planenroll_login_click'   # the one PlanEnroll link kept on purpose: existing clients' login (howtobook.py)
NT = ' target="_blank" rel="noopener"'
TEL = '<a href="tel:+13016158289">(301) 615-8289</a>'
SMS = '<a href="sms:+15713540146">(571) 354-0146</a>'

NO_ACCT = 'Pick a time that works. No account needed.'
SOA = 'A short Scope of Appointment form comes before the call.'
WHEN = 'Booked times are 30-minute phone calls. The first open time is at least 2 days ahead.'


def hint(topic):
    return '%s In the form, write your topic (%s) and your state.' % (NO_ACCT, topic)


LIFE_LINES = {'life', 'final_expense', 'iul', 'kids', 'mortgage', 'veterans'}


def topic_of(slug, line):
    if line == 'annuity': return 'annuities'
    if line in LIFE_LINES: return 'life insurance'
    if line in ('medicare', 'area') or 'medicare' in slug or slug.endswith('-counties'): return 'Medicare'
    if line == 'group': return 'employee benefits'
    if line == 'health': return 'health insurance'
    return ''


def _line(s):
    m = re.search(r'<body[^>]*\bdata-line="([^"]*)"', s)
    return m.group(1) if m else ''


# ---------------------------------------------------------------------------------------------------------------------
# 1. Links
A_RX = re.compile(r'<a ([^>]*?)href="(%s|%s)"([^>]*)>' % (re.escape(OLD), re.escape(GEN)))


def _link(m):
    if LOGIN_MARK in m.group(0): return m.group(0)
    a, b = m.group(1).strip(), m.group(3).strip()
    for x in ('target="_blank"', 'rel="noopener"'):
        a = a.replace(x, '').strip(); b = b.replace(x, '').strip()
    a = re.sub(r'\s+', ' ', a); b = re.sub(r'\s+', ' ', b)
    return '<a %shref="%s"%s%s>' % ((a + ' ') if a else '', BOOK, NT, (' ' + b) if b else '')


# link text on booking buttons: PlanEnroll's meeting-type words go (sentence case)
LABELS = [('Book a Wealth appointment', 'Book an annuity appointment'), ('book a Wealth appointment', 'book an annuity appointment'),
          ('Start with a Wealth appointment', 'Start with an annuity appointment'),
          ('>Book Wealth<', '>Book a time<'), ('>Book a Life appointment<', '>Book a life insurance appointment<'),
          ('>Book a Life review<', '>Book a life insurance review<'), ('>Book a Health appointment<', '>Book a health insurance appointment<')]


# ---------------------------------------------------------------------------------------------------------------------
# 2. Helper text
def _book_type(topic, aca):
    """The paragraph under a booking box (it named PlanEnroll's meeting type and its sign-in)."""
    if topic == 'Medicare':
        t = '%s %s It does not obligate you to enroll.' % (hint('Medicare'), SOA)
    elif topic == 'multi':
        t = ('%s In the form, write your topic (Medicare, life insurance or annuities) and your state. Each topic is its own call. '
             'For Medicare, %s' % (NO_ACCT, SOA[0].lower() + SOA[1:]))
    elif topic == 'health insurance':
        t = '%s If your topic is Medicare, %s' % (hint('health insurance'), SOA[0].lower() + SOA[1:])
        if aca: t += ' To shop plans yourself, open Shop ACA plans and choose General Health Insurance (ACA marketplace).'
    else:
        t = hint(topic or 'what you want to discuss')
    return '<p class="hb-book-type">%s %s To talk sooner, call %s or text %s.</p>' % (t, WHEN, TEL, SMS)


BOOK_TYPE_RX = re.compile(r'<p class="hb-book-type">((?:(?!</p>).)*)</p>', re.S)

LIFE_HINT = hint('life insurance')
TEXT = [
    ('<p>Booking opens Luay&rsquo;s page on PlanEnroll. Create your profile there and ask for your meeting. Having these ready makes the first conversation useful:</p>',
     '<p>Having these ready makes the first conversation useful:</p>'),   # the booking note below the list says no account
    ('On PlanEnroll, choose <strong>Life</strong> as the meeting type.', LIFE_HINT),
    ('Scheduling opens PlanEnroll. When it asks for the meeting type, choose <strong>Life</strong>. PlanEnroll asks you to sign in or make a profile before you pick a time.',
     LIFE_HINT),
    (annuity_funnel.WEALTH_NOTE_FULL, '%s %s' % (hint('annuities'), WHEN)),
    (annuity_funnel.WEALTH_NOTE, NO_ACCT),
    ('<li>Schedule a life insurance review on PlanEnroll and choose Life as the meeting type. You can also call or text us.</li>',
     '<li>Book a life insurance review on Luay&rsquo;s booking page. No account needed. You can also call or text us.</li>'),
    # life FAQ (visible and JSON-LD)
    ('Which meeting type do I choose when I schedule?', 'What do I write when I book a time?'),
    ('Choose Life. PlanEnroll offers Life, Health and Annuities. Medicare is a Health meeting, and retirement income is an Annuities meeting.',
     'Write your topic (life insurance) and your state. No account is needed. Medicare, life insurance and annuities are separate calls.'),
    # annuity state FAQs (visible and JSON-LD; annuity_states.py)
    ('book the same Wealth appointment on PlanEnroll as everyone else', 'book the same 30-minute phone call as everyone else (video can be arranged on the call)'),
    ('booked as a Wealth appointment on PlanEnroll.', 'booked on our booking page as phone calls, no account needed. Video can be arranged on the call.'),
    ('Book a Wealth appointment on PlanEnroll for a phone or video meeting', 'Book a phone call on our booking page, no account needed'),
    # Dec 9 2026 review: the Google booking form has no meeting type; the visitor writes a topic
    ('Schedule a time and choose Life as the meeting type. ', 'Book a 30-minute phone call and write life insurance as your topic. '),
    ('Schedule a time and choose Annuities as the meeting type. ', 'Book a 30-minute phone call and write annuities as your topic. '),
    ('</a> and choose Life as the meeting type, or call ', '</a> and write life insurance as your topic, or call '),
    ('</a> and choose Annuities as the meeting type, or call ', '</a> and write annuities as your topic, or call '),
    ('<a class="rel-card" href="/schedule-an-appointment"><h3>How scheduling works</h3><p>What happens when you book, step by step.</p></a>',
     '<a class="rel-card" href="/schedule-an-appointment"><h3>How to book</h3><p>Pick a time for a phone call, with no account needed.</p></a>'),
    # about page facts row (geo.py)
    ('Book a Wealth appointment on PlanEnroll (choose Wealth): ', 'Book a phone call on Luay&rsquo;s booking page, no account needed: '),
]

TY_OLD_RX = re.compile(r'<h2>Want to talk sooner\?</h2>\s*<p>Pick a time that works for you, or call us now\..*?</p>\s*<p><a class="btn-primary" href="[^"]*"[^>]*>Schedule an appointment</a>.*?</p>', re.S)
TYL_OLD_RX = re.compile(r'<h2>Want a set time\?</h2>\s*<p>You can pick a time yourself\. Booking opens.*?</p>\s*<p><a class="btn-primary" href="[^"]*"[^>]*>Schedule an appointment</a>.*?</p>', re.S)
HOURS = 'Our phone hours are Monday&ndash;Friday 8am&ndash;8pm ET and Saturday&ndash;Sunday 9am&ndash;2:30pm ET.'


def _ty_block(form_line, medicare_line):
    return ('<h2>How booking works</h2>\n'
            '    <p>Book a 30-minute phone call with Luay. No account needed. %s '
            'The first open time is at least 2 days ahead.%s</p>\n'
            '    <p>To talk sooner, call (301) 615-8289 or text (571) 354-0146. %s</p>' % (form_line, medicare_line, HOURS))


def _ty_hero(ev):
    """The big booking button first, right under the thank-you line, then Call and Text."""
    return ('\n    <p class="hb-ty-book sans"><a class="btn-primary hb-ty-btn" href="%s"%s data-hb-ev="%s" data-hb-place="thank-you">Pick a time</a></p>\n'
            '    <p class="hb-book-note sans">No account needed. Pick a weekday time for a phone call with Luay.</p>\n'
            '    <p class="hb-ty-alt sans"><a class="btn-ghost" href="tel:+13016158289">Call (301) 615-8289</a> <a class="btn-ghost" href="sms:+15713540146">Text (571) 354-0146</a></p>'
            % (BOOK, NT, ev))


def _thank_you(s, page):
    if page == 'thank-you.html':
        ev = 'book_any_click'
        s, k = TY_OLD_RX.subn(lambda m: _ty_block('In the form, write your topic and state (for example: Medicare, Virginia).',
                                                 ' If your topic is Medicare, a short Scope of Appointment form comes before the call.'), s, count=1)
    else:
        ev = 'book_life_click'
        s, k = TYL_OLD_RX.subn(lambda m: _ty_block('In the form, write your topic (<strong id="hbMeet">life insurance</strong>) and your state.', ''), s, count=1)
    if not k: raise SystemExit('booking: %s: booking block not found' % page)
    s, k = re.subn(r'(<section class="page-hero"[^>]*>\s*<div class="wrap">\s*<h1>Thank <em>you</em></h1>\s*<p class="lead">[^<]*</p>)',
                   lambda m: m.group(1) + _ty_hero(ev), s, count=1)
    if not k: raise SystemExit('booking: %s: hero not found' % page)
    s, k = re.subn(r'<a class="cta-btn sans" href="/#contact">Plan Review</a>',
                   lambda m: '<a class="cta-btn sans" href="%s"%s data-hb-ev="%s" data-hb-place="header">Book a time</a>' % (BOOK, NT, ev), s, count=1)
    return s


HOME_STEPS_RX = re.compile(r'(<section class="steps" id="how">\s*<div class="wrap">).*?(</div>\s*</section>)', re.S)
HOME_STEPS = '''
    <div class="kicker">How booking works</div>
    <h2 class="section-title">Four steps, and no account needed</h2>
    <p class="section-sub">Book a time opens Luay&rsquo;s booking page. No account or password. Calls are 30 minutes by phone, Monday to Friday, 9am to 5pm Eastern. There is no charge for our help: carriers pay us, and your premium is the same either way.</p>
    <div class="grid-4">
      <div class="step"><div class="num">1</div><h3>Pick a time</h3><p>Choose a weekday time. The first open time is at least 2 days ahead.</p></div>
      <div class="step"><div class="num">2</div><h3>Fill in the form</h3><p>Your name, email and phone. No password.</p></div>
      <div class="step"><div class="num">3</div><h3>Write your topic and state</h3><p>For example: Medicare, Virginia. Medicare, life insurance and annuities are separate calls.</p></div>
      <div class="step"><div class="num">4</div><h3>Talk with Luay</h3><p>He calls you at the time you picked. For Medicare, you sign a short Scope of Appointment form first.</p></div>
    </div>
    <div class="steps-more sans"><a class="btn-primary" href="%s"%s data-hb-ev="book_any_click" data-hb-place="home steps">Book a time</a><a class="btn-ghost" href="/schedule-an-appointment">Every way to book</a></div>
  '''


def _home(s):
    s, k = HOME_STEPS_RX.subn(lambda m: m.group(1) + HOME_STEPS % (BOOK, NT) + m.group(2), s, count=1)
    if not k: raise SystemExit('booking: index.html: steps section not found')
    return s


# ---------------------------------------------------------------------------------------------------------------------
# 3. Booking first
HERO_RX = re.compile(r'<div class="hero-ctas sans">\s*<a class="btn-primary" href="#quote">([^<]*)</a>\s*(<a class="btn-ghost" href="tel:\+13016158289">Call \(301\) 615-8289</a>)\s*</div>')
ALT_RX = re.compile(r'<p class="hb-hero-alt sans">(?:(?!</p>).)*?</p>', re.S)
ALT_BOOK_RX = re.compile(r'<a href="%s"[^>]*>([^<]*)</a>' % re.escape(BOOK))
EV_RX = re.compile(r'data-hb-ev="(book_[a-z]+_click)"')
HEAD_RX = re.compile(r'<a class="cta-btn sans" href="#quote">(?:Plan Review|Get a quote)</a>')
STICKY_RX = re.compile(r'<div class="sticky-call sans">(.*?)</div>', re.S)
STICKY_BK_RX = re.compile(r'<a class="(?:bk|qt)" href="[^"]*"([^>]*)>[^<]*</a>')


def _sticky(s, line, n):
    """Phone bottom bar: Book a time (solid, first), then Call, then Text, on every page that has the bar."""
    def fix(m):
        b = STICKY_BK_RX.search(m.group(1))
        if not b: return m.group(0)
        attrs = re.sub(r'\s*(?:target|rel|data-hb-place)="[^"]*"', '', b.group(1)).strip()
        if 'data-hb-ev=' not in attrs and 'data-hb-wealth=' not in attrs:
            attrs = 'data-hb-ev="%s"' % ('book_life_click' if line in LIFE_LINES else 'book_any_click' if line in ('', 'area') else 'book_health_click')
        book = '<a class="bk" href="%s"%s %s data-hb-place="bottom bar">Book a time</a>' % (BOOK, NT, attrs)
        n['bottom bar'] += 1
        return ('<div class="sticky-call sans hb-bk1">\n  %s<a href="tel:+13016158289">Call</a><a class="tx" href="sms:+15713540146">Text</a>\n</div>' % book)
    return STICKY_RX.sub(fix, s, count=1)
STRIP_RX = re.compile(r'(<div class="cta-strip">(?:(?!</div>).)*?)<a class="btn-primary sans" href="#quote">([^<]*)</a>', re.S)


def _or(label):
    """Text of the second-choice link to the on-page call-back form. It never says Book or Schedule: it does not book a time."""
    label = re.sub(r'\bfree ', '', label).strip()
    if re.match(r'(?:Book|Schedule)\b', label, re.I): return 'Or ask for a call back'
    return 'Or ' + label[0].lower() + label[1:]


CONTACT_BOOK_RX = re.compile(r'<a class="btn-primary sans" href="/contact">Book a time</a>')


def _book_a(cls, ev, place, label):
    c = ' class="%s"' % cls if cls else ''
    return '<a%s href="%s"%s data-hb-ev="%s" data-hb-place="%s">%s</a>' % (c, BOOK, NT, ev, place, label)


def _first(s, page, n):
    ph = s.find('<section class="page-hero"'); pe = s.find('</section>', ph)
    if ph < 0 or pe < 0: return s
    hero = s[ph:pe]
    m = HERO_RX.search(hero); a = ALT_RX.search(hero)
    if not m or not a: return s
    b = ALT_BOOK_RX.search(a.group(0))
    if not b: return s
    evm = EV_RX.search(b.group(0)); ev = evm.group(1) if evm else 'book_any_click'
    label = b.group(1).strip()
    if label in ('Schedule a time', 'Schedule an appointment'): label = 'Book a time'
    ctas = ('<div class="hero-ctas sans">\n      %s\n      %s\n    </div>\n    <p class="hb-book-note sans">%s</p>'
            % (_book_a('btn-primary hb-book-btn', ev, 'hero', label), m.group(2), NO_ACCT))
    alt = a.group(0)[:b.start()] + '<a href="#quote">%s</a>' % _or(m.group(1)) + a.group(0)[b.end():]
    hero = hero[:m.start()] + ctas + hero[m.end():]
    hero = hero.replace(a.group(0), alt, 1)
    s = s[:ph] + hero + s[pe:]
    n['hero'] += 1
    s, k = HEAD_RX.subn(lambda x: _book_a('cta-btn sans', ev, 'header', 'Book a time'), s, count=1); n['header'] += k
    s, k = STRIP_RX.subn(lambda x: x.group(1) + '<div class="hb-strip-cta sans">%s<a class="hb-book-how" href="#quote">%s</a></div>'
                         % (_book_a('btn-primary', ev, 'mid-page', label), _or(x.group(2))), s); n['mid-page'] += k
    return s


CSS = ('\n/* booking.py (Dec 4 2026): no-login booking first */\n'
       '.hb-book-note{font-size:15px;line-height:1.45;margin:10px 0 0;opacity:.88}\n'
       '.hb-ty-book{margin:18px 0 10px}.hb-ty-btn{font-size:21px;padding:18px 34px;display:inline-block;text-align:center}\n'
       '.hb-ty-alt .btn-ghost{display:inline-block;margin:6px 10px 6px 0}\n'
       '/* phone bottom bar: booking first and solid, Call and Text outlined */\n'
       'html body .sticky-call.hb-bk1 a.bk{background:var(--btn);color:#050506;border:1px solid rgba(255,255,255,.7);box-shadow:inset 0 1px 0 #fff}\n'
       'html body .sticky-call.hb-bk1 a[href^="tel:"]{background:rgba(255,255,255,.06);color:#f4f5f7;border:1px solid var(--hair2);box-shadow:none}\n'
       '@media(max-width:560px){.hb-ty-btn,.hero-ctas .hb-book-btn,.hb-ty-alt .btn-ghost{display:block;width:100%;box-sizing:border-box;text-align:center;margin-right:0}}\n')



# ---------------------------------------------------------------------------------------------------------------------
# 7. Review fixes (Dec 4 2026): wording next to the booking buttons
# "free" (no cost) is not used in our own marketing. Kept: free-look, tax-free and other "-free" words, quoted text,
# a place name, and true statements that the state SHIP's Medicare counseling is free.
KEEP_RX = re.compile(r'(?:href|src|action)="[^"]*"|https?://[^\s"\'<>)]+|[Ff]ree[- ]look|[A-Za-z]+-free\b|free amount|free withdrawal|Free Soil|'
                     r'free of federal income tax|[Ff]ree,? (?:local )?(?:unbiased )?Medicare counseling|offers free, unbiased|[Ff]ree counseling|free, unbiased|'
                     r'"free"|&ldquo;[^&]{0,200}&rdquo;|“[^”]{0,200}”')
FREE_RULES = [(re.compile(a), b) for a, b in [
    (r'Free consultation (&middot;|·) No obligation', r'No fee \1 No obligation'),
    # the bold stays on the fee words and the tags stay balanced (Dec 9 2026: "<strong>always free</strong>" left a stray </strong>)
    (r'\b([Oo])ur (help|guidance) is (<strong>)?(always )?(<strong>)?free(</strong>)?(?: to you)?(</strong>)?(?![A-Za-z-])',
     lambda m: ('T' if m.group(1) == 'O' else 't') + 'here is ' + ('<strong>' if m.group(3) or m.group(5) else '')
     + ('never a' if m.group(4) else 'no') + ' fee' + ('</strong>' if m.group(6) or m.group(7) else '') + ' for our ' + m.group(2)),
    (r'\b([Oo])ur (help|guidance) is completely free(?: to you)?\b', lambda m: ('T' if m.group(1) == 'O' else 't') + 'here is no fee for our ' + m.group(2)),
    (r"\bNo, it's completely free\b", 'No, there is no fee'),
    (r'\band it stays free\b', 'and that does not change'),
    (r'\bWe check free\.', 'We check for you.'),
    (r'\bis free and\b', 'has no fee, and'),
    (r', free and by phone\b', ', by phone'),
    (r'\bfree to the client\b', 'at no fee to the client'),
    (r'\b(carriers|ICHRA|eligibility) free\b', r'\1'),
    (r'\s*(?:—|&mdash;)\s*free, and fast\b', ''),
    (r'\s*(?:—|&mdash;|,)?\s*for free\b', ''),
    (r'(\s*(?:—|&mdash;))\s*free, (?:and )?(?=with no|no[ -])', r'\1 '),
    (r'\bFree, local, and no pressure', 'Local, with no pressure'),
    (r'\bFree, (?:and )?([a-z])', lambda m: m.group(1).upper()),
    (r'\bfree, (?:and )?(?=with no|no[ -])', ''),
    (r'\s*(?:—|&mdash;|,)\s*(?:and )?(?:always )?free(?=[.<"\n])', ''),
    (r'\bfree of charge\b', 'at no charge'),
    (r'\bfree to work with\b', 'no fee to work with'),
    (r'\bFree to you\b', 'No fee to you'),
    (r'\bfree to you\b', 'at no fee to you'),
    (r'\bAlways free\b', 'No fee'),
    (r'(\s)Free\.', r'\1There is no fee.'),
    (r'\bFree ([a-z0-9])', lambda m: m.group(1).upper()),
    (r'\bFree ([A-Z&])', r'\1'),
    (r'\bfree (?=[A-Za-z0-9&])', ''),
]]


def no_free(s):
    keep = []

    def k(m):
        keep.append(m.group(0)); return '\x00%d\x01' % (len(keep) - 1)
    t = KEEP_RX.sub(k, s)
    if 'free' not in t.lower(): return s
    for rx, b in FREE_RULES: t = rx.sub(b, t)
    return re.sub('\x00(\\d+)\x01', lambda m: keep[int(m.group(1))], t)


BLOG_FREE = FREE_RULES[:3] + [(re.compile(r"\bIt's free to you\b"), 'There is no fee to you')]

# Dec 9 2026 review: blog posts and the blog index still called our own help "free". Narrow rules, one per phrase, so the
# posts' own subjects stay as written: tax-free, free-look, free-withdrawal, penalty-free, premium-free Part A, the state
# counseling programs, employer plans, Medicaid and quoted text are not touched. URLs and <title> tags are left alone.
_D = r'\s*(?:—|&mdash;)\s*'
BLOG_FREE2 = [(re.compile(a), b) for a, b in [
    (r"\(And Why It's Free\)", "(And Why There's No Fee)"),
    (r'Is help available for free\?', 'Is there a fee for help?'),
    (r'Yes\. (Independent agents like Honorbrook help at no cost to you)', r'No. \1'),
    (r'We check your options' + _D + 'ACA or Medicaid' + _D + r'for free\.', 'We check your ACA and Medicaid options at no fee.'),
    (r"We'll help you pick a plan" + _D + 'free' + _D, "We'll help you pick a plan at no fee: "),
    (_D + r'(?:for )?free, no pressure, no obligation', ', with no fee, no pressure and no obligation'),
    (_D + r'(?:for )?free,? (?:and )?(?:with )?(?:no|zero) pressure', ', with no fee and no pressure'),
    (r', free and with no pressure', ', with no fee and no pressure'),
    (_D + r'(?:for )?free\.', ', at no fee.'),
    (r'\bFree, no pressure\.', 'No fee, no pressure.'),
    (r'\bFree, and no pressure', 'No fee, and no pressure'),
    (r'\bFree, no-pressure guidance' + _D + r'(?=<a\b)', 'No-fee, no-pressure guidance: '),
    (r'\bFree, no-pressure', 'No-fee, no-pressure'),
    (r'Want a free Marketplace comparison', 'Want a Marketplace comparison'),
    (r'See what a free comparison actually looks like', 'See what a comparison actually looks like'),
    (r'but a free independent agent adds value', 'but an independent agent adds value'),
    (r"\bIt's free for the business and every employee", 'There is no fee for the business or any employee'),
    (r"\bIt's free for both the business and the employee", 'There is no fee for the business or the employee'),
    (r"\bIt's free(?= either way,|, and we're)", 'There is no fee'),
    (r"the same way any agent's help is free", "the same way there is no fee for any agent's help"),
    (r'\bFree annual reviews exist', 'No-fee annual reviews exist'),
    (r'which is exactly what we do for free\.', 'which is exactly what we do, at no fee.'),
    (r'question we answer for free, in one phone call', 'question we answer at no fee, in one phone call'),
]]
BLOG_BTN_RX = re.compile(r'(<a class="btn-primary sans"[^>]*>)([^<]*\b[Ff]ree\b[^<]*)(</a>)')
BLOG_KEEP_RX = re.compile(r'<title>.*?</title>|(?:href|src|action|content)="https?://[^"]*"|(?:href|src|action)="[^"]*"', re.S)


def _blog_btn(m):
    """Button text: drop the word ("Get my free quote" -> "Get my quote", "Get a free ANOC review" -> "Get an ANOC review")."""
    t = re.sub(r'\ba free (?=[AEIOUaeiou])', 'an ', m.group(2))
    t = re.sub(r'\s+for free\s*$', '', t)
    t = re.sub(r'\b[Ff]ree ', '', t)
    return m.group(1) + t + m.group(3)


def no_free_blog(s):
    """Blog posts: only our own fee wording (posts also explain free-look, $0-premium plans and the like)."""
    for rx, b in BLOG_FREE: s = rx.sub(b, s)
    if 'free' not in s.lower(): return s
    keep = []

    def k(m):
        keep.append(m.group(0)); return '\x00%d\x01' % (len(keep) - 1)
    t = BLOG_KEEP_RX.sub(k, s)
    for rx, b in BLOG_FREE2: t = rx.sub(b, t)
    t = BLOG_BTN_RX.sub(_blog_btn, t)
    return re.sub('\x00(\\d+)\x01', lambda m: keep[int(m.group(1))], t)


# promises of a reply within a set time become an aim
DAY_RULES = [(re.compile(a), b) for a, b in [
    (r'\b([Ww]e) (reply|respond) within one business day', r'\1 aim to \2 within one business day'),
    (r'\band reply within one business day', 'and aim to reply within one business day'),
    (r'\bwill (call you|call or text you|call|reach out) within one business day', r'aims to \1 within one business day'),
]]

# AEP banner (every page): no "open now" or "priority" list
AEP = [(" Enrollment is open now. Changes take effect January 1.", " Plan changes made in this period take effect January 1."),
       ('Get on our priority review list', 'Ask for a plan review'), ('get on the priority review list', 'ask for a plan review')]

# home page video (recorded with the old PlanEnroll steps): the transcript and schema say booking has changed
VIDEO_OLD = ('Scheduling takes 4 steps. Select Schedule an appointment. Create your profile. Add your doctors, prescriptions and current coverage. '
             'Then ask for your meeting. We read everything before we talk.')
VIDEO_NEW = ('[Note: booking has changed since this video was made. Today you book a time on Luay’s booking page with no account: '
             'pick a time and write your topic and state in the form.]')
VIDEO_DESC = ('Then how scheduling works in 4 steps.', 'Booking has changed since this video was made: today you book a time on Luay’s booking page with no account.')


def _wording(s, rel):
    for rx, b in DAY_RULES: s = rx.sub(b, s)
    for a, b in AEP: s = s.replace(a, b)
    s = no_free(s) if not rel.startswith('blog/') else no_free_blog(s)
    if rel == 'index.html':
        if s.count(VIDEO_OLD) != 2: raise SystemExit('booking: index.html: video transcript text not found twice')
        s = s.replace(VIDEO_OLD, VIDEO_NEW).replace(*VIDEO_DESC)
    return s

# ---------------------------------------------------------------------------------------------------------------------
# 5. Scripts
def _one(s, a, b, what):
    if s.count(a) != 1: raise SystemExit('booking: %s: anchor not found once: %s' % (what, a[:70]))
    return s.replace(a, b, 1)


def _js(out):
    d = os.path.join(out, 'assets'); changed = []

    def rw(name, fn):
        p = os.path.join(d, name); s = open(p, encoding='utf-8').read(); t = fn(s)
        if t != s: open(p, 'w', encoding='utf-8').write(t); changed.append(name)

    def chat(s):
        s = _one(s, annuity_funnel.CHAT_TY_NEW,
                 "if(t==='annuity'){ if(m){ m.textContent='annuities'; } [].forEach.call(document.querySelectorAll('a[href*=\"calendar.google.com/calendar/appointments\"]'),"
                 "function(a){ a.setAttribute('data-hb-wealth','thank-you'); }); }", 'chat.js thank-you')
        s = _one(s, "else if(/^\\/schedule-an-appointment(\\.html)?([?#]|$)/.test(h)||/planenroll\\.com/.test(h)){ ev('schedule_click',{place:place(el),to:/planenroll\\.com/.test(h)?'booking site':'scheduling page'}); }",
                 "else if(/^\\/schedule-an-appointment(\\.html)?([?#]|$)/.test(h)||BK.test(h)){ ev('schedule_click',{place:place(el),"
                 "to:BK.test(h)?'booking page':'scheduling page',topic:topic(el)}); }"
                 "\n    else if(/planenroll\\.com/.test(h)){ ev('shop_click',{place:place(el),to:'planenroll'}); }", 'chat.js schedule_click')
        s = _one(s, "  function place(el){",
                 "  /* Dec 4 2026: booking is on the Google appointment page; topic from the button, else the page's line */\n"
                 "  var BK=/calendar\\.google\\.com\\/calendar\\/appointments/;\n"
                 "  function topic(el){ if(el.hasAttribute('data-hb-wealth')) return 'annuity'; var e=(el.getAttribute('data-hb-ev')||'').match(/^book_([a-z]+)_click$/); "
                 "return (e&&e[1]!=='any')?e[1]:(document.body.getAttribute('data-line')||''); }\n  function place(el){", 'chat.js place')
        s = _one(s, "ev('book_wealth_click',{place:el.getAttribute('data-hb-wealth')||place(el)});",
                 "ev('book_wealth_click',{place:el.getAttribute('data-hb-wealth')||place(el),topic:'annuity'});", 'chat.js book_wealth_click')
        s = _one(s, 'Book a 15&ndash;30 minute review.', 'Book a 30-minute phone call. No account needed. In the form, write your topic and state. '
                 'For Medicare, a short Scope of Appointment form comes before the call.', 'chat.js popup')
        s = _one(s, '<a class="btn-primary sans" href="\'+CAL+\'" target="_blank" rel="noopener">Book a call</a>',
                 '<a class="btn-primary sans" href="\'+CAL+\'" target="_blank" rel="noopener" data-hb-ev="book_any_click" data-hb-place="popup">Book a call</a>', 'chat.js popup button')
        s = _one(s, 'or set up a free callback with a licensed agent', 'or set up a callback with a licensed agent', 'chat.js greeting')
        s = _one(s, '/* ---- /thank-you-life: show the meeting type and the "have this ready" line for the form that was sent ---- */',
                 '/* ---- /thank-you-life: show the topic and the "have this ready" line for the form that was sent ---- */', 'chat.js thank-you comment')
        return s.replace(OLD, BOOK)

    def core(s):
        s = _one(s, "  /* life, final expense, annuity, mortgage protection and the add-on health lines are booked through the same PlanEnroll page */\n"
                    "  H.BOOK = { life: PE, final: PE, annuity: PE, mortgage: PE, dvh: PE, hospital: PE, cancer: PE };",
                 "  /* life, final expense, annuity, mortgage protection and the add-on health lines book a time on Luay's Google booking page (no account; Dec 4 2026) */\n"
                 "  var BK = '%s';\n  H.BOOK = { life: BK, final: BK, annuity: BK, mortgage: BK, dvh: BK, hospital: BK, cancer: BK };" % BOOK, 'funnel core BOOK')
        # the booking-form topic hint (H.MEET, H.meetTopics, H.meetType, H.meetHint) is written in funnel_core.js itself since Dec 9 2026
        if 'H.meetTopics = function' not in s or 'Medicare and annuities are separate calls.' not in s:
            raise SystemExit('booking: funnel core: topic hint not found')
        return s.replace("(btnLabel || 'Get my free review')", "(btnLabel || 'Get my review')").replace('H.FINE = "Free to you. ', 'H.FINE = "No fee to you. ')

    def home(s):
        s = _one(s, 'Want to get started now? Schedule your appointment online, or call us.</p><a class="fx-callbig" href="%s" target="_blank" rel="noopener">Schedule an appointment</a>' % GEN,
                 'Want to get started now? Pick a time online, no account needed, or call us.</p><a class="fx-callbig" href="%s" target="_blank" rel="noopener" data-hb-ev="book_any_click" data-hb-place="funnel done">Pick a time</a>' % BOOK,
                 'home done screen')
        for rx, t in DAY_RULES: s = rx.sub(t, s)
        return s.replace('<a class="fx-how" href="/schedule-an-appointment">How scheduling works</a>', '<a class="fx-how" href="/schedule-an-appointment">Every way to book</a>')

    def calc(s):
        s = _one(s, "  var BOOK='%s';" % GEN, "  var BOOK='%s';" % BOOK, 'calc BOOK')
        s = _one(s, "  var WEALTH='%s';" % OLD, "  var WEALTH=BOOK;", 'calc WEALTH')
        s = _one(s, "/* retirement calculator: the Wealth booking comes first (owner, Dec 3 2026); it books into IntegrityCONNECT, the visitor picks Wealth */",
                 "/* retirement calculator: the annuity booking comes first (owner, Dec 3 2026); Luay's Google booking page, no account (Dec 4 2026) */", 'calc comment')
        s = _one(s, "w.textContent='Book a Wealth appointment';", "w.textContent='Book an annuity appointment';", 'calc label')
        s = _one(s, "wn.textContent='%s';" % annuity_funnel.WEALTH_NOTE_FULL, "wn.textContent='%s';" % hint('annuities'), 'calc note')
        return s.replace('"Book a Wealth appointment" first', '"Book an annuity appointment" first')

    def nav(s):
        s = _one(s, "/* Count every click that opens the PlanEnroll booking page, by page and by where the button sits, and every tap on the text number. */",
                 "/* Count every click that opens the booking page (Google appointment page since Dec 4 2026), by page and by where the button sits. */", 'nav comment')
        s = _one(s, "var a = e.target.closest('a[href*=\"planenroll.com\"]');",
                 "var a = e.target.closest('a[href*=\"calendar.google.com/calendar/appointments\"]');", 'nav selector')
        return s.replace(OLD, BOOK)

    def find(s):
        return _one(s, 'can help by phone or video, free to you.', 'can help by phone or video, at no fee to you.', 'find.js state').replace(
            'We work by phone or video, free to you.', 'We work by phone or video, at no fee to you.')

    def days(s):
        for rx, t in DAY_RULES: s = rx.sub(t, s)
        return s

    for name in ('chat.js', 'hb-funnel-core.js', 'calc.js', 'hb-calc-agent.js', 'hb-nav.js'):
        if os.path.isfile(os.path.join(d, name)): rw(name, days)
    rw('find.js', find); rw('chat.js', chat); rw('hb-funnel-core.js', core); rw('hb-home.js', home); rw('hb-calc-agent.js', calc); rw('hb-nav.js', nav)
    for p in glob.glob(os.path.join(d, '*.js')):   # anything else that still names the old booking page
        s = open(p, encoding='utf-8').read()
        if OLD in s:
            open(p, 'w', encoding='utf-8').write(s.replace(OLD, BOOK)); changed.append(os.path.basename(p))
    p = os.path.join(d, 'style.css'); s = open(p, encoding='utf-8').read()
    if CSS not in s:
        open(p, 'w', encoding='utf-8').write(s + CSS); changed.append('style.css')
    return sorted(set(changed))


# ---------------------------------------------------------------------------------------------------------------------
# 6. llms.txt
LLMS = [('- Annuity and retirement income appointments: [Book a Wealth appointment on PlanEnroll](%s). On PlanEnroll, choose Wealth; '
         'it asks you to sign in or make a profile first, then you pick a time.' % OLD,
         '- Book a 30-minute phone call, no account needed (annuities, life insurance, Medicare or health insurance): [Luay Sadqi\'s booking page](%s). '
         'In the form, write your topic and your state. Before a Medicare call you sign a short Scope of Appointment form; annuities are never discussed in a Medicare appointment.' % BOOK)]


def _llms(out):
    p = os.path.join(out, 'llms.txt')
    if not os.path.exists(p): return 0
    s = open(p, encoding='utf-8').read(); o = s
    for a, b in LLMS:
        if a not in s: raise SystemExit('booking: llms.txt: booking line not found')
        s = s.replace(a, b)
    for a, b in LABELS: s = s.replace(a, b)
    s = s.replace(OLD, BOOK)
    s = no_free(_wording(s, 'llms.txt'))
    if s != o: open(p, 'w', encoding='utf-8').write(s)
    return int(s != o)


# ---------------------------------------------------------------------------------------------------------------------
# guard: what may still say PlanEnroll
BAD = re.compile(r'choose <strong>|choose (?:Wealth|Life|Health)\b|sign in or make a profile|Booking opens|Wealth appointment|meeting type|'
                 r'PlanEnroll page|on PlanEnroll and choose|Scheduling opens', re.I)


MEETING_RX = re.compile(r'meeting[ -]type', re.I)   # Dec 9 2026: no page, script or text file may ask for a meeting type


def scan(out):
    """Every remaining PlanEnroll mention, as (file, text); booking wording raises."""
    left, bad = [], []
    files = glob.glob(os.path.join(out, '**', '*.html'), recursive=True) + glob.glob(os.path.join(out, '*.txt')) + glob.glob(os.path.join(out, 'assets', '*.js'))
    for f in files:
        if '/assets/video' in f: continue
        s = open(f, encoding='utf-8', errors='ignore').read()
        rel = os.path.relpath(f, out)
        if OLD in s: bad.append((rel, 'old booking URL'))
        for m in re.finditer(r'<a [^>]*href="%s"[^>]*>' % re.escape(GEN), s):
            if LOGIN_MARK not in m.group(0): bad.append((rel, 'bare PlanEnroll booking link'))
        if MEETING_RX.search(s): bad.append((rel, 'says "meeting type" (the booking form has none)'))
        t = re.sub(r'https?://[^\s"\'<>)]+', 'URL', s)
        for m in re.finditer(r'[^<>\n]{0,140}PlanEnroll[^<>\n]{0,140}', t):
            x = re.sub(r'\s+', ' ', m.group(0)).strip()
            left.append((rel, x))
            if BAD.search(x): bad.append((rel, x))
    return left, bad


def apply(out):
    n = {'pages': 0, 'links': 0, 'book type': 0, 'text': 0, 'hero': 0, 'header': 0, 'bottom bar': 0, 'mid-page': 0, 'thank-you': 0}
    for f in glob.glob(os.path.join(out, '**', '*.html'), recursive=True):
        if '/assets/' in f: continue
        rel = os.path.relpath(f, out); slug = os.path.basename(f)[:-5]
        s = open(f, encoding='utf-8', errors='ignore').read(); o = s
        line = _line(s); topic = topic_of(slug, line)
        if rel in ('thank-you.html', 'thank-you-life.html'):
            s = _thank_you(s, rel); n['thank-you'] += 1
        if rel == 'index.html': s = _home(s)
        s, k = A_RX.subn(_link, s); n['links'] += k
        if OLD in s: s = s.replace(OLD, BOOK); n['json-ld serviceUrl'] = n.get('json-ld serviceUrl', 0) + 1   # annuity state pages' Service schema
        for a, b in TEXT:   # before LABELS: some of these sentences start with a button label
            if a in s: s = s.replace(a, b); n['text'] += 1
        for a, b in LABELS: s = s.replace(a, b)

        def bt(m):
            body = m.group(1)
            if 'PlanEnroll' not in body: return m.group(0)
            n['book type'] += 1
            if '<strong>Annuities</strong> for retirement income' in body: return _book_type('multi', False)
            t = re.search(r'choose <strong>(\w+)</strong>', body)
            w = t.group(1) if t else ''
            tp = {'Life': 'life insurance', 'Wealth': 'annuities', 'Annuities': 'annuities'}.get(w) or ('Medicare' if topic == 'Medicare' else (topic or 'health insurance'))
            return _book_type(tp, 'Shop ACA plans' in body)
        s = BOOK_TYPE_RX.sub(bt, s)
        s = s.replace(' The first open time is at least 24 hours ahead.', ' The first open time is at least 2 days ahead.')
        # Dec 9 2026: a solid "Book a time" button must open the booking page, not the contact page (about page closing band)
        s, k = CONTACT_BOOK_RX.subn(lambda m: _book_a('btn-primary sans', 'book_any_click', 'closing', 'Book a time'), s); n['links'] += k
        if not rel.startswith('blog/') and line not in ('annuity',) and rel != 'schedule-an-appointment.html':
            s = _first(s, rel, n)
        s = _sticky(s, line, n)
        s = _wording(s, rel)
        if s != o: open(f, 'w', encoding='utf-8').write(s); n['pages'] += 1
    n['scripts'] = _js(out)
    n['llms.txt'] = _llms(out)
    n['versions'] = _versions(out)
    left, bad = scan(out)
    if bad:
        for b in bad[:15]: print('  booking: still booking through PlanEnroll:', b)
        raise SystemExit('booking: %d PlanEnroll booking mentions left' % len(bad))
    n['planenroll mentions left'] = len(left)
    n['google booking links'] = _count(out)
    return n


def _count(out):
    c = 0
    for f in glob.glob(os.path.join(out, '**', '*'), recursive=True):
        if f.endswith(('.html', '.js', '.txt')) and os.path.isfile(f):
            c += open(f, encoding='utf-8', errors='ignore').read().count(BOOK)
    return c


def _versions(out):
    """Refresh ?v= content hashes (seo.tech set them before this step changed the scripts and stylesheet); check JSON-LD still parses."""
    hashes = {}; k = 0; bad = []

    def ver(m):
        p = os.path.join(out, 'assets', m.group(2))
        if not os.path.isfile(p): return m.group(0)
        if p not in hashes: hashes[p] = hashlib.sha1(open(p, 'rb').read()).hexdigest()[:8]
        return '%s?v=%s"' % (m.group(1), hashes[p])
    for f in glob.glob(os.path.join(out, '**', '*.html'), recursive=True):
        if '/assets/' in f: continue
        s = open(f, encoding='utf-8', errors='ignore').read()
        t = re.sub(r'((?:src|href)="/assets/([^"?#]+\.(?:css|js)))(?:\?v=[0-9a-z]+)?"', ver, s)
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            try: json.loads(m.group(1))
            except ValueError: bad.append(os.path.relpath(f, out))
        if t != s: open(f, 'w', encoding='utf-8').write(t); k += 1
    if bad: raise SystemExit('booking: invalid JSON-LD in ' + ', '.join(sorted(set(bad))[:10]))
    return k
