"""Honorbrook Onyx: "How to book or shop with Honorbrook" (Dec 3 2026).

Owner, Dec 3 2026: "Can we include a how to book an appointment page and include on all sites plan enroll my integrity ...
WE NEED BOOKED APPOINTMENTS ... MAKE MY LIFE EASIER".

1. /schedule-an-appointment (same URL) is rebuilt into one page with four cards: Wealth (annuities), Life, Medicare and
   under-65 health (ACA). Each card says how to book a time, how to shop or apply yourself, and how to reach us without
   signing in (PlanEnroll call-back form, call, text, our own short form).
2. Every page links to it: "How to book" in the header menu, the phone menu (scripts/onyx/nav.js) and the footer; the
   consultation popup (assets/chat.js) gets a "See every way to book or shop" link.
3. Booking links on product pages go to PlanEnroll's scheduling page and say which meeting type to pick: Life on life pages
   and in the life block of every area page, Health on Medicare, area and health pages. Annuity pages already book Wealth
   (scripts/onyx/annuity_funnel.py) and are left alone. ACA pages also get "Shop ACA plans" next to booking.
4. Clicks fire a named event (assets/chat.js reads data-hb-ev): book_life_click, book_health_click, shop_medicare_click,
   shop_aca_click, shop_life_click, shop_wealth_click, callback_<line>_click. book_wealth_click is the existing
   data-hb-wealth attribute. The existing schedule_click and book_click events still fire.

Facts checked on public PlanEnroll pages Dec 3 2026, all with Luay's agent code (purl=Luay-Sadqi):
- /schedule-appointment#preferMeet: visitor signs in or creates a profile, picks Wealth, Life or Health, then type, length
  and time; Health appointments include a Scope of Appointment step.
- /medicare: first screen asks Medicare or General Health Insurance (ACA marketplace); enrolling needs a profile.
- /wealth (information and Contact Luay) and /wealth/request-call-back (no sign-in).
- /life (term, IUL, final expense quotes; profile first) and the no-sign-in call-back forms for final expense, term life, IUL.
- /medicare/request-call-back and /aca/request-call-back (no sign-in).
Agent-only tools (iPipeline, MedicareAPP, Ritter's LARC) are named only as how Luay works during the appointment; no links.

Dec 4 2026 (owner: "I want it automated and streamlined"): the main path on this page is now Luay's Google Calendar booking
page (BOOK below, no account needed, 30-minute phone call, Mon-Fri 9-5 ET, at least 48 hours ahead; the form asks for the
topic and state). PlanEnroll stays for shopping or enrolling yourself and for existing clients who use their PlanEnroll login.
Every other page is switched by scripts/onyx/booking.py, the last build step.
"""
import glob
import json
import os
import re
import shutil

PE = 'https://www.planenroll.com'
Q = '?purl=Luay-Sadqi'
SCHED = PE + '/schedule-appointment' + Q + '#preferMeet'
GEN = PE + '/' + Q   # the general PlanEnroll page the older buttons open
SHOP_MEDICARE = PE + '/medicare' + Q
SHOP_ACA = SHOP_MEDICARE   # same first screen; the visitor picks General Health Insurance (ACA marketplace)
WEALTH_INFO = PE + '/wealth' + Q
LIFE_QUOTES = PE + '/life' + Q
# Dec 4 2026: no-login booking page (Google Calendar appointment schedule on info@honorbrook-insurance.com)
BOOK = ('https://calendar.google.com/calendar/appointments/schedules/'
        'AcZssZ29x7XnWsKaAIxIOeIfgoXQUJIy2-RNRZSWgwXnIGTAfv6HQAWsa5wXqVT2eRRpQPW-7-3SJRWP')
NO_ACCT = 'Pick a time that works. No account needed.'
SOA = 'A short Scope of Appointment form comes before the call.'
def hint(topic):
    return '%s In the form, write your topic (%s) and your state.' % (NO_ACCT, topic)
CB = {'wealth': PE + '/wealth/request-call-back' + Q, 'medicare': PE + '/medicare/request-call-back' + Q, 'aca': PE + '/aca/request-call-back' + Q,
      'final_expense': PE + '/final-expense/request-call-back' + Q, 'term': PE + '/term-life/request-call-back' + Q,
      'iul': PE + '/indexed-universal-life/request-call-back' + Q}
NT = ' target="_blank" rel="noopener"'
CALL = '<a href="tel:+13016158289">Call (301) 615-8289</a>'
TEXT = '<a href="sms:+15713540146">Text (571) 354-0146</a>'
PAGE = 'schedule-an-appointment.html'
LABEL = 'How to book'
POSTER = 'what-happens-when-you-schedule-poster.jpg'
CMS = ('We do not offer every plan available in your area. Any information we provide is limited to those plans we do offer in your area. '
       'Please contact Medicare.gov or 1-800-MEDICARE to get information on all of your options.')


def ext(href, text, ev, cls='', place=''):
    c = ' class="%s"' % cls if cls else ''
    p = ' data-hb-place="%s"' % place if place else ''
    return '<a%s href="%s"%s data-hb-ev="%s"%s>%s</a>' % (c, href, NT, ev, p, text)


def wealth_btn(text, place):   # the annuity funnel's own attribute: fires book_wealth_click (assets/chat.js)
    return '<a class="btn-primary" href="%s"%s data-hb-wealth="%s">%s</a>' % (BOOK, NT, place, text)


# ---------------------------------------------------------------------------------------------------------------------
# 1. The page
TITLE = 'How to Book or Shop With Honorbrook | Honorbrook'
DESC = ('Book a 30-minute phone call with licensed agent Luay Sadqi, no account needed. Or shop and enroll yourself on PlanEnroll, '
        'or ask for a call back.')

CSS = ('<style>.hb-ways{display:grid;grid-template-columns:minmax(0,1fr);gap:22px;margin:30px auto;max-width:880px}'
       '.hb-ways .hb-book{margin:0}.hb-way h2{margin:0 0 6px;font-size:26px}.hb-way .hb-way-for{margin:0 0 14px;opacity:.88}'
       '.hb-way h3{font-size:17px;margin:18px 0 6px;letter-spacing:.2px}.hb-way p{margin:6px 0}.hb-way ul{margin:6px 0 0 18px;padding:0}'
       '.hb-way li{margin:4px 0}.hb-way .btn-primary{display:inline-block;margin:4px 0 2px}.hb-way-note{font-size:15px;opacity:.88}'
       '.hb-cms{font-size:14.5px;opacity:.85;margin:6px auto 26px;max-width:880px}'
       '.hb-way a[href^="tel:"],.hb-way a[href^="sms:"]{white-space:nowrap}.hb-way .btn-primary{white-space:nowrap;text-align:center}'
       '@media(max-width:860px){.hb-way .btn-primary{display:block;white-space:normal;padding-left:14px;padding-right:14px}}</style>\n')


def _no_login(cb_links, form_href, form_text='Send our short form'):
    items = ''.join('<li>%s</li>' % x for x in cb_links)
    return ('<h3>Other ways to reach us</h3>\n      <ul class="sans">%s<li>%s or %s (text only)</li><li><a href="%s">%s</a> on our site</li></ul>'
            % (items, CALL, TEXT, form_href, form_text))


CARDS = [
    ('wealth', 'Annuities and retirement income',
     'Fixed and fixed indexed annuities, income for retirement, and rolling a 401(k), 403(b), TSP or IRA into an annuity.',
     '<h3>Book a time, no account needed</h3>\n      <p>%s</p>\n      <p class="hb-way-note">%s Annuities are a separate call from Medicare.</p>' % (wealth_btn('Book an annuity appointment', 'how to book'), hint('annuities')),
     '<h3>Shop or read on your own</h3>\n      <p>%s</p>\n      <p class="hb-way-note">Annuity information on PlanEnroll, with a button to contact Luay.</p>'
     % ext(WEALTH_INFO, 'Annuities on PlanEnroll', 'shop_wealth_click'),
     _no_login(['%s (name, ZIP code, phone and email)' % ext(CB['wealth'], 'Ask for an annuity call back', 'callback_wealth_click')], '/annuities#quote')),
    ('life', 'Life insurance',
     'Term life, indexed universal life (IUL), final expense, whole life and mortgage protection.',
     '<h3>Book a time, no account needed</h3>\n      <p>%s</p>\n      <p class="hb-way-note">%s</p>'
     % (ext(BOOK, 'Book a life insurance appointment', 'book_life_click', 'btn-primary', 'how to book'), hint('life insurance')),
     '<h3>Shop or apply yourself</h3>\n      <p>%s</p>\n      <p class="hb-way-note">Compare term, IUL and final expense quotes on your own. PlanEnroll asks you to create a profile first.</p>'
     % ext(LIFE_QUOTES, 'Compare life quotes on PlanEnroll', 'shop_life_click'),
     _no_login([ext(CB['final_expense'], 'Final expense call back', 'callback_life_click', place='final expense'),
                ext(CB['term'], 'Term life call back', 'callback_life_click', place='term life'),
                ext(CB['iul'], 'IUL call back', 'callback_life_click', place='iul')], '/life-insurance#quote')),
    ('medicare', 'Medicare',
     'Medicare Advantage, Medicare Supplement (Medigap), Part D drug plans, and dental, vision and hearing coverage.',
     '<h3>Book a time, no account needed</h3>\n      <p>%s</p>\n      <p class="hb-way-note">%s %s It lists the topics you want to discuss and does not enroll you in anything. '
     'Annuities are never discussed in a Medicare appointment.</p>' % (ext(BOOK, 'Book a Medicare appointment', 'book_health_click', 'btn-primary', 'how to book medicare'), hint('Medicare'), SOA),
     '<h3>Shop plans yourself</h3>\n      <p>%s</p>\n      <p class="hb-way-note">On the first screen, choose <strong>Medicare</strong>. Enrolling online asks you to create a profile.</p>'
     % ext(SHOP_MEDICARE, 'Shop Medicare plans on PlanEnroll', 'shop_medicare_click'),
     _no_login([ext(CB['medicare'], 'Ask for a Medicare call back', 'callback_medicare_click')], '/medicare-advantage#quote')),
    ('aca', 'Under-65 health (ACA)',
     'Marketplace (ACA) health plans for individuals and families, including coverage after a job ends and for the self-employed.',
     '<h3>Book a time, no account needed</h3>\n      <p>%s</p>\n      <p class="hb-way-note">%s</p>'
     % (ext(BOOK, 'Book a health insurance appointment', 'book_health_click', 'btn-primary', 'how to book aca'), hint('health insurance')),
     '<h3>Shop or enroll yourself</h3>\n      <p>%s</p>\n      <p class="hb-way-note">On the first screen, choose <strong>General Health Insurance (ACA marketplace)</strong>. '
     'Enrollment runs on Integrity&rsquo;s enrollment platform and asks you to create a profile.</p>' % ext(SHOP_ACA, 'Shop health plans on PlanEnroll', 'shop_aca_click'),
     _no_login([ext(CB['aca'], 'Ask for an ACA call back', 'callback_aca_click')], '/aca-health-insurance#quote')),
]

FAQ = [
    ('Do I need an account to book a time?',
     'No. Pick a time on Luay\u2019s booking page and fill in your name, email, phone, and your topic and state. No account or password. '
     'A PlanEnroll profile is only needed if you want to shop or enroll online yourself.'),
    ('Does booking a time enroll me in a plan?',
     'No. Booking only sets up a phone call. Choosing a plan or applying for a policy is a separate step, and it is always your decision.'),
    ('How soon can we talk?',
     'Booked calls are 30 minutes, Monday to Friday, 9am to 5pm Eastern. The first open time is at least 2 days ahead. To talk sooner, call (301) 615-8289 or text (571) 354-0146.'),
    ('Is there a charge to meet with you?',
     'No. There is no charge for our help. Carriers pay us a commission when we place a policy.'),
    ('Can I meet in person?',
     'Yes, in Northern Virginia, at our office in Tysons. Booked times are phone calls; to meet in person, call (301) 615-8289 or text (571) 354-0146. '
     'Everywhere else we meet by phone or video.'),
]


def body(video):
    cards = '\n'.join(
        '    <div class="hb-book hb-way" id="%s">\n      <h2>%s</h2>\n      <p class="hb-way-for">%s</p>\n      %s\n      %s\n      %s\n    </div>' % c
        for c in CARDS)
    faq = '\n'.join('      <details><summary>%s</summary><div class="a">%s</div></details>' % qa for qa in FAQ)
    vid = ''   # Dec 4 2026 review: the PlanEnroll explainer video (profile, home visits, 60-minute meetings) is no longer shown here
    return '''<div class="aep-banner sans"><strong>Book a time, no account needed.</strong> Pick a weekday time for a phone call with Luay. You can also shop on your own or ask for a call back.</div>

<section class="page-hero" id="maincontent" role="main">
  <div class="wrap">
    <div class="breadcrumb"><a href="/">Home</a> &rsaquo; How to book</div>
    <h1>How to book or shop with Honorbrook</h1>
    <p class="lead">Pick a time on Luay Sadqi&rsquo;s booking page. No account or password needed: in the short form, write your topic and your state. Every option reaches licensed agent Luay Sadqi (NPN 21370662), and you can always call or text instead.</p>
    <p class="sans" style="font-size:14px;color:#aebbd0;letter-spacing:.3px;margin-top:4px">Reviewed by Luay Sadqi, Licensed Agent &middot; NPN 21370662 &middot; Updated December 2026</p>
    <div class="hero-ctas sans">
      %s
      <a class="btn-ghost" href="tel:+13016158289">Call (301) 615-8289</a>
    </div>
    <p class="hb-hero-alt sans">%s<span aria-hidden="true"> &middot; </span><a href="#wealth">Annuities</a><span aria-hidden="true"> &middot; </span><a href="#life">Life</a><span aria-hidden="true"> &middot; </span><a href="#medicare">Medicare</a><span aria-hidden="true"> &middot; </span><a href="#aca">Under-65 health</a></p>
  </div>
</section>

<article class="article">
  <div class="wrap prose">
    <h2>Choose what you want to talk about</h2>
    <p>Each card has three ways in: book a time with Luay (no account needed), shop or apply on your own, or ask for a call back.</p>
  </div>
  <div class="wrap">
    <div class="hb-ways">
%s
    </div>
    <p class="hb-cms sans">%s</p>
  </div>
  <div class="wrap prose">
    <h2>What booking looks like</h2>
    <ol>
      <li><strong>Pick a day and time.</strong> Calls are 30 minutes, Monday to Friday, 9am to 5pm Eastern. The first open time is at least 2 days ahead. To talk sooner, call (301) 615-8289 or text (571) 354-0146.</li>
      <li><strong>Fill in the short form.</strong> Your name, email and phone, and your topic and state (for example: annuities, Virginia). No account or password.</li>
      <li><strong>Get your confirmation.</strong> You get a confirmation email with the time. Luay calls you at the number you gave.</li>
      <li><strong>For Medicare, agree on the topics first.</strong> The topic you write is the scope of the call. Before a Medicare call you sign a short Scope of Appointment form that lists those topics.</li>
    </ol>
    <p>Medicare rules require the Scope of Appointment before an agent meets with you about Medicare Advantage or Part D plans (see <a href="https://www.ecfr.gov/current/title-42/section-422.2264" rel="noopener" target="_blank">42 CFR 422.2264</a>). It does not enroll you in a plan and does not obligate you to enroll. Annuities are never discussed in a Medicare appointment; they are a separate call.</p>
    <p>Booked times are phone calls. In-person meetings are available in Northern Virginia only, at our office in Tysons. Everywhere else we meet by phone or video.</p>

    <div class="callout">
      <strong>Booking a time does not enroll you in anything.</strong> It only sets up a call. Choosing a plan or applying for a policy is a separate step, and it is always your decision.
    </div>

    <h2>What happens at your appointment</h2>
    <p>Luay reads your topic before the call. During the appointment he quotes and runs illustrations with Integrity&rsquo;s tools, including iPipeline for life insurance and annuities and MedicareAPP for Medicare. For life and annuity questions he can also draw on LARC, the life and annuity resource center at Ritter, the marketing organization he works with.</p>
    <p>He compares the plans and policies from the companies he is appointed with and explains the trade-offs. Nothing is applied for or enrolled without your approval. Annuity guarantees depend on the claims-paying ability of the issuing insurer.</p>
    <h2>Shop or enroll yourself, or sign in as a client</h2>
    <p>PlanEnroll is the consumer site where you can shop plans or enroll on your own, with Luay as your agent. You do not need it to book a time.</p>
    <ul>
      <li>Shop or enroll yourself: use the PlanEnroll links in the cards above.</li>
      <li>Existing clients: <a href="%s"%s data-hb-ev="planenroll_login_click">PlanEnroll login</a></li>
    </ul>
%s
    <h2>Prefer a call back?</h2>
    <p>Call <a href="tel:+13016158289">(301) 615-8289</a>, text <a href="sms:+15713540146">(571) 354-0146</a>, use a call-back link in the cards above, or send the short form on any of our product pages. A licensed agent will call you back.</p>
  </div>
</article>

<section class="faq">
  <div class="wrap" style="max-width:880px">
    <div class="kicker">Common questions</div>
    <h2 class="section-title" style="font-size:30px;margin-bottom:24px">Booking questions</h2>
%s
  </div>
</section>

''' % (ext(BOOK, 'Book a time, no account needed', 'book_any_click', 'btn-primary', 'how to book hero'), TEXT, cards, CMS, GEN, NT, vid, faq)


def faq_schema():
    return json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}, indent=1, ensure_ascii=False)


def _one(s, a, b, what):
    if s.count(a) != 1: raise SystemExit('howtobook: %s not found once' % what)
    return s.replace(a, b, 1)


def page(out):
    p = os.path.join(out, PAGE); s = open(p, encoding='utf-8').read()
    # the old PlanEnroll explainer video and its VideoObject schema are removed (Dec 4 2026 review: it taught the profile
    # sign-up, home visits and 60-minute meetings, none of which match booking now)
    m = re.search(r'<h2>Watch: [^<]*</h2>\s*<video .*?</video>\s*<details><summary>Video transcript</summary>.*?</details>', s, re.S)
    video = m.group(0) if m else ''
    a = s.find('<div class="aep-banner sans"><strong>Scheduling goes through PlanEnroll.')
    b = s.find('<section class="related">')
    if a < 0 or b < a: raise SystemExit('howtobook: schedule page anchors not found')
    s = s[:a] + body(video) + s[b:]
    s, k = re.subn(r'<script type="application/ld\+json">\s*\{\s*"@context": "https://schema.org",\s*"@type": "VideoObject".*?</script>\s*', '', s, count=1, flags=re.S)
    if video and not k: raise SystemExit('howtobook: VideoObject schema not found')
    s = re.sub(r'<title>[^<]*</title>', '<title>%s</title>' % TITLE, s, count=1)
    for k in ('og:title', 'twitter:title'):
        s = re.sub(r'(<meta (?:property|name)="%s" content=")[^"]*(")' % k, lambda mm: mm.group(1) + TITLE + mm.group(2), s, count=1)
    for k in ('description', 'og:description', 'twitter:description'):
        s = re.sub(r'(<meta (?:property|name)="%s" content=")[^"]*(")' % k, lambda mm: mm.group(1) + DESC + mm.group(2), s, count=1)
    s, k = re.subn(r'<script type="application/ld\+json">\s*\{\s*"@context": "https://schema.org",\s*"@type": "FAQPage".*?</script>',
                   lambda mm: '<script type="application/ld+json">\n' + faq_schema() + '\n</script>', s, count=1, flags=re.S)
    if not k: raise SystemExit('howtobook: FAQ schema not found')
    s = s.replace('"name": "Schedule an appointment",', '"name": "How to book",', 1)
    s = _one(s, '</head>', CSS + '</head>', '</head>')
    s = _retarget(s, 'book_any_click')   # the bottom bar's Schedule button
    # header button books on this page (it said Plan Review)
    s = _one(s, '<a class="cta-btn sans" href="/#contact">Plan Review</a>',
             '<a class="cta-btn sans" href="%s"%s data-hb-ev="book_any_click" data-hb-place="header">Book a time</a>' % (BOOK, NT), 'header button')
    # clean poster: all four steps checked (video_life.py still at 17.4 s), instead of the mid-animation frame
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'videos', POSTER)
    if os.path.exists(src) and '/assets/video/what-happens-when-you-schedule.jpg' in s:
        shutil.copyfile(src, os.path.join(out, 'assets', 'video', POSTER))
        s = s.replace('/assets/video/what-happens-when-you-schedule.jpg', '/assets/video/' + POSTER)
    open(p, 'w', encoding='utf-8').write(s)
    return 1


# ---------------------------------------------------------------------------------------------------------------------
# 2. Links to it on every page, the popup, and the click events
NAV_RX = re.compile(r'(<nav class="menu sans"[^>]*>.*?)(\n?[ \t]*<a href="/contact">Contact</a>\s*</nav>)', re.S)
OLD_LINK = '<a href="/schedule-an-appointment">How scheduling works</a>'
OLD_HOW = 'href="/schedule-an-appointment">How scheduling works</a>'
FOOT_LINK = '<a href="/schedule-an-appointment">How to book or shop</a>'
FOOT_RX = re.compile(r'<footer>.*?</footer>', re.S)


def _foot(m):
    # add the footer link where the page never had the old one: after "Request a callback", else before Careers
    f = m.group(0)
    if FOOT_LINK in f: return f
    r = re.subn(r'(\n([ \t]*)<a href="[^"]*">Request a callback</a>)', lambda x: x.group(1) + '\n' + x.group(2) + FOOT_LINK, f, count=1)
    if r[1]: return r[0]
    return re.sub(r'(\n([ \t]*))(<a href="/careers">Careers</a>)', lambda x: x.group(1) + FOOT_LINK + x.group(1) + x.group(3), f, count=1)

CHAT_EV_OLD = "    if(/^tel:/i.test(h)){ ev('phone_click',{place:place(el)}); }"
CHAT_EV_NEW = ("    if(el.hasAttribute('data-hb-ev')){ ev(el.getAttribute('data-hb-ev'),{place:el.getAttribute('data-hb-place')||place(el)}); }\n" + CHAT_EV_OLD)
POP_OLD = '<a class="hb-pop-call sans" href="tel:+13016158289">or call (301) 615-8289</a></p>'
POP_NEW = ('<a class="hb-pop-call sans" href="tel:+13016158289">or call (301) 615-8289</a></p>'
           '<p class="hb-pop-how sans"><a href="/schedule-an-appointment">See every way to book or shop</a></p>')
POP_CAL_OLD = "var CAL='%s';" % GEN
POP_CAL_NEW = "var CAL='%s';" % SCHED


def chat(out):
    p = os.path.join(out, 'assets', 'chat.js'); s = open(p, encoding='utf-8').read()
    for a, b in ((CHAT_EV_OLD, CHAT_EV_NEW), (POP_OLD, POP_NEW), (POP_CAL_OLD, POP_CAL_NEW)):
        s = _one(s, a, b, 'chat.js anchor ' + a[:40])
    open(p, 'w', encoding='utf-8').write(s)


# ---------------------------------------------------------------------------------------------------------------------
# 3. Booking links by product
LIFE_LINES = {'life', 'final_expense', 'iul', 'kids', 'mortgage', 'veterans'}
HEALTH_LINES = {'medicare', 'area', 'health'}
ACA_SLUGS = {'aca-health-insurance', 'lost-health-coverage', 'self-employed-health-insurance', 'private-health-insurance', 'hsa-health-plans'}
GEN_A = re.compile(r'<a ([^>]*?)href="%s"((?:(?!planenroll_login)[^>])*)>([^<]*)</a>' % re.escape(GEN))   # the existing-client login link stays
SIGN_IN = ' PlanEnroll asks you to sign in or make a profile before you pick a time.'


def _retarget(s, ev):
    def f(m):
        attrs = (m.group(1) + m.group(2)).replace(' target="_blank"', '').replace(' rel="noopener"', '').strip()
        attrs = (attrs + ' ') if attrs else ''
        tag = (' data-hb-ev="%s"' % ev) if ev else ''
        return '<a %shref="%s"%s%s>%s</a>' % (attrs, SCHED, NT, tag, m.group(3))
    return GEN_A.sub(f, s)


def _line(s):
    m = re.search(r'<body[^>]*\bdata-line="([^"]*)"', s)
    return m.group(1) if m else ''


def product_links(out):
    n = {'life pages': 0, 'health pages': 0, 'area life blocks': 0, 'aca shop links': 0, 'other pages': 0}
    for f in glob.glob(os.path.join(out, '**', '*.html'), recursive=True):
        if '/assets/video' in f: continue
        s = open(f, encoding='utf-8', errors='ignore').read(); o = s
        if GEN not in s: continue
        slug = os.path.basename(f)[:-5]; line = _line(s)
        if line == 'annuity' or slug == PAGE[:-5]: continue   # annuity pages book Wealth already; the guide page is written above
        # the life section on every area page books Life
        s, k = re.subn(r'<p class="hb-life hb-life-cta sans">.*?</p>', lambda m: _retarget(m.group(0), 'book_life_click'), s, flags=re.S)
        n['area life blocks'] += k
        if line in LIFE_LINES:
            ev, label, t = 'book_life_click', 'Book a Life appointment', 'Life'; n['life pages'] += 1
        elif line in HEALTH_LINES:
            ev, t = 'book_health_click', 'Health'
            label = 'Book a Medicare appointment' if line in ('medicare', 'area') else 'Book a Health appointment'; n['health pages'] += 1
        else:
            ev, label, t = '', '', ''; n['other pages'] += 1
        if t:
            s = s.replace('choose <strong>%s</strong>.' % t, 'choose <strong>%s</strong>.%s' % (t, SIGN_IN), 1)
            s = re.sub(r'(<p class="hb-hero-alt sans">.*?<a href="%s"[^>]*>)Schedule a time(</a>)' % re.escape(GEN), lambda m: m.group(1) + label + m.group(2), s, count=1, flags=re.S)
        s = _retarget(s, ev)
        if slug in ACA_SLUGS or slug.endswith('-aca-health-insurance'):
            shop = ext(SHOP_ACA, 'Shop ACA plans yourself', 'shop_aca_click', 'hb-book-how')
            s, k1 = re.subn(r'(<div class="hb-book-cta sans"><a class="btn-primary" href="%s"[^>]*>[^<]*</a>)' % re.escape(SCHED), lambda m: m.group(1) + shop, s, count=1)
            s, k2 = re.subn(r'(<p class="hb-hero-alt sans">.*?<a href="%s"[^>]*>[^<]*</a>)' % re.escape(SCHED),
                            lambda m: m.group(1) + '<span aria-hidden="true"> &middot; </span>' + ext(SHOP_ACA, 'Shop ACA plans', 'shop_aca_click'), s, count=1, flags=re.S)
            s = s.replace('choose <strong>Health</strong>.' + SIGN_IN,
                          'choose <strong>Health</strong>.' + SIGN_IN + ' To shop plans yourself, open Shop ACA plans and choose General Health Insurance (ACA marketplace).', 1)
            n['aca shop links'] += k1 + k2
        if s != o: open(f, 'w', encoding='utf-8').write(s)
    return n


def links(out):
    n = {'menu': 0, 'footer and boxes': 0, 'footer added': 0}
    for f in glob.glob(os.path.join(out, '**', '*.html'), recursive=True):
        if '/assets/video' in f: continue
        s = open(f, encoding='utf-8', errors='ignore').read(); o = s
        if '<a href="/schedule-an-appointment">%s</a>' % LABEL not in s:
            s, k = NAV_RX.subn(lambda m: m.group(1) + '\n      <a href="/schedule-an-appointment">%s</a>' % LABEL + m.group(2), s, count=1); n['menu'] += k
        n['footer and boxes'] += s.count(OLD_HOW)
        s = s.replace(OLD_LINK, '<a href="/schedule-an-appointment">How to book or shop</a>')   # footer
        s = s.replace(OLD_HOW, 'href="/schedule-an-appointment">Every way to book</a>')   # booking boxes
        t = FOOT_RX.sub(_foot, s, count=1); n['footer added'] += int(t != s); s = t
        if s != o: open(f, 'w', encoding='utf-8').write(s)
    return n


def apply(out):
    r = {'page': page(out)}
    chat(out)
    r['links'] = links(out)
    r['products'] = product_links(out)
    return r
