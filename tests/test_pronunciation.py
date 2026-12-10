import pytest

from korean.pronunciation import korean_pronunciation


@pytest.mark.parametrize(
    "source, expected",
    [
        ("백화점", "배콰점"),
        ("국물", "궁물"),
        ("신라", "실라"),
        ("학교", "학꾜"),
        ("옷이", "오시"),
        ("같이", "가치"),
        ("좋아", "조아"),
        ("한글", "한글"),
        ("", ""),
        ("Hello, 백화점!", "Hello, 배콰점!"),
        ("국물 맛", "궁물 맏"),
        ("백화점에", "배콰저메"),
        ("꽃이", "꼬치"),
        ("읽어", "일거"),
    ],
)
def test_korean_pronunciation(source, expected):
    assert korean_pronunciation(source) == expected


def test_pronunciation_preserves_non_hangul_and_spacing():
    assert korean_pronunciation("A  백화점 / 국물") == "A  배콰점 / 궁물"
