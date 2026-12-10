# -*- coding: utf-8 -*-
"""Dependency-free Korean pronunciation respelling for common sound changes.

This is a practical learner-facing approximation, not a complete replacement
for a pronunciation dictionary or morphology-aware Korean G2P system.
"""

import re
import unicodedata

ONSETS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
CODAS = ("", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ",
         "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ",
         "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ")
CODA_INDEX = {value: index for index, value in enumerate(CODAS)}
BASE = 0xAC00


def _split(char):
    code = ord(char) - BASE
    if not 0 <= code < 11172:
        return None
    return [ONSETS[code // 588], VOWELS[(code % 588) // 28], CODAS[code % 28]]


def _compose(parts):
    onset, vowel, coda = parts
    return chr(BASE + ONSETS.index(onset) * 588 +
               VOWELS.index(vowel) * 28 + CODA_INDEX[coda])


def _pronounce_word(word):
    # Each slot contains one syllable's onset, vowel and coda.
    syllables = [_split(char) for char in word]
    if any(item is None for item in syllables):
        return word

    aspirate = {"ㄱ": "ㅋ", "ㄷ": "ㅌ", "ㅂ": "ㅍ", "ㅈ": "ㅊ"}

    # Aspiration by ㅎ. Keep this before neutralization and liaison.
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if left[2] == "ㅎ" and right[0] in aspirate:
            right[0], left[2] = aspirate[right[0]], ""
        elif left[2] in aspirate and right[0] == "ㅎ":
            left[2], right[0] = "", aspirate[left[2]]
        elif left[2] == "ㄶ" and right[0] in aspirate:
            right[0], left[2] = aspirate[right[0]], "ㄴ"
        elif left[2] == "ㅀ" and right[0] in aspirate:
            right[0], left[2] = aspirate[right[0]], "ㄹ"

    # Liaison before a vowel-initial syllable. For clusters, retain the
    # first consonant in the coda and move the second consonant.
    cluster_liaison = {
        "ㄳ": ("ㄱ", "ㅅ"), "ㄵ": ("ㄴ", "ㅈ"), "ㄶ": ("ㄴ", "ㅎ"),
        "ㄺ": ("ㄹ", "ㄱ"), "ㄻ": ("ㄹ", "ㅁ"), "ㄼ": ("ㄹ", "ㅂ"),
        "ㄽ": ("ㄹ", "ㅅ"), "ㄾ": ("ㄹ", "ㅌ"), "ㄿ": ("ㄹ", "ㅍ"),
        "ㅀ": ("ㄹ", "ㅎ"), "ㅄ": ("ㅂ", "ㅅ"),
    }
    simple_liaison = set("ㄱㄲㄴㄷㄹㅁㅂㅅㅆㅈㅊㅋㅌㅍ")
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if right[0] != "ㅇ" or not left[2]:
            continue
        if left[2] in cluster_liaison:
            keep, move = cluster_liaison[left[2]]
            left[2], right[0] = keep, move
        elif left[2] in simple_liaison:
            left[2], right[0] = "", left[2]
        elif left[2] == "ㅎ":
            left[2] = ""
        elif left[2] == "ㄶ":
            left[2], right[0] = "ㄴ", "ㅇ"
        elif left[2] == "ㅀ":
            left[2], right[0] = "ㄹ", "ㅇ"

    # Neutralize codas when followed by a consonant (or at word end).
    neutral = {
        "ㄲ": "ㄱ", "ㅋ": "ㄱ", "ㄳ": "ㄱ", "ㄺ": "ㄱ",
        "ㅅ": "ㄷ", "ㅆ": "ㄷ", "ㅈ": "ㄷ", "ㅊ": "ㄷ", "ㅌ": "ㄷ",
        "ㅎ": "ㄷ", "ㄵ": "ㄴ", "ㄶ": "ㄴ", "ㄼ": "ㄹ", "ㄽ": "ㄹ",
        "ㄾ": "ㄹ", "ㅀ": "ㄹ", "ㅍ": "ㅂ", "ㄿ": "ㅂ", "ㅄ": "ㅂ",
    }
    for i, syllable in enumerate(syllables):
        if syllable[2] and (i == len(syllables) - 1 or syllables[i + 1][0] != "ㅇ"):
            syllable[2] = neutral.get(syllable[2], syllable[2])

    # Nasalization before ㄴ/ㅁ and liquid assimilation.
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if right[0] in ("ㄴ", "ㅁ"):
            left[2] = {"ㄱ": "ㅇ", "ㄷ": "ㄴ", "ㅂ": "ㅁ"}.get(left[2], left[2])
        if left[2] == "ㄴ" and right[0] == "ㄹ":
            left[2] = "ㄹ"
        elif left[2] == "ㄹ" and right[0] == "ㄴ":
            right[0] = "ㄹ"

    # Palatalization after alveolar codas before 이.
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if right[0] == "ㅇ" and right[1] == "ㅣ":
            if left[2] == "ㄷ":
                left[2], right[0] = "", "ㅈ"
            elif left[2] == "ㅌ":
                left[2], right[0] = "", "ㅊ"

    # Tensification following plain obstruent codas.
    tense = {"ㄱ": "ㄲ", "ㄷ": "ㄸ", "ㅂ": "ㅃ", "ㅅ": "ㅆ", "ㅈ": "ㅉ"}
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if left[2] in ("ㄱ", "ㄷ", "ㅂ") and right[0] in tense:
            right[0] = tense[right[0]]

    return "".join(_compose(item) for item in syllables)


def korean_pronunciation(text):
    """Return a Hangul respelling while preserving punctuation and spacing."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFC", text)
    return re.sub(r"[가-힣]+", lambda match: _pronounce_word(match.group(0)), normalized)
