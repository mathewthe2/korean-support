# -*- coding: utf-8 -*-
"""Small, dependency-free Korean pronunciation respeller.

This implements common standard Korean sound changes. It intentionally does
not attempt morphology-dependent or lexical exceptions; use a dictionary
pronunciation for those cases when one is available.
"""

import re
import unicodedata

# Hangul syllables are decomposed into choseong, jungseong and jongseong.
_ONSETS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
_VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
_CODAS = ("", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ",
          "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ",
          "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ")
_CODA_INDEX = {value: index for index, value in enumerate(_CODAS)}
_BASE = 0xAC00


def _split_syllable(char):
    code = ord(char) - _BASE
    if not 0 <= code < 11172:
        return None
    onset = code // 588
    vowel = (code % 588) // 28
    coda = code % 28
    return [_ONSETS[onset], _VOWELS[vowel], _CODAS[coda]]


def _compose(parts):
    onset, vowel, coda = parts
    try:
        code = _BASE + _ONSETS.index(onset) * 588 + _VOWELS.index(vowel) * 28 + _CODA_INDEX[coda]
    except (ValueError, KeyError):
        return ""
    return chr(code)


def _decompose(text):
    result = []
    for char in unicodedata.normalize("NFC", text):
        parts = _split_syllable(char)
        if parts is None:
            result.append(char)
        else:
            result.append(parts)
    return result


def _apply_pairs(parts, pairs):
    for left, right in pairs:
        for i in range(len(parts) - 1):
            if isinstance(parts[i], list) and isinstance(parts[i + 1], list):
                if parts[i][2] == left and parts[i + 1][0] == right:
                    parts[i][2] = ""
                    parts[i + 1][0] = left
    return parts


def _phonologize_word(word):
    parts = _decompose(word)
    syllables = [p for p in parts if isinstance(p, list)]
    if len(syllables) < 2:
        return word

    # ㅎ + plain consonant -> aspirated consonant; plain consonant + ㅎ.
    aspirate = {"ㄱ": "ㅋ", "ㄷ": "ㅌ", "ㅂ": "ㅍ", "ㅈ": "ㅊ"}
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if left[2] == "ㅎ" and right[0] in aspirate:
            right[0], left[2] = aspirate[right[0]], ""
        elif left[2] in ("ㄱ", "ㄷ", "ㅂ", "ㅈ") and right[0] == "ㅎ":
            left[2], right[0] = "", aspirate[left[2]]

    # ㅎ deletion before vowel; ㄶ/ㅀ retain their nasal/liquid coda.
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if right[0] == "ㅇ":
            if left[2] == "ㅎ":
                left[2] = ""
            elif left[2] == "ㄶ":
                left[2], right[0] = "ㄴ", "ㅇ"
            elif left[2] == "ㅀ":
                left[2], right[0] = "ㄹ", "ㅇ"

    # Liaison for single final consonants before a vowel-initial syllable.
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if right[0] == "ㅇ" and left[2] in (
            "ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄹ", "ㅁ", "ㅂ", "ㅅ", "ㅆ",
            "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ"
        ):
            right[0], left[2] = left[2], ""

    # Final consonant neutralization before another consonant or word end.
    neutral = {
        "ㄲ": "ㄱ", "ㅋ": "ㄱ", "ㄳ": "ㄱ", "ㄺ": "ㄱ",
        "ㅅ": "ㄷ", "ㅆ": "ㄷ", "ㅈ": "ㄷ", "ㅊ": "ㄷ", "ㅌ": "ㄷ",
        "ㅎ": "ㄷ", "ㄵ": "ㄴ", "ㄶ": "ㄴ", "ㄼ": "ㄹ", "ㄽ": "ㄹ",
        "ㄾ": "ㄹ", "ㅀ": "ㄹ", "ㅍ": "ㅂ", "ㄿ": "ㅂ", "ㅄ": "ㅂ",
    }
    for i, syllable in enumerate(syllables):
        if syllable[2] in neutral and (
            i == len(syllables) - 1 or syllables[i + 1][0] != "ㅇ"
        ):
            syllable[2] = neutral[syllable[2]]

    # Nasal assimilation: ㄱ/ㄷ/ㅂ + ㄴ/ㅁ.
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if right[0] in ("ㄴ", "ㅁ"):
            left[2] = {"ㄱ": "ㅇ", "ㄷ": "ㄴ", "ㅂ": "ㅁ"}.get(left[2], left[2])

    # Liquid assimilation (ㄴㄹ / ㄹㄴ -> ㄹㄹ).
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if left[2] == "ㄴ" and right[0] == "ㄹ":
            left[2] = "ㄹ"
        if left[2] == "ㄹ" and right[0] == "ㄴ":
            right[0] = "ㄹ"

    # Palatalization: ㄷ/ㅌ before 이 or 히-derived 이.
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        if right[0] == "ㅇ" and right[1] == "ㅣ":
            if left[2] == "ㄷ":
                left[2], right[0] = "", "ㅈ"
            elif left[2] == "ㅌ":
                left[2], right[0] = "", "ㅊ"

    # Tensification after obstruent codas.
    for i in range(len(syllables) - 1):
        left, right = syllables[i], syllables[i + 1]
        tense = {"ㄱ": "ㄲ", "ㄷ": "ㄸ", "ㅂ": "ㅃ", "ㅅ": "ㅆ", "ㅈ": "ㅉ"}
        if left[2] in ("ㄱ", "ㄷ", "ㅂ") and right[0] in tense:
            right[0] = tense[right[0]]

    output = []
    syllable_iter = iter(syllables)
    for item in parts:
        if isinstance(item, list):
            output.append(_compose(next(syllable_iter)))
        else:
            output.append(item)
    return "".join(output)


def korean_pronunciation(text):
    """Return a Hangul respelling of common standard spoken pronunciation.

    HTML should be stripped by the caller. Whitespace and punctuation are
    preserved. The function is deterministic and performs no network access.
    """
    if not text:
        return ""
    # Process Hangul runs independently; keep spacing and punctuation intact.
    return re.sub(
        r"[가-힣]+",
        lambda match: _phonologize_word(match.group(0)),
        unicodedata.normalize("NFC", text),
    )
