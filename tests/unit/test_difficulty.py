from assessment_content_engine.difficulty import classify_word_length


def test_easy():
    assert classify_word_length(3) == "easy"


def test_medium():
    assert classify_word_length(6) == "medium"


def test_hard():
    assert classify_word_length(9) == "hard"


def test_expert():
    assert classify_word_length(12) == "expert"