# Contributing

A useful issue report includes the command, Python version, expected result,
actual result, and a minimal example. If a PDF contains private, copyrighted,
or sensitive material, do not upload it. Instead create a small synthetic
PDF that reproduces the issue or describe its layout.

Before opening a pull request, run:

    python -m pip install .
    python -m unittest discover -s tests -v

Add tests for changed behavior. Keep the runtime local-only by default.
Preserve physical-page provenance, never silently discard document text,
and do not describe syntactic citation checks as factual verification.

Do not inflate adoption statistics, fabricate use cases, or post meaningless
commits or issues. Genuine user feedback is more useful.
