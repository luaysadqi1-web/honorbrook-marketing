#!/usr/bin/env python3
"""Free local neural voice (Kokoro-82M, Apache 2.0) for the video studio. Runs inside the private venv at ~/.cache/honorbrook-tts.

  ~/.cache/honorbrook-tts/venv/bin/python scripts/kokoro_say.py jobs.json
  ~/.cache/honorbrook-tts/venv/bin/python scripts/kokoro_say.py --phonemes "Text to check"

jobs.json = [{"text": "...", "voice": "af_heart", "speed": 1.0, "out": "/path/line.wav"}, ...]; writes 24 kHz mono 16-bit WAVs.
Voices graded by the model author: af_heart A, af_bella A-, af_nicole B-; best male voices (am_michael, am_fenrir, am_puck) are C+.

Pronunciation (Dec 1 2026, owner: "the pronunciation is horrible"): the words are now turned into sounds with the misaki
dictionary (the one Kokoro was trained with) instead of espeak's letter-by-letter guessing. Words the dictionary does not
know are fixed in LEXICON below (Kokoro phoneme spelling). Set KOKORO_G2P=espeak to get the old behaviour.
"""
import json, os, re, sys, wave
import numpy as np

HOME = os.path.expanduser('~/.cache/honorbrook-tts/dl')

# word (any case) -> Kokoro phonemes. Add a word here when the voice says it wrong.
LEXICON = {
    'honorbrook': 'ˈɑnəɹbɹˌʊk',      # ON-er-brook
    'luay': 'lˌuˈI', 'sadqi': 'sˈɑdki',   # the owner's name: loo-EYE SAHD-kee (owner, Dec 2 2026: "Luay Saad-key")
    'tysons': 'tˈIsənz',             # TIE-sunz
    'medigap': 'mˈɛdɪɡˌæp',          # MED-ih-gap
    'valife': 'vˌiˌA lˈIf',          # V-A-Life
    'gov': 'ɡˈʌv',                   # guv (as in dot gov)
    'planenroll': 'plˈæn ɪnɹˈOl',
    'iul': 'ˌIjˌuˈɛl', 'fia': 'ˌɛfˌIˈA', 'vgli': 'vˌiʤˌiˌɛlˈI', 'sgli': 'ˌɛsʤˌiˌɛlˈI', 'pmi': 'pˌiˌɛmˈI', 'fha': 'ˌɛfˌAʧˈA',
    'va': 'vˌiˈA', 'dc': 'dˌisˈi', 'naic': 'ˌɛnˌAˌIsˈi', 'fdic': 'ˌɛfdˌiˌIsˈi', 'fsgli': 'ˌɛfˌɛsʤˌiˌɛlˈI',
    'copay': 'kˈOpˌA', 'copays': 'kˈOpˌAz', 'coinsurance': 'kˌOɪnʃˈʊɹəns',   # not 'KOP-ay' / 'COIN-surance'
    'ltc': 'ˌɛltˌisˈi', 'aca': 'ˌAsˌiˈA', 'hsa': 'ˌAʧˌɛsˈA', 'npn': 'ˌɛnpˌiˈɛn',
}
# Letter names written apart ("V A", "V G L I", "D C", "N. P. N.") are joined into one acronym so each letter is said
# as a letter ("vee ay"), never as a word ("vee uh").
_SPELLED = re.compile(r'\b[A-Z]\.?(?: [A-Z]\.?)+(?![A-Za-z])')


def _join(m):
    w = m.group(0); letters = re.sub(r'[^A-Z]', '', w)
    return letters + ('.' if w.endswith('.') and not w[:-1].endswith('.') and '.' not in w[:-1] else '')


# hyphenated terms the dictionary stresses wrongly: (pattern, phonemes)
PHRASES = [(re.compile(r'\bin-force\b', re.I), 'ˈɪnfˌɔɹs')]      # IN-force (it was said like the word 'enforce')
_G = None


def phonemes(text):
    """Text -> Kokoro phoneme string (misaki dictionary, espeak only for unknown words, LEXICON on top)."""
    global _G
    if _G is None:
        from misaki import en, espeak
        _G = en.G2P(trf=False, british=False, fallback=espeak.EspeakFallback(british=False))
    t = text
    t = _SPELLED.sub(_join, t)
    for pat, ph in PHRASES: t = pat.sub(lambda m: '[%s](/%s/)' % (m.group(0), ph), t)
    def lex(m):
        w = m.group(0); p = LEXICON.get(w.lower())
        if p: return '[%s](/%s/)' % (w, p)
        if w.lower().endswith("'s") and LEXICON.get(w.lower()[:-2]): return '[%s](/%sz/)' % (w, LEXICON[w.lower()[:-2]])
        return w
    t = re.sub(r"(?<![\[/A-Za-z])[A-Za-z]+(?:'s)?(?![A-Za-z\]]|\]\()", lex, t)
    ps, _ = _G(t)
    return re.sub(r'\s+', ' ', ps).strip()


def main(a):
    if a and a[0] == '--phonemes':
        for s in a[1:]: print(phonemes(s))
        return
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(HOME, 'kokoro-v1.0.onnx'), os.path.join(HOME, 'voices-v1.0.bin'))
    old = os.environ.get('KOKORO_G2P') == 'espeak'
    for job in json.load(open(a[0])):
        voice = job.get('voice', 'af_heart')
        if '+' in voice:   # blend, e.g. "af_heart+af_bella"
            names = voice.split('+'); style = sum(k.get_voice_style(n) for n in names) / len(names)
        else:
            style = voice
        if old: samples, sr = k.create(job['text'], voice=style, speed=float(job.get('speed', 1.0)), lang='en-us')
        else: samples, sr = k.create(phonemes(job['text']), voice=style, speed=float(job.get('speed', 1.0)), is_phonemes=True)
        pcm = (np.clip(samples, -1, 1) * 32767).astype('<i2')
        with wave.open(job['out'], 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
        print(job['out'], round(len(samples) / sr, 2), 's')


if __name__ == '__main__': main(sys.argv[1:])
