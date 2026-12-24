from vector_store import chunk_text
import pytest

def test_chunk_text_empty():
    result = chunk_text('')
    assert result == []

def test_chunk_text_small():
    result = chunk_text('This is a small text.')
    assert result == ['This is a small text.']

def test_chunk_text_precise():
    result = chunk_text('abcdefghi', 4, 1)
    assert result == ['abcd', 'defg', 'ghi']

def test_chunk_text_large():
    result = chunk_text('1234567890' * 120)
    assert len(result) > 1
    assert all(len(c) <= 500 for c in result)
    assert result[0][-50:] == result[1][:50]

@pytest.mark.parametrize("text, chunk_size, overlap", [
    ("abc", -1, 0),    # Negative chunk size
    ("abc", 50, 60),   # Overlap larger than chunk size
    ("abc", 50, -1),   # Negative overlap
    ('abc', 0, 0),
    ('abc', 50, 50)
])
def test_invalid_params(text, chunk_size, overlap):
    with pytest.raises(ValueError):
        chunk_text(text, chunk_size, overlap)