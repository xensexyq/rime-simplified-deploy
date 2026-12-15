"""Bounded supplemental codes. Rime Ice still handles ordinary pinyin."""
from itertools import product


def chinese_codes(reading):
    syllables = reading.split()
    full = ''.join(syllables)
    yield full
    if len(syllables) < 3:
        return
    # One common initial or final confusion per full spelling. Do not
    # broaden the main speller, which would change unrelated single words.
    for i, syllable in enumerate(syllables):
        before, after = ''.join(syllables[:i]), ''.join(syllables[i+1:])
        if syllable.startswith(('z', 'c', 's')):
            rest = syllable[1:]
            other = rest[1:] if rest.startswith('h') else 'h' + rest
            yield before + syllable[0] + other + after
        if syllable.endswith(('an', 'en', 'in')):
            yield before + syllable + 'g' + after
        elif syllable.endswith(('ang', 'eng', 'ing')):
            yield before + syllable[:-1] + after
    # Bound expansion even for user-added verse longer than seven characters.
    initials = [s[0] for s in syllables]
    if len(syllables) <= 7:
        for parts in product(*zip(initials, syllables)):
            yield ''.join(parts)
    else:
        for i in range(len(syllables)):
            yield ''.join(syllables[:i] + initials[i:])
    # Accept two complete syllables, then any longer literal prefix.
    for n in range(max(5, len(syllables[0] + syllables[1])), len(full)):
        yield full[:n]
    if len(syllables) >= 5:
        for n in range(4, len(syllables)):
            yield ''.join(initials[:n])


def english_shortcuts(entries):
    """One suggestion per code, exact spellings before prefixes before typos."""
    result = {code: text for text, code in entries}
    for text, code in entries:
        for n in range(4, len(code)):
            result.setdefault(code[:n], text)
    for text, code in entries:
        if len(code) < 6:
            continue
        for i in range(len(code)):
            result.setdefault(code[:i] + code[i+1:], text)
            if i:
                result.setdefault(code[:i-1] + code[i] + code[i-1] + code[i+1:], text)
    return result
