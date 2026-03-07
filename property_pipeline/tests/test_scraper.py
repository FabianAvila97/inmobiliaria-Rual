"""
Tests para el scraper de Facebook.
"""

import pytest
from scraper.facebook import FacebookScraper
from scraper.sanitizer import TextSanitizer


class TestFacebookScraper:
    """Tests de validación de URL y lógica del scraper."""

    def setup_method(self):
        self.scraper = FacebookScraper(headless=True)

    def test_validate_url_valid(self):
        # No debe lanzar excepción
        self.scraper._validate_url("https://www.facebook.com/permalink.php?id=123")
        self.scraper._validate_url("https://facebook.com/somepost/123")
        self.scraper._validate_url("https://m.facebook.com/story.php?id=456")

    def test_validate_url_invalid(self):
        with pytest.raises(ValueError, match="no parece ser de Facebook"):
            self.scraper._validate_url("https://www.instagram.com/p/abc")

        with pytest.raises(ValueError, match="no parece ser de Facebook"):
            self.scraper._validate_url("https://example.com")

    def test_is_valid_image_url(self):
        assert self.scraper._is_valid_image_url(
            "https://scontent.fgdl5-1.fna.fbcdn.net/v/t39/12345.jpg"
        )
        assert not self.scraper._is_valid_image_url("https://example.com/img.jpg")
        assert not self.scraper._is_valid_image_url("")

    def test_is_icon_or_avatar(self):
        assert self.scraper._is_icon_or_avatar(
            "https://scontent.fbcdn.net/v/s32x32/avatar.jpg"
        )
        assert self.scraper._is_icon_or_avatar(
            "https://static.xx.fbcdn.net/rsrc/icon.png"
        )
        assert not self.scraper._is_icon_or_avatar(
            "https://scontent.fgdl5-1.fna.fbcdn.net/v/t39/large_photo.jpg"
        )


class TestTextSanitizer:
    """Tests para sanitización de texto."""

    def test_removes_html_tags(self):
        result = TextSanitizer.sanitize("Hello <b>world</b> <a href='#'>link</a>")
        assert "<b>" not in result
        assert "<a" not in result
        assert "Hello" in result

    def test_normalizes_whitespace(self):
        result = TextSanitizer.sanitize("too   many    spaces")
        assert "  " not in result

    def test_normalizes_newlines(self):
        result = TextSanitizer.sanitize("line1\n\n\n\n\nline2")
        assert "\n\n\n" not in result

    def test_decodes_html_entities(self):
        result = TextSanitizer.sanitize("price &amp; value &lt;3")
        assert "&amp;" not in result
        assert "&" in result

    def test_empty_string(self):
        assert TextSanitizer.sanitize("") == ""

    def test_extract_phone_numbers(self):
        text = "Llama al 33 1234 5678 o al 33-9876-5432"
        numbers = TextSanitizer.extract_phone_numbers(text)
        assert len(numbers) >= 1
