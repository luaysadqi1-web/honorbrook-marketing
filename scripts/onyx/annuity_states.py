"""Honorbrook Onyx: one annuity page per licensed market, /<state-slug>-annuities (Dec 3, 2026).

Owner, Dec 3 2026: organic ANNUITY leads first, in all 17 markets, and every annuity page leads to a booked Wealth appointment
(PlanEnroll scheduling -> IntegrityCONNECT calendar). The quote form is the second choice.

How the pages are built (scripts/onyx/build.py runs write_pages() right after annuity_funnel.apply()):
- Shell: the finished <state>-life-insurance page of the same state (head, header, menu, footer, bottom bar, scripts), so the
  annuity page gets exactly the same header, footer and styles. Its main content, schema and reviews block are replaced.
- Rules table: ONLY facts marked verified=true in data/annuity_facts/*.json (opened on the primary page Dec 3, 2026). Every
  row names its source and links it, with the date checked. A state with no verified fact for a row has no row.
  The wording of each row is written here (CURATED) and must stay within what that fact says.
- Census: ACS 2020-2024 5-year county estimates (scripts/county_data/v2/people.json, life_wealth.json) summed to the state.
  A sum is shown as a total only when every county has a reliable value; otherwise as "at least" the sum of those that do.
- Quote form: the finished /annuities form (money questions and hot flags from annuity_funnel.py), with its own subject/topic.
- Never: guaranty associations, prices or rates, "free", superlatives, urgency, offices outside Northern Virginia.
  "Guaranteed" only beside the claims-paying-ability caveat.
"""
import glob
import html
import json
import os
import re
import zlib

import annuity_funnel as af
import life

HERE = os.path.dirname(os.path.abspath(__file__))
FACTS_DIR = os.path.join(HERE, 'data', 'annuity_facts')
V2 = os.path.join(os.path.dirname(HERE), 'county_data', 'v2')
SITE_URL = 'https://honorbrook-insurance.com'
ORG = SITE_URL + '/#organization'
PERSON = SITE_URL + '/#luay-sadqi'
DATE = '2026-12-03'
DATE_TEXT = 'December 3, 2026'
CHECKED = 'checked Dec 3, 2026'
ACS_URL = 'https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/'
ACS_NAME = 'Census Bureau, American Community Survey 2020-2024 5-year estimates'

def url(slug): return '/%s-annuities' % slug


DOI_NAME = {'GA': 'Georgia Office of the Commissioner of Insurance and Safety Fire'}   # as oci.georgia.gov writes it (Dec 3 review)


def _st(st):
    st = list(st)
    if st[1] in DOI_NAME: st[4] = DOI_NAME[st[1]]
    return tuple(st)

# state FIPS by abbreviation (Census)
FIPS = {'VA': '51', 'MD': '24', 'WV': '54', 'GA': '13', 'NC': '37', 'SC': '45', 'TX': '48', 'LA': '22', 'AL': '01', 'MI': '26',
        'IN': '18', 'DE': '10', 'DC': '11', 'KY': '21', 'PA': '42', 'TN': '47', 'FL': '12'}

# ---------------------------------------------------------------------------------------------------------------------
# Rules table and state-specific sentences. Each entry: (row label, text shown, fact key). The fact must exist and be verified.
# 'more' sentences are used in the product sections so each page explains its own state's rules.
CURATED = {
    'VA': {
        'free_look': ('Free look on a replacement', 'If the annuity replaces an existing policy or contract, you must be told of a right to examine it for at least 10 days from delivery, with an unconditional full refund of premiums.', 'free_look_replacement'),
        'rule': ('Best interest standard', 'An agent must act in the consumer&rsquo;s best interest when recommending an annuity. Virginia&rsquo;s rule was amended to add this standard effective September 1, 2021.', 'best_interest_standard'),
        'tax': ('State income tax', 'Virginia law gives a $12,000 age deduction to people 65 or older. For anyone born after January 1, 1939, it shrinks by $1 for every $1 that adjusted federal adjusted gross income (which leaves out Social Security benefits) is over $50,000 for a single filer or $75,000 for a married couple.', 'state_income_tax_age_deduction'),
        'help': ('Questions or complaints', 'The State Corporation Commission&rsquo;s Bureau of Insurance takes complaints through its online Insurance Complaint Portal.', 'complaint_page'),
        'more': {'rollover': ('On a replacement, the agent must give you Form 30-A, &ldquo;Important Notice: Replacement of Life Insurance or Annuities,&rdquo; no later than when the application is taken, and a copy stays with you.', 'replacement_notice'),
                 'fia': ('Virginia agents must complete a one-time four-credit annuity suitability course that includes the best interest standard before they sell annuities.', 'agent_training'),
                 'myga': ('When an annuity would replace another, the agent has to weigh the whole exchange, including any surrender charge and the start of a new surrender period.', 'replacement_review')},
    },
    'MD': {
        'free_look': ('Free look', 'Maryland law lets the owner return an annuity contract for cancellation, by written notice, for 10 days after it is delivered. Contracts for employer plans where taking part is a condition of employment are excepted.', 'free_look'),
        'free_look2': ('Free look on a replacement', 'When an annuity replaces another policy or contract, the replacing insurer must give notice of a right to return it within 30 days after delivery.', 'free_look_replacement'),
        'rule': ('Best interest standard', 'An agent must act in the consumer&rsquo;s best interest when recommending an annuity. Maryland adopted the rule effective October 8, 2022.', 'best_interest_standard'),
        'tax': ('State income tax', 'Social Security is not taxed in Maryland. At 65 or older, a pension exclusion can apply to income from employer plans qualified under 401(a), 403 or 457(b), reduced by Social Security. IRAs, Roth IRAs and rollover IRAs do not qualify.', 'state_income_tax_pension_exclusion'),
        'tax_also': 'state_income_tax_social_security',
        'more': {'fia': ('Maryland agents must complete a one-time four-credit annuity training course approved by the Insurance Administration before selling annuities.', 'agent_training')},
    },
    'DC': {
        'tax': ('Income tax', 'DC once let people 62 or older exclude up to $3,000 of pension, military retired pay or annuity income paid by the District of Columbia or the federal government. That exclusion applies only to tax years that began before January 1, 2015, and it never covered private annuities. Social Security benefits that are taxed federally are excluded from DC gross income.', 'state_income_tax_retirement'),
        'help': ('Questions or complaints', 'The Department of Insurance, Securities and Banking takes complaints through its &ldquo;File a Complaint or Report Fraud&rdquo; page.', 'complaint_page'),
        'more': {},
    },
    'WV': {
        'free_look': ('Ten-day return notice', 'West Virginia Code 33-6-11b requires a notice allowing return within ten days of receipt, for a premium refund, on life and sickness and accident policies, certificates and contracts. Group annuities for qualified plans are exempt. Read the free-look notice printed on your own contract.', 'free_look'),
        'rule': ('Best interest standard', 'West Virginia&rsquo;s Suitability in Annuity Transactions rule requires agents to act in the consumer&rsquo;s best interest, effective June 8, 2023.', 'best_interest_standard'),
        'tax': ('State income tax', 'Taxpayers 65 or older get the higher of an $8,000 modification or certain itemized modifications. Taxable Social Security is fully exempt at or below $50,000 of federal adjusted gross income ($100,000 joint); above that, 65% is exempt for tax year 2025 and 100% from tax year 2026.', 'state_income_tax_senior_modification'),
        'help': ('Questions or complaints', 'The Offices of the Insurance Commissioner&rsquo;s Consumer Services handles annuity complaints through its Life and Health unit.', 'complaint_page'),
        'more': {'fia': ('West Virginia agents must complete a one-time annuity training course worth four continuing education credits before selling annuities.', 'agent_training')},
        'tax_also': 'state_income_tax_social_security',
    },
    'NC': {
        'free_look': ('Free look', 'If the buyer&rsquo;s guide and disclosure document are not given at or before application, you get a free-look period of at least 15 days.', 'free_look_disclosure'),
        'rule': ('Annuity sales rule', 'North Carolina&rsquo;s rule 11 NCAC 12 .0462, &ldquo;Suitability in Annuity Transactions,&rdquo; carries an effective date of January 1, 2023.', 'best_interest_standard'),
        'tax': ('State income tax', 'Social Security benefits that are taxed federally can be deducted on the North Carolina return.', 'state_income_tax_social_security'),
        'guide': ('State consumer page', '&ldquo;Annuities,&rdquo; North Carolina Department of Insurance, with links to request assistance or file a complaint.', 'consumer_page'),
        'more': {},
    },
    'SC': {
        'free_look': ('Free look', 'If the Buyer&rsquo;s Guide and disclosure document are not given at or before application, you get a free look of at least 15 days (Reg. 69-39).', 'free_look_disclosure'),
        'free_look2': ('Free look on a replacement', 'When an annuity replaces another, the replacing insurer must give notice of a right to return it within 30 days of delivery (Reg. 69-12.1).', 'free_look_replacement'),
        'rule': ('Best interest standard', 'Regulation 69-29, &ldquo;Suitability in Annuity Transactions,&rdquo; requires agents to act in the consumer&rsquo;s best interest. It was amended effective May 27, 2022.', 'best_interest_standard'),
        'tax': ('State income tax', 'The Department of Revenue describes a retirement income deduction of up to $3,000 a year under 65 and up to $10,000 a year from 65, a separate $15,000 deduction starting the year a resident turns 65, and no state tax on federally taxed Social Security. A tax professional can tell you how these apply to you.', 'state_income_tax_retirement'),
        'guide': ('State consumer guide', '&ldquo;Buying Fixed Deferred Annuities,&rdquo; listed on the South Carolina Department of Insurance life insurance page.', 'consumer_guide'),
        'more': {'fia': ('After South Carolina&rsquo;s rule changed on May 27, 2022, agents who had taken the older annuity course had six months to take a new four-credit course or a one-time one-credit update.', 'agent_training')},
    },
    'GA': {
        'free_look': ('Free look', 'At least 10 days after actual delivery to review an annuity, with a full refund if you return it, according to the Georgia insurance department&rsquo;s Annuity Tips.', 'free_look'),
        'rule': ('Best interest standard', 'Georgia&rsquo;s Suitability in Annuity Transactions rule includes a best interest duty, effective July 1, 2023 or six months after adoption, whichever is later.', 'best_interest_rule'),
        'tax': ('State income tax', 'Georgia&rsquo;s retirement income exclusion applies at 62 or older (or if permanently and totally disabled), and income from pensions and annuities counts as retirement income. The dollar limit is on the current Form IT-511 worksheet.', 'state_income_tax'),
        'guide': ('State consumer page', '&ldquo;Annuity Tips,&rdquo; Georgia Office of the Commissioner of Insurance and Safety Fire.', 'consumer_guide'),
        'more': {'rollover': ('Georgia&rsquo;s insurance department warns that a replacement annuity starts a new set of surrender charges.', 'replacement_note'),
                 'fia': ('Georgia agents must complete a one-time four-credit annuity training course before selling annuities.', 'agent_training')},
    },
    'TX': {
        'free_look': ('Free look', 'Annuities sold in Texas must have a 20-day free-look period. Replacement annuities have 30 days.', 'free_look'),
        'rule': ('Best interest standard', 'House Bill 1777 (2021) amended Insurance Code chapter 1115 for annuity best interest standards. A new four-credit training course applies to annuities sold on or after January 1, 2022.', 'best_interest_rule'),
        'tax': ('State income tax', 'The Texas Constitution bars the legislature from taxing the net incomes of individuals (Article 8, Section 24-a, added in 2019).', 'state_income_tax'),
        'guide': ('State consumer guide', '&ldquo;Annuities guide,&rdquo; Texas Department of Insurance.', 'consumer_guide'),
        'help': ('Questions or complaints', 'The Texas Department of Insurance has a page for life insurance and annuity complaints.', 'complaint_page'),
        'more': {'rollover': ('The Texas Department of Insurance says it is against the law for an agent to recommend replacing your annuity just to earn a commission.', 'senior_protection'),
                 'fia': ('Texas agents must complete an annuity best interest course, then eight hours of annuity continuing education each license term.', 'agent_training')},
    },
    'LA': {
        'free_look': ('Free look', 'Annuity contracts must state that 10 days are allowed from actual receipt to examine the contract, and it may be surrendered for a refund in that time.', 'free_look'),
        'rule': ('Annuity sales rules', 'Act 73 of 2023 (R.S. 22:919) directs the commissioner to adopt standards agents must follow when selling annuities.', 'rulemaking_authority'),
        'tax': ('State income tax', 'For tax periods beginning on or after January 1, 2025, up to $12,000 a year of retirement income, including pension and annuity income, is exempt for each person 65 or older.', 'state_income_tax'),
        'guide': ('State consumer guide', '&ldquo;Consumer&rsquo;s Guide to Fixed Deferred Annuities&rdquo; (Rev. 11/2025), Louisiana Department of Insurance. It includes an appendix on indexed annuities.', 'consumer_guide'),
        'tax_also': 'state_income_tax_ldr',
        'more': {},
    },
    'AL': {
        'free_look': ('Free look', 'If the Buyer&rsquo;s Guide and disclosure document are not given at or before application, you get a free look of at least 15 days.', 'free_look'),
        'rule': ('Best interest standard', 'Alabama adopted the best interest standard in its annuity suitability rule, Chapter 482-1-137, effective January 1, 2022. The rule says it creates no fiduciary duty.', 'best_interest_rule'),
        'tax': ('State income tax', 'For tax year 2025, taxpayers 65 or older with taxable retirement income may exclude up to $6,000 each. The schedule does not say whether every kind of annuity income qualifies.', 'state_income_tax'),
        'more': {'fia': ('Alabama agents must complete a one-time four-credit annuity training course approved by the department.', 'agent_training')},
    },
    'MI': {
        'free_look': ('Free look', 'At least 10 days after you receive the annuity contract, with a prompt refund of the premium if you return it.', 'free_look'),
        'rule': ('Best interest standard', 'Michigan&rsquo;s Insurance Code requires agents to act in the consumer&rsquo;s best interest when recommending an annuity (Public Act 266 of 2020).', 'best_interest'),
        'tax': ('State income tax', 'Michigan&rsquo;s retirement and pension subtraction is phasing in: for tax year 2025 up to 75% for people born from 1946 through 1966, and for tax year 2026 and later up to 100% with no birth-year limit.', 'state_tax_retirement'),
        'help': ('Questions or complaints', 'The Department of Insurance and Financial Services takes complaints online at Michigan.gov/DIFScomplaints.', 'complaint_page'),
        'more': {'myga': ('Before recommending or selling an annuity, a Michigan agent must give you form FIS 2367, the Insurance Agent (Producer) Disclosure for Annuities.', 'producer_disclosure'),
                 'rollover': ('On an exchange or replacement, the agent must weigh surrender charges, a new surrender period, lost benefits, added fees and any exchange or replacement in the past 60 months.', 'replacement_review'),
                 'fia': ('Agents licensed on or after June 29, 2021 must complete a one-time four-credit annuity course before selling annuities in Michigan.', 'agent_training')},
    },
    'IN': {
        'free_look': ('Free look', 'A 10-day free look, and the annuity can be returned to the company or to the agent who sold it.', 'free_look'),
        'rule': ('Best interest standard', 'Indiana amended its annuity rule, 760 IAC 1-72, to the best interest standard, effective July 1, 2024.', 'best_interest'),
        'tax': ('State income tax', 'The Department of Revenue&rsquo;s guidance for seniors (February 2024) lists deductions for civil service annuities, military retirement and Social Security benefits. It lists no general deduction for private annuity income.', 'state_tax_retirement'),
        'help': ('Questions or complaints', 'The Indiana Department of Insurance takes written complaints through its online consumer complaint portal.', 'complaint_page'),
        'more': {'myga': ('Indiana annuity contracts must include a table of cash surrender values for 20 years, where one applies, and a statement that nonforfeiture values are not less than the law requires.', 'senior_protection'),
                 'fia': ('Indiana agents licensed on or after July 1, 2024 complete a one-time four-hour course that includes the best interest standard before selling annuities.', 'agent_training')},
    },
    'KY': {
        'free_look': ('Free look', 'If the Annuity Buyer&rsquo;s Guide and disclosure document are not given at or before application, you get at least 15 days to return the contract without penalty.', 'free_look'),
        'free_look2': ('Free look on a replacement', 'When an annuity replaces another, you may return the new contract within 30 days of delivery for an unconditional full refund on a fixed contract.', 'replacement_free_look'),
        'rule': ('Best interest standard', 'Kentucky&rsquo;s annuity suitability regulation, 806 KAR 12:120, requires agents to act in the consumer&rsquo;s best interest, effective January 4, 2022.', 'best_interest'),
        'tax': ('State income tax', 'Kentucky allows a pension income exclusion of up to $31,110 for pension and retirement income included in federal adjusted gross income. Some retirees with federal, Kentucky or Kentucky local government service before January 1, 1998 can exclude more.', 'state_tax_retirement'),
        'guide': ('State consumer guide', '&ldquo;Annuities and Senior Citizens&rdquo; (June 2022), Kentucky Department of Insurance.', 'consumer_guide'),
        'help': ('Questions or complaints', 'The Kentucky Department of Insurance&rsquo;s Division of Consumer Protection investigates consumer complaints, through its &ldquo;File a Complaint&rdquo; page.', 'complaint_page'),
        'more': {'fia': ('A Kentucky agent may not sell an annuity without the product knowledge and training the regulation requires.', 'agent_training')},
    },
    'PA': {
        'free_look': ('Free look', 'An individual annuity contract must carry a notice that you may return it within at least 10 days of its delivery. On a fixed annuity, the premium you paid is refunded.', 'free_look'),
        'free_look2': ('Free look on a replacement', 'If the new annuity replaces another annuity or a life insurance policy, the return period is at least 20 days from delivery, or at least 45 days when the new contract is with the same insurer or insurer group, with the premium refunded on a fixed annuity.', 'replacement_free_look'),
        'free_look2_also': 'free_look',
        'rule': ('Best interest standard', 'Act 99 of 2021 requires agents to act in the client&rsquo;s best interest when recommending an annuity, effective June 20, 2022.', 'best_interest'),
        'tax': ('State income tax', 'Income from an annuity bought outside an employer plan is taxed by Pennsylvania as interest income. Distributions from eligible retirement plans after retirement age are not taxable compensation; for an IRA, that is when no federal early-withdrawal penalty applies, such as age 59&frac12;.', 'state_tax_retirement'),
        'guide': ('State consumer page', '&ldquo;Annuities,&rdquo; Pennsylvania Insurance Department Consumer Help Center.', 'consumer_guide'),
        'help': ('Questions or complaints', 'To complain about an agent who sold you an annuity, the Pennsylvania Insurance Department points you to its &ldquo;File a Complaint, Ask a Question or Get Help&rdquo; page.', 'complaint_page'),
        'more': {'myga': ('The Pennsylvania Insurance Department urges older buyers to use the free-look period if they change their mind, and to make the check out to the insurance company, not the agent.', 'senior_protection'),
                 'fia': ('Pennsylvania agents complete a department-approved four-credit best interest course before selling annuities.', 'agent_training')},
        'tax_also': 'state_tax_retirement_age',
    },
    'DE': {
        'free_look': ('Free look on a replacement', 'When an annuity replaces another, the insurer must give notice of a right to an unconditional refund of all premiums within 20 days of delivery.', 'replacement_free_look'),
        'rule': ('Best interest standard', 'Regulation 1214 requires agents to act in the consumer&rsquo;s best interest, with amendments effective August 1, 2021.', 'best_interest'),
        'tax': ('State income tax', 'People 60 or older may exclude up to $12,500 each of pension and eligible retirement income; under 60, up to $2,000 of pension income. Social Security is not taxed in Delaware. The page does not name a tax year.', 'state_tax_retirement'),
        'guide': ('State consumer page', '&ldquo;Annuities,&rdquo; Delaware Department of Insurance.', 'consumer_guide'),
        'help': ('Questions or complaints', 'The Delaware Department of Insurance takes complaints and appeals through its &ldquo;File a Complaint/Appeal&rdquo; page.', 'complaint_page'),
        'more': {'rollover': ('On an exchange or replacement, a Delaware agent must weigh surrender charges, a new surrender period, lost benefits, added fees and any exchange or replacement in the past 60 months.', 'replacement_review'),
                 'fia': ('Delaware agents must complete a one-time four-credit annuity training course before selling annuities.', 'agent_training')},
    },
    'TN': {
        'rule': ('Best interest standard', 'Tennessee&rsquo;s updated rule 0780-01-86, &ldquo;Suitability in Annuity Transactions,&rdquo; requires agents to act in the consumer&rsquo;s best interest, effective January 1, 2024.', 'best_interest_rule'),
        'tax': ('State income tax', 'Tennessee&rsquo;s Hall income tax on interest and dividends was repealed for tax periods beginning January 1, 2021.', 'state_income_tax'),
        'guide': ('State consumer page', '&ldquo;Life Insurance and Annuities Information,&rdquo; Tennessee Department of Commerce and Insurance.', 'consumer_guide'),
        'help': ('Questions or complaints', 'The Tennessee Department of Commerce and Insurance takes insurance complaints on its &ldquo;File an Insurance Complaint&rdquo; page.', 'complaint_page'),
        'more': {'fia': ('Tennessee agents must complete an approved four-credit annuity training course.', 'agent_training')},
    },
    'FL': {
        'free_look': ('Free look', 'Fixed and variable annuities must give an unconditional refund for at least 21 days.', 'free_look'),
        'rule': ('Best interest standard', 'An agent recommending an annuity must act in the consumer&rsquo;s best interest. The statute says this creates no fiduciary obligation.', 'best_interest_rule'),
        'tax': ('State income tax', 'Florida does not impose a personal income tax.', 'state_income_tax'),
        'guide': ('State consumer page', '&ldquo;Annuity Overview,&rdquo; Florida Department of Financial Services.', 'consumer_guide'),
        'help': ('Questions or complaints', 'The Department of Financial Services takes concerns about insurance products, annuities included, through its online Consumer Assistance Portal.', 'complaint_page'),
        'more': {'fia': ('For buyers 65 or older, Florida caps surrender or deferred sales charges at 10% of the amount withdrawn and allows none after the 10th policy year (accredited investors excepted).', 'senior_protection'),
                 'myga': ('Florida agents must complete a one-time four-hour annuity training course before selling annuities.', 'agent_training')},
    },
}

# Annuity posts linked from the state pages: a fixed core set, plus two that rotate by state so the pages do not all match.
POSTS = [('how-are-annuities-taxed', 'How annuities are taxed'), ('what-is-a-fixed-indexed-annuity-fia', 'What a fixed indexed annuity is'),
         ('ira-rollover-into-an-annuity-what-to-ask-first', 'IRA or 401(k) rollover into an annuity: what to ask first'),
         ('1035-exchange-annuity-the-180-day-rule-explained', 'The 1035 exchange of an annuity')]
POSTS_ROTATE = [('what-is-a-single-premium-annuity-who-is-it-for', 'What a single premium annuity is, and who it is for'),
                ('can-i-roll-over-my-tsp-to-an-ira-or-401k', 'Rolling over a TSP'), ('can-i-roll-my-403b-into-an-annuity', 'Rolling a 403(b) into an annuity'),
                ('457b-rollover-to-an-annuity-governmental-vs-non-governmental', '457(b) rollovers: governmental and non-governmental plans'),
                ('qlac-longevity-annuity-and-required-minimum-distributions', 'QLACs and required minimum distributions'),
                ('pension-lump-sum-or-monthly-payments-and-rolling-into-an-annuity', 'Pension lump sum or monthly payments'),
                ('direct-vs-indirect-rollover-why-the-60-day-rule-and-20-withholding-trip-people-up', 'Direct and indirect rollovers: the 60-day rule'),
                ('what-to-do-with-your-401k-when-you-retire-or-leave-a-job', 'What to do with a 401(k) when you retire'),
                ('fixed-indexed-annuity-vs-cd-vs-bond-where-does-an-fia-fit', 'Fixed indexed annuity, CD or bond'),
                ('what-happens-to-a-fixed-indexed-annuity-when-you-die', 'What happens to a fixed indexed annuity when you die'),
                ('inherited-ira-and-annuities-spouse-vs-non-spouse-rollover-rules', 'Inherited IRAs and annuities'),
                ('turning-65-with-a-401k-medicare-and-retirement-savings', 'Turning 65 with a 401(k)')]

_facts = {}
_census = {}
e = html.escape


def _n(x): return '{:,}'.format(int(round(x)))


def _pick(key, options): return options[zlib.crc32(key.encode('utf-8')) % len(options)]


_SECTIONS = [('intro', 4), ('myga', 4), ('fia', 4), ('inc', 4), ('roll', 3), ('help', 3)]
_COMBO = {}


def _var(slug, section, options):
    """A variant per section, chosen so that every two states differ in as many sections as possible (greedy, deterministic)."""
    if not _COMBO:
        import itertools
        allc = list(itertools.product(*[range(n) for _, n in _SECTIONS]))
        for st in life.STATES:
            best = max(allc, key=lambda c: (min([sum(x != y for x, y in zip(c, d)) for d in _COMBO.values()] or [99]), -allc.index(c)))
            _COMBO[st[2]] = best
    n = dict(_SECTIONS)[section]
    if len(options) != n: raise SystemExit('annuity_states: %s needs %d variants' % (section, n))
    return options[_COMBO[slug][[k for k, _ in _SECTIONS].index(section)]]


def facts():
    """{ab: {key: fact}} from data/annuity_facts/*.json; only facts marked verified=true."""
    if _facts: return _facts
    names = {st[0]: st[1] for st in life.STATES}
    for p in sorted(glob.glob(os.path.join(FACTS_DIR, 'annuity_facts_*.json'))):
        for st, v in json.load(open(p, encoding='utf-8')).items():
            if st.startswith('_'): continue
            ab = st if st in FIPS else names.get(st)
            if not ab: raise SystemExit('annuity_states: unknown state in %s: %s' % (p, st))
            _facts.setdefault(ab, {}).update({k: x for k, x in v.items() if isinstance(x, dict) and x.get('verified') is True})
            for x in v.values():
                if isinstance(x, dict) and re.match(r'\d{4}-\d\d-\d\d$', x.get('checked') or ''): _last[ab] = max(_last.get(ab, DATE), x['checked'])
    return _facts


_last = {}
_MONTH = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')


def _long(d):
    y, m, dd = d.split('-'); return '%s %d, %s' % (_MONTH[int(m) - 1], int(dd), y)


def updated(ab):
    """ISO date the state's page last changed: the latest date any of its facts (or not-verified notes) was checked."""
    facts(); return max(DATE, _last.get(ab, DATE))


def read_when(ab, on='on '):
    """'on December 3, 2026', or 'between December 3 and December 9, 2026' when a source shown on the page was opened later."""
    c = CURATED[ab]
    keys = [c[k][2] for k in ('free_look', 'free_look2', 'rule', 'tax', 'guide', 'help') if k in c] + [x[1] for x in c.get('more', {}).values()]
    keys += [c[k] for k in ('tax_also', 'free_look2_also') if c.get(k)]
    last = max([DATE] + [fact(ab, k).get('checked') or DATE for k in keys])
    if last <= DATE: return on + DATE_TEXT
    return 'between %s and %s' % (DATE_TEXT.split(',')[0], _long(last))


def fact(ab, key):
    f = facts().get(ab, {}).get(key)
    if not f or not f.get('url') or not f.get('citation'): raise SystemExit('annuity_states: %s: fact %s missing or not verified' % (ab, key))
    if 'guaranty' in json.dumps(f).lower(): raise SystemExit('annuity_states: %s: fact %s mentions a guaranty association' % (ab, key))
    return f


def census(ab):
    """State sums of the county estimates: (value, complete?) per field."""
    if not _census:
        P = json.load(open(os.path.join(V2, 'people.json'), encoding='utf-8'))
        L = json.load(open(os.path.join(V2, 'life_wealth.json'), encoding='utf-8'))
        for a, f in FIPS.items():
            pk = [k for k in P if k[:2] == f and k != '_meta']; lk = [k for k in L if k[:2] == f and k != '_meta']
            out = {}
            for D, keys, field in ((P, pk, 'pop_65_plus'), (P, pk, 'pop_55_64'), (L, lk, 'hh_retirement_income'), (L, lk, 'households'),
                                   (L, lk, 'hh_social_security')):
                have = [D[k][field]['value'] for k in keys if field in D[k]]
                out[field] = (sum(have), len(have) == len(keys) and len(keys) > 0, len(have), len(keys))
            top = sorted(((P[k]['pop_65_plus']['value'], P[k]['name']) for k in pk if 'pop_65_plus' in P[k]), reverse=True)
            out['top65'] = [(v, re.sub(r',\s*[A-Z]{2}$', '', nm)) for v, nm in top[:3]] if len(pk) >= 4 else []
            _census[a] = out
    return _census[ab]


def _cnum(c, field):
    v, full, k, n = c[field]
    return ('about %s' % _n(v)) if full else ('at least %s' % _n(v))


def census_para(st):
    name, ab, slug, the, doi, doi_url, cword = st
    c = census(ab)
    if not c['pop_65_plus'][2]: return ''
    v = dict(the=e(the), p65=_cnum(c, 'pop_65_plus'), p55=_cnum(c, 'pop_55_64'))
    s = _pick(slug + 'c', ['Census estimates count %(p65)s people 65 or older in %(the)s, and %(p55)s more between 55 and 64. ',
                           'In %(the)s, %(p65)s residents are 65 or older and %(p55)s are 55 to 64, by Census estimates. ',
                           '%(the)s has %(p65)s residents 65 or older and %(p55)s between 55 and 64, according to Census estimates. ']) % v
    if c['top65']:
        t = c['top65']
        s += 'The largest counts of residents 65 or older are in %s (%s), %s (%s) and %s (%s). ' % tuple(x for v, nm in t for x in (e(nm), _n(v)))
    hr, hh = c['hh_retirement_income'], c['households']
    if hr[1] and hh[1] and hh[0]:
        pct = 100.0 * hr[0] / hh[0]; avg = _avg_share()
        s += _pick(slug + 'h', ['About %s households, %.1f%% of all households there, report retirement income such as pensions or annuity, IRA or 401(k) withdrawals. ',
                                'Retirement income, meaning pensions or annuity, IRA or 401(k) withdrawals, shows up in about %s households, or %.1f%% of the total. ',
                                'Some %s households (%.1f%%) report income from pensions or from annuity, IRA or 401(k) withdrawals. ']) % (_n(hr[0]), pct)
        if avg: s += 'Across the 17 markets where we are licensed, the share is %.1f%%, so %s is %s. ' % (
            avg, e(the), 'above that' if pct > avg + 0.2 else 'below that' if pct < avg - 0.2 else 'close to it')
    elif hr[2]:
        s += 'At least %s households report retirement income such as pensions or annuity, IRA or 401(k) withdrawals. ' % _n(hr[0])
    part = any(not c[f][1] for f in ('pop_65_plus', 'pop_55_64', 'hh_retirement_income'))
    note = (' Figures marked &ldquo;at least&rdquo; leave out counties whose estimate is not reliable enough to publish.' if part else '')
    return ('%sSource: <a href="%s" rel="noopener" target="_blank">%s</a>, summed from county estimates; the figures describe residents, '
            'not who owns or needs an annuity.%s' % (s, ACS_URL, ACS_NAME, note))


def _avg_share():
    """Retirement-income share of households across the markets whose county figures are all reliable."""
    t = [census(a) for a in FIPS]; t = [c for c in t if c['hh_retirement_income'][1] and c['households'][1]]
    hh = sum(c['households'][0] for c in t)
    return 100.0 * sum(c['hh_retirement_income'][0] for c in t) / hh if hh else 0


_MON = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')


def _checked(f):
    """'checked Dec 3, 2026', or the fact's own later date when it was opened after the first pass."""
    m = re.match(r'(\d{4})-(\d\d)-(\d\d)$', f.get('checked') or '')
    if not m or f['checked'] <= DATE: return CHECKED
    return 'checked %s %d, %s' % (_MON[int(m.group(2)) - 1], int(m.group(3)), m.group(1))


def _src(f):
    return '<a href="%s" rel="noopener" target="_blank">%s</a>, %s' % (e(f['url']), e(f['citation']), _checked(f))


def rows(ab):
    """[(label, text, fact)] for the rules table, in a fixed order; only rows with a verified fact."""
    c = CURATED[ab]; out = []
    for k in ('free_look', 'free_look2', 'rule', 'tax', 'guide', 'help'):
        if k in c:
            label, text, key = c[k]; out.append((label, text, fact(ab, key)))
    if c.get('tax_also'): fact(ab, c['tax_also'])   # the tax row draws on a second verified fact; it must exist too
    if c.get('free_look2_also'): fact(ab, c['free_look2_also'])
    return out


def table(st):
    name, ab, slug, the = st[:4]
    also = CURATED[ab].get('tax_also')
    also2 = CURATED[ab].get('free_look2_also')
    src = lambda l, f: (_src(f) + (('; ' + _src(fact(ab, also))) if also and l == CURATED[ab]['tax'][0] else '')
                        + (('; ' + _src(fact(ab, also2))) if also2 and l == CURATED[ab]['free_look2'][0] else ''))
    body = ''.join('          <tr><th scope="row">%s</th><td>%s</td><td>%s</td></tr>\n' % (e(l), t, src(l, f)) for l, t, f in rows(ab))
    intro = _pick(slug + 't', ['Each row links the law, regulation or agency page it comes from, opened %s. Rules we could not confirm from a primary source are left out.',
                               'We opened every source below %s. If a rule could not be confirmed on a primary source, it is not in the table.',
                               'Sources are the state&rsquo;s own statutes, regulations and agency pages, read %s; anything we could not confirm there is left out.'])
    return (('    <h2 id="rules">%s annuity rules at a glance</h2>\n'
            '    <p>' + intro + '</p>\n'
            '    <div class="table-wrap">\n      <table class="compare hb-rules">\n'
            '        <thead><tr><th>Rule</th><th>What it says</th><th>Source</th></tr></thead>\n        <tbody>\n%s        </tbody>\n      </table>\n    </div>\n'
            ) % (e(the), read_when(ab), body))


def quote_line(ab):
    """One short quoted sentence from a primary source (15 words or fewer), with attribution."""
    c = CURATED[ab]
    for k in ('free_look', 'rule', 'free_look2'):
        if k in c:
            f = fact(ab, c[k][2]); ev = (f.get('evidence') or '').strip()
            if (ev and 6 <= len(ev.split()) <= 15 and '...' not in ev and 'guarant' not in ev.lower()
                    and re.search(r'best interest|days|free[- ]look|refund', ev, re.I)):
                return '    <blockquote class="hb-src-quote">&ldquo;%s&rdquo; <cite>%s</cite></blockquote>\n' % (e(ev.rstrip('.')), _src(f))
    return ''


def _more(ab, section):
    m = CURATED[ab]['more'].get(section)
    if not m: return ''
    text, key = m; f = fact(ab, key)
    return ' %s (<a href="%s" rel="noopener" target="_blank">%s</a>)' % (text, e(f['url']), e(f['citation']))


def _fl_sentence(ab, the):
    c = CURATED[ab]
    if 'free_look' in c:
        label, text, key = c['free_look']
        return ' <strong>%s in %s:</strong> %s' % (label, e(the), text)
    return (' We could not confirm a general free-look day count for %s from a primary source, so read the free-look notice on the contract itself.' % e(the))


def sections(st):
    name, ab, slug, the = st[:4]
    c = CURATED[ab]; k = slug
    tax = c.get('tax')
    tax_s = (' <strong>%s in %s:</strong> %s' % (tax[0], e(the), tax[1])) if tax else (
        ' We did not find a primary source we could cite for how %s taxes annuity income, so ask a tax professional before you decide.' % e(the))
    myga = _var(k, 'myga', [
        'A multi-year guaranteed annuity (MYGA) pays one fixed rate for a set term, such as three, five or seven years. The rate is backed by the claims-paying ability of the issuing insurance company, not FDIC insurance, and early withdrawals above the penalty-free amount can cost a surrender charge.',
        'A MYGA (multi-year guaranteed annuity) is one deposit at one fixed rate for one term. Any guarantee in it depends on the claims-paying ability of the issuing insurance company; it is not a bank deposit, and leaving early can mean a surrender charge.',
        'With a MYGA, short for multi-year guaranteed annuity, the insurer sets one rate for the whole term. That rate depends on the claims-paying ability of the issuing insurance company, interest is tax-deferred, and surrender charges apply to early withdrawals beyond the free amount.',
        'People often compare a MYGA (multi-year guaranteed annuity) with a CD: both lock a rate for a term, but a MYGA is backed by the claims-paying ability of the issuing insurer rather than FDIC insurance, and its interest is tax-deferred.'])
    fia_long = _var(k, 'fia', [
        'A fixed indexed annuity credits interest based on a market index, within a cap, participation rate or spread set by the insurer. You are not invested in the index. In a year the index falls, credited interest is generally zero rather than negative, and the contract protects the amount you put in from index losses, subject to the issuing insurer&rsquo;s claims-paying ability and to surrender charges if you leave early. Optional income riders cost extra and have their own rules.',
        'With a fixed indexed annuity, the insurer credits interest using the movement of an index such as the S&amp;P 500, limited by a cap, participation rate or spread. Your money is not in the market, and an index loss does not reduce what has been credited, subject to the claims-paying ability of the issuing insurer. Surrender periods are often long, and riders add fees.',
        'A fixed indexed annuity (FIA) sits between a fixed annuity and the market. Interest is figured from an index over a set period, then limited by a cap, participation rate or spread. If the index drops, the credit for that period is usually zero and earlier credits are kept, subject to the issuing insurer&rsquo;s claims-paying ability. The tradeoffs are limited upside, surrender charges for early withdrawals, and fees on any rider you add.',
        'Fixed indexed annuities link interest to an index without putting your money in the market. The insurer decides how much of the index movement you get through caps, participation rates or spreads, and those terms can change at renewal. Index losses do not reduce your account value, subject to the claims-paying ability of the issuing insurer, but surrender charges apply if you take out too much too soon.'])
    fia = _var(k, 'fia', [
        'A fixed indexed annuity credits interest based on a market index, within a cap, participation rate or spread; you are not invested in the index, and index losses do not reduce the account, subject to the issuing insurer&rsquo;s claims-paying ability.',
        'With a fixed indexed annuity, interest follows an index such as the S&amp;P 500 up to a cap or participation rate, and a falling index usually means a zero credit rather than a loss, subject to the claims-paying ability of the issuing insurer.',
        'A fixed indexed annuity (FIA) ties interest to an index but keeps your money out of the market; caps and surrender charges are the tradeoff, and protection from index losses depends on the issuing insurer&rsquo;s claims-paying ability.',
        'Fixed indexed annuities link interest to an index without putting your money in the market, subject to the claims-paying ability of the issuing insurer; the insurer sets caps or participation rates and can change them at renewal.'])
    fia += ' Caps, participation rates, surrender periods and riders are explained in our <a href="/blog/what-is-a-fixed-indexed-annuity-fia">fixed indexed annuity guide</a>.'
    if not c['more'].get('fia') and c.get('rule'):
        fia += ' <strong>%s in %s:</strong> %s' % (c['rule'][0], e(the), c['rule'][1])
    del fia_long
    inc = _var(k, 'inc', [
        'A single premium immediate annuity (SPIA) turns a lump sum into payments that start within about a year; a deferred income annuity (DIA) starts them later. Payments depend on the claims-paying ability of the issuing insurer, and the lump sum is usually given up.',
        'Income annuities trade a lump sum for payments: right away with a SPIA, years later with a deferred income annuity (DIA). Lifetime payments depend on the claims-paying ability of the issuing insurer.',
        'A SPIA starts paying soon after one deposit; a deferred income annuity (DIA) is bought now and pays from a later age you pick. The issuing insurer&rsquo;s claims-paying ability stands behind each payment.',
        'If the goal is a set amount each month, look at an income annuity: a SPIA pays within a year, a DIA from a chosen later date, with payments relying on the claims-paying ability of the issuing insurer.'])
    roll = _var(k, 'roll', [
        'A direct rollover or trustee-to-trustee transfer from a 401(k), 403(b), governmental 457(b), TSP or IRA moves the money without withholding, and a 1035 exchange moves one annuity to another without current tax, though a new surrender period may start.',
        'Workplace plans and IRAs usually move into an annuity by direct rollover or trustee-to-trustee transfer; an existing annuity moves by 1035 exchange. A non-governmental 457(b) generally cannot be rolled over.',
        'Most rollovers we help with start in a 401(k), 403(b), governmental 457(b), TSP or IRA and go by direct transfer, so nothing is withheld; owners of an older annuity can use a 1035 exchange instead.'])
    roll += ' The rules and the trap for each account type, with IRS sources, are on our <a href="/retirement-rollover-annuity">rollover page</a>.'
    out = []
    out.append('    <h2 id="myga">Fixed annuities and MYGAs in %s</h2>\n    <p>%s%s%s</p>\n' % (e(the), myga, _fl_sentence(ab, the), _more(ab, 'myga')))
    out.append('    <h2 id="fia">Fixed indexed annuities in %s</h2>\n    <p>%s%s</p>\n' % (e(the), fia, _more(ab, 'fia')))
    out.append('    <h2 id="income">Income annuities (SPIA and DIA) in %s</h2>\n    <p>%s%s</p>\n' % (e(the), inc, tax_s))
    out.append('    <h2 id="rollovers">Rollovers and 1035 exchanges in %s</h2>\n    <p>%s%s</p>\n' % (e(the), roll, _more(ab, 'rollover')))
    return ''.join(out)


def _reg(st):
    """Who to ask in this state: the complaint route or consumer page from the rules table, then our license and pay."""
    name, ab, slug, the, doi, doi_url, cword = st
    c = CURATED[ab]; a = '<a href="%s" rel="noopener" target="_blank">%s</a>' % (doi_url, e(doi))
    if 'help' in c: s = '%s The same office, the %s, can confirm an agent&rsquo;s license. ' % (c['help'][1], a)
    elif 'guide' in c: s = 'The %s regulates annuity sales in %s and publishes a consumer page: %s ' % (a, e(the), c['guide'][1].rstrip('.') + '.')
    else: s = 'The %s regulates insurers and agents in %s and can verify an agent&rsquo;s license. ' % (a, e(the))
    s += _pick(slug + 'r', ['Luay Sadqi (NPN 21370662) holds a %s license. Insurers pay us a commission when a contract is issued; you do not pay us a fee.',
                            'Our agent, Luay Sadqi (NPN 21370662), is licensed in %s. We are paid by commission from the insurer, not by a fee from you.',
                            'Luay Sadqi&rsquo;s license (NPN 21370662) covers %s, and our pay is the insurer&rsquo;s commission; there is no fee to you.']) % e(the)
    return s + ' Life insurance is a separate meeting: see <a href="/%s-life-insurance">life insurance in %s</a>.' % (slug, e(the))


REPLACEMENT_ONLY = ('free_look_replacement', 'replacement_free_look')   # fact keys that cover a replacement only, not every purchase


def qa(st):
    """Three short, state-specific questions (visible only; no FAQ rich result is expected)."""
    name, ab, slug, the, doi, doi_url, cword = st
    c = CURATED[ab]; out = []
    if 'free_look' in c and c['free_look'][2] in REPLACEMENT_ONLY and 'free_look2' not in c:
        # only the replacement rule is verified (Virginia, Delaware): say so, then give that rule (Dec 9 2026 review)
        out.append(('How long is the free-look period for an annuity in %s?' % the,
                    'We could not confirm a general day count for %s from a primary source. The free-look period is printed on the contract, and you can ask the %s. '
                    'For a replacement, there is a verified rule: %s' % (the, doi, re.sub(r'<[^>]+>', '', html.unescape(c['free_look'][1])))))
    elif 'free_look' in c:
        out.append(('How long is the free-look period for an annuity in %s?' % the, re.sub(r'<[^>]+>', '', html.unescape(c['free_look'][1]))
                    + (' ' + re.sub(r'<[^>]+>', '', html.unescape(c['free_look2'][1])) if 'free_look2' in c else '')))
    else:
        out.append(('How long is the free-look period for an annuity in %s?' % the,
                    'We could not confirm a general day count for %s from a primary source. The free-look period is printed on the contract, and you can ask the %s.' % (the, doi)))
    if 'tax' in c:
        out.append(('Does %s tax annuity or retirement income?' % the, re.sub(r'<[^>]+>', '', html.unescape(c['tax'][1])) + ' This is general information, not tax advice.'))
    elif 'rule' in c:
        out.append(('What rule covers annuity sales in %s?' % the, re.sub(r'<[^>]+>', '', html.unescape(c['rule'][1]))))
    top = [re.sub(r'<[^>]+>', '', nm) for v, nm in census(ab)['top65']]
    where = ('Most %s meetings are by phone or video; people in %s, %s and %s book the same Wealth appointment on PlanEnroll as everyone else.' % (the, top[0], top[1], top[2])
             if len(top) == 3 else 'Meetings for %s are by phone or video, booked as a Wealth appointment on PlanEnroll.' % the)
    out.append(('Can I meet with Honorbrook about an annuity if I live in %s?' % the,
                'Yes. ' + where + ' You can also send the short form for a call back. Our office is in Tysons, Virginia; in-person meetings are in Northern Virginia only.'
                if ab != 'VA' else
                'Yes. Book a Wealth appointment on PlanEnroll for a phone or video meeting, or send the short form for a call back. In-person meetings are available in Northern Virginia, at our Tysons office.'))
    return out


def _form(out, st):
    """The finished /annuities quote form (Dec 3 money questions, hot flags), with this page's subject and topic."""
    s = open(os.path.join(out, 'annuities.html'), encoding='utf-8').read()
    a = s.index('<section id="quote"'); b = s.index('</section>', a) + len('</section>')
    blk = s[a:b]
    the = st[3]
    for pat, rep in ((r'(name="_subject" value=")[^"]*(")', r'\g<1>Quote request: Annuities in %s (Honorbrook website)\2' % the),
                     (r'(name="Topic" value=")[^"]*(")', r'\g<1>Annuities (%s)\2' % the),
                     (r'<p class="sub">[^<]*</p>', '<p class="sub">We reply within one business day, by text if you prefer.</p>')):
        blk, k = re.subn(pat, rep, blk, count=1)
        if k != 1: raise SystemExit('annuity_states: form pattern not found: ' + pat)
    for need in ('data-line="annuity"', 'data-hot', 'name="Where the money is now"', '<h3>%s</h3>' % af.CALLBACK_TXT):
        if need not in blk: raise SystemExit('annuity_states: annuity form is missing ' + need)
    return blk


def _links(out, st):
    name, ab, slug, the = st[:4]
    have = lambda p: os.path.exists(os.path.join(out, p.lstrip('/') + '.html'))
    local = [('/%s-life-insurance' % slug, 'Life insurance in %s' % the), ('/%s-aca-health-insurance' % slug, 'Health insurance under 65 in %s' % the),
             ('/%s-medicare-insurance' % slug, 'Medicare in %s' % the)]
    if ab != 'FL': local.append(('/%s-counties' % slug, 'Help by %s in %s' % ('county and city' if ab == 'VA' else 'parish' if ab == 'LA' else 'county', the)))
    local = [(u, t) for u, t in local if have(u)]
    core = [('/annuities', 'How annuities work'), ('/retirement-rollover-annuity', 'Rolling retirement money into an annuity, account by account'),
            ('/single-premium-annuities', 'Single premium annuities: MYGA and SPIA'), ('/retirement-calculator', 'Retirement calculator')]
    i = zlib.crc32(slug.encode('utf-8')) % len(POSTS_ROTATE)
    posts = POSTS + [POSTS_ROTATE[i], POSTS_ROTATE[(i + 5) % len(POSTS_ROTATE)]]
    posts = [('/blog/' + p, t) for p, t in posts]
    for u, t in core + posts:
        if not have(u): raise SystemExit('annuity_states: link target missing: ' + u)
    li = lambda xs: ''.join('      <li><a href="%s">%s</a></li>\n' % (u, e(t)) for u, t in xs)
    return ('    <h2 id="more">More for %s</h2>\n    <ul>\n%s    </ul>\n    <h2>Annuity guides</h2>\n    <ul>\n%s    </ul>\n' % (e(the), li(local), li(core + posts)))


def _ld(st, title, desc):
    name, ab, slug, the = st[:4]
    page = SITE_URL + url(slug)
    area = {"@type": "AdministrativeArea" if ab == 'DC' else "State", "name": name}
    return [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "Annuities", "item": SITE_URL + "/annuities"},
            {"@type": "ListItem", "position": 3, "name": name, "item": page}]},
        {"@context": "https://schema.org", "@type": "Service", "@id": page + "#service", "name": "Annuity guidance in %s" % name, "serviceType": "Annuity guidance",
         "areaServed": area, "provider": {"@id": ORG}, "url": page,
         "description": "Independent insurance agency licensed in %s. Fixed, fixed indexed, MYGA and income annuities and retirement rollovers, by phone or video." % the,
         "availableChannel": {"@type": "ServiceChannel", "servicePhone": {"@type": "ContactPoint", "telephone": "+1-301-615-8289"}, "serviceUrl": af.WEALTH}},
        {"@context": "https://schema.org", "@type": "Article", "@id": page + "#article", "headline": html.unescape(title), "description": desc, "url": page,
         "mainEntityOfPage": page, "inLanguage": "en-US", "datePublished": DATE, "dateModified": updated(ab),
         "author": {"@id": PERSON}, "reviewedBy": {"@id": PERSON}, "publisher": {"@id": ORG}, "about": {"@id": page + "#service"}},
    ]


def title_for(the):
    t = 'Annuities in %s: Fixed, Indexed &amp; Income Options' % the
    if len(html.unescape(t)) > 60: raise SystemExit('annuity_states: title too long: ' + t)
    return t


def page(shell, out, st):
    name, ab, slug, the, doi, doi_url, cword = st
    res = 'DC residents' if ab == 'DC' else '%s residents' % the
    title = title_for(the)
    desc = 'Fixed, fixed indexed, MYGA and income annuities in %s, plus 401(k), IRA and TSP rollovers. Licensed agent, by phone or video.' % the
    if len(desc) > 160: raise SystemExit('annuity_states: description too long for ' + the)
    life_url = '/%s-life-insurance' % slug
    # ---- head: the life page's head with this page's title, description, canonical and schema
    h_end = shell.index('</head>')
    head = shell[:h_end]
    head = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', '', head, flags=re.S)
    head = re.sub(r'<title>.*?</title>', lambda m: '<title>%s</title>' % title, head, count=1, flags=re.S)
    for attr in ('name="description"', 'property="og:description"', 'name="twitter:description"'):
        head = re.sub(r'(<meta %s content=")[^"]*' % attr, lambda m: m.group(1) + e(desc), head)
    for attr in ('property="og:title"', 'name="twitter:title"'):
        head = re.sub(r'(<meta %s content=")[^"]*' % attr, lambda m: m.group(1) + title, head)
    if head.count(life_url[1:]) < 2: raise SystemExit('annuity_states: canonical/og url not found in the %s shell' % life_url)
    head = head.replace(SITE_URL + life_url, SITE_URL + url(slug))
    head += ''.join('<script type="application/ld+json">\n%s\n</script>\n' % json.dumps(x, indent=2, ensure_ascii=False) for x in _ld(st, title, desc))
    head += af.WEALTH_CSS + ('<style>.hb-rules th[scope=row]{text-align:left;white-space:normal}.hb-rules td{vertical-align:top}'
                             '.hb-src-quote{margin:18px 0;padding:10px 16px;border-left:3px solid currentColor;opacity:.92}.hb-src-quote cite{display:block;font-size:14px;margin-top:6px;font-style:normal}'
                             '.byline{font-size:14px;letter-spacing:.3px;margin:4px 0 22px;opacity:.85}'
                             '@media(max-width:640px){.hb-rules thead{display:none}.hb-rules,.hb-rules tbody,.hb-rules tr,.hb-rules th,.hb-rules td{display:block;width:auto;box-sizing:border-box}'
                             '.hb-rules tr{padding:12px 14px;border-bottom:1px solid var(--line)}.hb-rules th[scope=row],.hb-rules td{border:0!important;padding:3px 0!important}'
                             '.hb-rules th[scope=row]{font-weight:700}.hb-rules td:last-child{font-size:14px;opacity:.85}}</style>\n')
    # ---- body: header from the shell, then this page's content, then the band, footer, bottom bar and scripts from the shell
    b0 = shell.index('</head>'); hero = shell.index('<section class="page-hero"')
    top = shell[b0:hero]
    top = re.sub(r'<body([^>]*?)\s*data-line="[^"]*"', r'<body\1 data-line="annuity"', top, count=1)
    if 'data-line="annuity"' not in top: raise SystemExit('annuity_states: body tag not found in shell')
    top, k = re.subn(r'<div class="aep-banner sans">.*?</div>',
                     lambda m: ('<div class="aep-banner sans"><strong>Annuity questions?</strong> Call <a href="tel:+13016158289">(301) 615-8289</a> '
                                'or text <a href="sms:+15713540146">(571) 354-0146</a>.</div>'), top, count=1, flags=re.S)
    band = shell.index('<div class="band">'); band_end = shell.index('</div>\n</div>', band) + len('</div>\n</div>')
    band_html = shell[band:band_end]
    band_html = band_html.replace(af.BAND_FREE, '<p>No obligation · No pressure</p>')
    band_html = re.sub(r'<h2>[^<]*</h2>', '<h2>Talk through your retirement money with a licensed agent.</h2>', band_html, count=1)
    band_html = re.sub(r'<div class="band-book sans">.*?</div>', lambda m: '<div class="band-book sans">%s</div>' % af.wealth_btn('closing band', cls=''), band_html, count=1, flags=re.S)
    band_html = band_html.replace('<a class="" ', '<a ')
    foot = shell.index('<footer'); tail = shell[foot:]
    # the text between the reviews block and the footer opens nothing of its own; keep it so the markup stays balanced
    rv = shell.find('</section>', shell.find('<section class="reviews-block"', band_end)) if '<section class="reviews-block"' in shell[band_end:foot] else -1
    between = shell[rv + len('</section>'):foot] if rv > 0 else shell[band_end:foot]
    tail = tail.replace(af.STICKY_QT, '<a class="bk" href="%s" target="_blank" rel="noopener" data-hb-wealth="bottom bar">Book Wealth</a>' % af.WEALTH, 1)
    top = af.wealth_header(top, url(slug))
    c = CURATED[ab]
    opts = [c[x] for x in ('free_look', 'rule', 'tax') if x in c]
    first = min(opts, key=lambda r: len(r[1])) if opts else None
    lead = ('<strong>%s in %s:</strong> %s ' % (first[0], e(the), first[1])) if first else ''
    lead += _pick(slug + 'l', [
        'Honorbrook Insurance, an independent agency licensed in %(the)s, compares fixed, fixed indexed, MYGA and income annuities and helps move 401(k), 403(b), 457(b), TSP and IRA money, by phone or video with licensed agent Luay Sadqi (NPN 21370662).',
        'We are an independent agency licensed in %(the)s: licensed agent Luay Sadqi (NPN 21370662) compares fixed, fixed indexed, MYGA and income annuities with you by phone or video, including rollovers from a 401(k), 403(b), 457(b), TSP or IRA.',
        'Licensed agent Luay Sadqi (NPN 21370662) of Honorbrook Insurance, an independent agency, works with %(res)s by phone or video on fixed, fixed indexed, MYGA and income annuities and on 401(k), 403(b), 457(b), TSP and IRA rollovers.']) % dict(the=e(the), res=e(res))
    hero_html = '''<section class="page-hero" id="maincontent" role="main">
  <div class="wrap">
    <div class="breadcrumb"><a href="/">Home</a> &rsaquo; <a href="/annuities">Annuities</a> &rsaquo; %(name)s</div>
    <h1>Annuities in <em>%(the)s</em>: fixed, indexed and income options</h1>
    <p class="lead">%(lead)s</p>
    <p class="byline sans">Written and reviewed by Luay Sadqi, licensed insurance agent (NPN 21370662). Updated %(date)s.</p>
    <div class="hero-ctas sans">
      %(btn)s
      <a class="btn-ghost" href="tel:+13016158289">Call (301) 615-8289</a>
    </div>
    <p class="hb-wealth-note sans">%(note)s</p>
    <p class="hb-hero-alt sans"><a href="sms:+15713540146">Text (571) 354-0146</a><span aria-hidden="true"> &middot; </span><a href="#quote">%(cb)s</a></p>
  </div>
</section>
''' % dict(name=e(name), the=e(the), lead=lead, date=_long(updated(ab)), btn=af.wealth_btn('hero'), note=af.WEALTH_NOTE, cb=af.CALLBACK_TXT)
    intro = _var(slug, 'intro', [
        'An annuity is a contract with an insurance company. You pay a lump sum or a series of payments, and the insurer pays interest, income or both on the terms written in the contract. We work with fixed and fixed indexed annuities only; we do not sell variable annuities, which require a securities license.',
        'An annuity is an insurance contract built for retirement money: you give an insurer a deposit, and the contract sets how it earns interest and how it can pay you back, including as income for life. We help with fixed and fixed indexed annuities, not variable annuities, which require a securities license.',
        'Think of an annuity as a contract that turns savings into interest, income or both, on terms an insurance company writes down in advance. Our work is with fixed and fixed indexed annuities; variable annuities need a securities license, which we do not hold.',
        'An annuity is bought from a life insurance company, with one deposit or over time, and pays back through interest, withdrawals or a stream of income. Honorbrook helps with fixed and fixed indexed contracts only, not variable annuities, because those require a securities license.'])
    helps = _var(slug, 'help', [
        'Book a Wealth appointment, or send the short form and we call you. We ask where the money is now, when you may need it and what income you already have, then compare contracts from the insurers we are appointed with in %(the)s. If an annuity does not fit, we say so.',
        'A first meeting covers three things: where the money sits today, when you might need it, and what other income you have. From there we compare fixed, fixed indexed and income annuities from insurers we are appointed with in %(the)s, including surrender terms and fees, and we tell you plainly if none of them fits.',
        'Start with a Wealth appointment or a call back. We look at the account you are thinking of using and your timeline, compare what the insurers we are appointed with in %(the)s offer, and walk through surrender charges and fees before anything is signed. Sometimes the answer is that an annuity is not the right move.']) % dict(the=e(the))
    cp = census_para(st)
    art = '''<article class="article">
  <div class="wrap prose">
    <h2>Annuities for %(res)s</h2>
    <p>%(intro)s Annuities are not bank deposits and are not FDIC insured. Any guarantee in one is backed by the claims-paying ability of the issuing insurance company.</p>
%(cp)s
%(table)s%(quote)s    %(wb2)s

%(sections)s
    <h2>How we help when you live in %(the)s</h2>
    <p>%(helps)s</p>
    <p>%(reg)s</p>

%(links)s
    <h2 id="book">Ready to talk it through?</h2>
    %(wb3)s

    <p style="font-size:15.5px;color:var(--muted)"><em>Sources checked %(date)s, linked above. This page is general information, not tax, legal or investment advice. Product availability and features vary by insurer and state.</em></p>
  </div>
</article>
''' % dict(res=e(res), intro=intro, cp=('    <p>%s</p>\n' % cp) if cp else '', table=table(st), quote=quote_line(ab), wb2=af.wealth_block('after rules table', form=''),
           sections=sections(st), helps=helps, reg=_reg(st), the=e(the), doi=e(doi), doi_url=doi_url, life=life_url, links=_links(out, st), wb3=af.wealth_block('end of page', note=af.WEALTH_NOTE_FULL), date=read_when(ab, ''))
    faq = ('<section class="faq">\n  <div class="wrap" style="max-width:880px">\n    <div class="kicker">Common questions</div>\n'
           '    <h2 class="section-title" style="font-size:30px;margin-bottom:24px">Annuities in %s: questions</h2>\n' % e(the)
           + ''.join('    <details><summary>%s</summary><div class="a">%s</div></details>\n' % (e(q), e(a)) for q, a in qa(st)) + '  </div>\n</section>\n')
    return head + top + hero_html + '\n' + art + '\n' + _form(out, st) + '\n\n' + faq + '\n\n' + band_html + '\n' + between + tail


def _hub(out):
    """'Annuities by state' on /annuities: before the closing of its text column."""
    p = os.path.join(out, 'annuities.html'); s = open(p, encoding='utf-8').read()
    if 'id="by-state"' in s: return 0
    blk = ('    <h2 id="by-state">Annuities by state</h2>\n    <p>Honorbrook is licensed in 16 states and Washington, DC. Each state page lists that state&rsquo;s free-look, '
           'best interest and tax rules we could confirm from primary sources, with links.</p>\n'
           '    <style>.hb-state-grid{list-style:none;padding:0;margin:14px 0 26px;display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px 18px}'
           '.hb-state-grid li{margin:0}.hb-state-grid a{display:block;padding:6px 0}</style>\n    <ul class="hb-state-grid sans">\n'
           + ''.join('      <li><a href="%s">%s</a></li>\n' % (url(st[2]), e(st[3])) for st in sorted(life.STATES, key=lambda x: x[3].replace('the ', ''))) + '    </ul>\n')
    # placed right after "What is an annuity?", before the video (Dec 3 review: the list was hard to find)
    t, k = re.subn(r'(\n[ \t]*<h2>Watch:)', lambda m: '\n' + blk + m.group(1), s, count=1)
    if not k: raise SystemExit('annuity_states: /annuities: "Watch:" heading not found')
    t = t.replace('NPN 21370662 · Updated June 2026', 'NPN 21370662 · Updated %s' % DATE_TEXT, 1)
    open(p, 'w', encoding='utf-8').write(t)
    return 1


def _life_links(out):
    """Each state life page links to its annuity page, after the regulator paragraph."""
    n = 0
    for st in life.STATES:
        p = os.path.join(out, '%s-life-insurance.html' % st[2])
        s = open(p, encoding='utf-8').read()
        if url(st[2]) in s: continue
        line = ('    <p>Planning retirement income as well? See <a href="%s">annuities in %s</a>: fixed, indexed and income options, rollovers, and the state&rsquo;s annuity rules.</p>\n'
                % (url(st[2]), e(st[3])))
        t, k = re.subn(r'(<h2>Who regulates life insurance in [^<]*</h2>\s*<p>.*?</p>\n)', lambda m: m.group(1) + line, s, count=1, flags=re.S)
        if not k: raise SystemExit('annuity_states: %s: regulator paragraph not found' % os.path.basename(p))
        open(p, 'w', encoding='utf-8').write(t); n += 1
    return n


def _sitemap(out):
    p = os.path.join(out, 'sitemap.xml'); s = open(p, encoding='utf-8').read()
    add = ''.join('  <url><loc>%s%s</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>\n' % (SITE_URL, url(st[2]), DATE)
                  for st in life.STATES if '<loc>%s%s</loc>' % (SITE_URL, url(st[2])) not in s)
    if add: open(p, 'w', encoding='utf-8').write(s.replace('</urlset>', add + '</urlset>', 1))
    return add.count('<url>')


def write_pages(out):
    """Write the 17 state annuity pages, the hub list on /annuities, the life-page links and the sitemap entries."""
    n = 0
    for st in life.STATES:
        shell = open(os.path.join(out, '%s-life-insurance.html' % st[2]), encoding='utf-8').read()
        s = page(shell, out, _st(st))
        low = re.sub(r'<[^>]+>', ' ', s).lower()
        for bad in ('guaranty', 'free plan', '$0 ', 'risk-free', 'no risk', 'act now', 'top-rated', '#1 ', 'guaranteed income', 'guaranteed return', 'guaranteed growth'):
            if bad in low: raise SystemExit('annuity_states: %s: banned wording "%s"' % (st[2], bad))
        if s.count('<details>') != s.count('</details>'): raise SystemExit('annuity_states: unbalanced details on ' + st[2])
        open(os.path.join(out, url(st[2])[1:] + '.html'), 'w', encoding='utf-8').write(s); n += 1
    return {'state annuity pages': n, 'hub': _hub(out), 'life page links': _life_links(out), 'sitemap urls': _sitemap(out)}
