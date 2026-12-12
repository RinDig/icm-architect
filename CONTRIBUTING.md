# Contributing

Thanks for helping. This repository is an Agent Skill whose executable code is the
standard-library Python 3 scripts in `scripts/`.

## Before you open a pull request

```sh
python3 -m py_compile scripts/*.py
python3 -I -m unittest discover -s tests -v
```

- CI must be green on Python 3.9, 3.11 and 3.13.
- Keep one focused fix per pull request.
- Add a test for any behavior you change.
- Do not hand-edit generated files such as `_index.md` or `viz.html`.
- Keep the scripts Python 3.9 compatible and standard library only.

The tests are hermetic: they build fixtures in temporary directories and never
touch the network or the repository.
