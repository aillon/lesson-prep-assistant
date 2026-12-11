from app.adapters.text_normalizer import normalize


def test_lowercases_and_drops_stopwords():
    assert normalize("What are the Learning Targets?") == ["learn", "target"]


def test_blank_placeholders_disappear():
    assert normalize(r"Use \boxed{\phantom{3}}:\boxed{\phantom{3}} and ________ to ____") == ["use"]


def test_latex_commands_are_stripped_but_arguments_kept():
    assert normalize(r"\frac{3}{4} \div 2") == ["3", "4", "2"]


def test_keeps_activity_numbers_like_4_2():
    assert normalize("Activity 4.2: Turning Green") == ["activ", "4.2", "turn", "green"]


def test_singular_and_plural_become_the_same_token():
    assert normalize("cookie") == normalize("cookies")
    assert normalize("ratio") == normalize("ratios")
