# Copilot project instructions

## Source of truth

- Treat `SPEC.md` as the primary authority for required behavior and acceptance criteria.
- Follow the implementation order in `PLAN.md`. If it conflicts with `SPEC.md`, follow `SPEC.md` and call out the conflict.
- Do not add behavior that is not specified or introduce unnecessary dependencies.

## Python and project constraints

- Prefer the Python standard library.
- Keep the Base62 alphabet and conversion rules exactly as specified in `SPEC.md`: `0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ`, including the specified handling of zero and invalid inputs.
- Implement the hash table directly with separate chaining and the specified Horner hash. Keep its initial bucket count and resize threshold aligned with `SPEC.md`.
- Store and look up URLs and short codes using the custom hash table. Do not use Python `dict`, `set`, or built-in `hash()` for that storage, lookup, or duplicate detection. Dictionaries used only to parse or serialize JSON requests and responses are allowed; they must not replace the required storage.
- Generate short codes by converting sequential IDs starting at 1 with the Base62 encoder. Do not derive codes from hash values.

## Change and test workflow

- Preserve the behavior of existing functions and tests. Do not change their contracts or expectations arbitrarily; when a specification-backed change is necessary, update or add focused tests to cover it.
- Write tests before implementing new features, following the sequence in `PLAN.md`.
- After changes, run the full test suite with `make test` and report its result.
