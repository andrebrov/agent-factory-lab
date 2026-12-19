# TDD Workflow Skill

## Steps
1. Read spec.md for the target function
2. Implement the function with type hints
3. Run `python3 -m pytest test_basic.py -v`
4. Fix failures before moving on

## Code quality
- Type hints on all functions
- Docstrings on classes and public methods
- No mutable default arguments
- Handle all edge cases from spec

## File order
Create models.py → store.py → serializer.py

## Final check
- All tests pass
- No TODO comments or debug prints
