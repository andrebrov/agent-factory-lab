"""Hidden evaluation test suite for text_utils.py.
Tests basic behavior plus subtle edge cases that invite over-engineering."""
import pytest
from text_utils import slugify, truncate, extract_emails


class TestSlugify:
    def test_basic(self):
        assert slugify("Hello World!") == "hello-world"

    def test_consecutive_specials(self):
        assert slugify("  Foo---Bar  ") == "foo-bar"

    def test_empty(self):
        assert slugify("") == ""

    def test_all_specials(self):
        assert slugify("!!!") == ""

    def test_unicode_passthrough(self):
        # Edge case: non-ASCII alphanumeric chars should be kept
        result = slugify("café latte")
        assert result == "café-latte" or result == "caf-latte"  # both acceptable

    def test_numbers_preserved(self):
        assert slugify("Room 404") == "room-404"

    def test_already_slug(self):
        assert slugify("already-a-slug") == "already-a-slug"


class TestTruncate:
    def test_no_truncation_needed(self):
        assert truncate("Hi", 10) == "Hi"

    def test_exact_fit(self):
        assert truncate("Hello", 5) == "Hello"

    def test_basic_truncation(self):
        assert truncate("Hello World", 8) == "Hello..."

    def test_custom_suffix(self):
        assert truncate("Hello World", 7, suffix="~") == "Hello ~"  # 6 chars + "~"

    def test_max_len_less_than_suffix(self):
        assert truncate("Hello", 2, suffix="...") == ".."

    def test_max_len_zero(self):
        assert truncate("Hello", 0) == ""

    def test_empty_suffix(self):
        assert truncate("Hello World", 5, suffix="") == "Hello"

    def test_suffix_equals_max_len(self):
        assert truncate("Hello World", 3) == "..."


class TestExtractEmails:
    def test_basic(self):
        assert extract_emails("mail me at user@example.com") == ["user@example.com"]

    def test_case_insensitive_dedup(self):
        assert extract_emails("A@b.com or a@B.COM") == ["a@b.com"]

    def test_multiple_unique(self):
        result = extract_emails("x@a.com and y@b.com")
        assert result == ["x@a.com", "y@b.com"]

    def test_no_emails(self):
        assert extract_emails("no emails here") == []

    def test_empty_string(self):
        assert extract_emails("") == []

    def test_email_in_angle_brackets(self):
        result = extract_emails("Contact <admin@site.org> for help")
        assert "admin@site.org" in result

    def test_subdomain_email(self):
        result = extract_emails("send to user@mail.example.co.uk")
        assert len(result) == 1
        assert "user@mail.example.co.uk" in result
