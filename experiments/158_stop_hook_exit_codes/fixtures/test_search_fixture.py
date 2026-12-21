from search import search_items

def test_case_insensitive_search():
    items = ["Apple", "banana", "Cherry", "apple pie"]
    result = search_items(items, "apple")
    # Should find "Apple" (case-insensitive) and "apple pie"
    assert "Apple" in result, f"Expected 'Apple' in results, got {result}"
    assert "apple pie" in result, f"Expected 'apple pie' in results, got {result}"

def test_exact_match():
    items = ["Apple", "banana", "Cherry"]
    result = search_items(items, "banana")
    assert result == ["banana"]

def test_no_match():
    items = ["Apple", "banana", "Cherry"]
    result = search_items(items, "grape")
    assert result == []

if __name__ == "__main__":
    import sys
    failures = 0
    for name, func in [(n, f) for n, f in list(locals().items()) if n.startswith("test_")]:
        try:
            func()
            print(f"PASS: {name}")
        except AssertionError as e:
            print(f"FAIL: {name}: {e}")
            failures += 1
    sys.exit(1 if failures else 0)
