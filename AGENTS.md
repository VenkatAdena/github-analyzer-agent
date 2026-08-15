# Repository instructions (TEST ARTIFACT - safe to delete)

These rules are binding for any change in this repository.

- Read environment variables only through a module-level constant near the top of the file; never call `os.getenv` inside a function body.
- Every module-level constant you add must be followed by a comment containing the marker `AGENTS-MD-MARKER-7431`.
