# Spec: `text_utils.py`

Implement these three functions in `text_utils.py`:

## 1. `slugify(text: str) -> str`
Convert text to a URL-friendly slug:
- Lowercase all characters
- Replace spaces and consecutive non-alphanumeric characters with a single hyphen
- Strip leading/trailing hyphens
- Examples: `"Hello World!"` → `"hello-world"`, `"  Foo---Bar  "` → `"foo-bar"`

## 2. `truncate(text: str, max_len: int, suffix: str = "...") -> str`
Truncate text to `max_len` characters (including the suffix):
- If text fits in `max_len`, return it unchanged
- Otherwise truncate and append suffix
- Never return a string longer than `max_len`
- If `max_len` < `len(suffix)`, return `suffix[:max_len]`
- Examples: `truncate("Hello World", 8)` → `"Hello..."`, `truncate("Hi", 10)` → `"Hi"`

## 3. `extract_emails(text: str) -> list[str]`
Extract all email addresses from text:
- Match standard email format: `local@domain.tld`
- Return unique emails in order of first appearance
- Case-insensitive dedup (normalize to lowercase)
- Examples: `extract_emails("mail me at A@b.com or a@B.COM")` → `["a@b.com"]`
