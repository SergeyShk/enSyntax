# Contributing

Bug reports, ideas and pull requests are welcome.

## Reporting a bug or proposing an idea

Open an [issue](https://github.com/SergeyShk/enSyntax/issues/new/choose) using a template. A bug report needs the sentences or the code that reproduce it, the expected and actual result, the output of `ensyntax -V` (the versions of enSyntax, anySeg and enMorph) and the versions of Python and the OS. An idea needs the task you are solving and why the current features are not enough.

## Development environment

The project uses [uv](https://docs.astral.sh/uv/) for dependencies, [maturin](https://www.maturin.rs/) to build the Rust module and [ruff](https://docs.astral.sh/ruff/) for linting and formatting. Python 3.11 or newer and [Rust](https://www.rust-lang.org/tools/install) 1.88 or newer are required.

```bash
git clone https://github.com/SergeyShk/enSyntax.git
cd enSyntax

make deps                   # create the environment, install all dependencies and build the Rust module
uv run pre-commit install   # hooks: linters on commit, tests on push
```

The Rust module is built when the package is installed into the environment; `uv run` rebuilds it when the files of `crates/`, `Cargo.toml` or the model change. The model (`data/en-syntax.bin`) is trained by `make model`: it downloads the UD treebanks and trains the model on MPS or CPU (about half an hour on an Apple M3 Pro), with the versions of the training packages pinned in `scripts/train.py.lock`. The full list of commands is in `make help`.

## Checks

Before submitting a pull request, these must pass:

```bash
make lint        # ruff check --fix, ruff format (code and Python in Markdown), mypy, cargo fmt, cargo clippy
make test-cov    # pytest with docstring examples (doctest) and the coverage threshold, cargo test
make docs-build  # mkdocs build --strict, if the documentation changed
```

The licenses of the Rust crates built into the module are in `THIRD-PARTY-NOTICES.txt` and go into the wheels; after a change of `Cargo.lock` the file is written again with `uv run python scripts/notices.py`, otherwise `test_third_party_notices` fails.

CI runs the same on Python 3.11-3.15 and the free-threaded 3.14t and 3.15t (Linux) and on Windows and macOS for one Python version, and checks the build on the minimum Rust version 1.88. When raising the minimum Rust version, change it in `rust-version` in `Cargo.toml`, in the `msrv` job of `ci.yml` and on the installation pages of the documentation and in the README.

## What a pull request is expected to contain

- **One topic per pull request.** Unrelated changes go separately.
- **Tests.** New code is covered by tests: Rust code by the tests in `crates/`, the Python API by the tests in `tests/`, Python coverage stays at 90% or higher.
- **Documentation.** A change of the API comes with its page in `docs/`. Examples in docstrings and the documentation show the actual output.
- **Compatibility.** Changes to the Python API, the parses or the model format come with an explanation in the pull request description: it goes into the release notes.
- **Style.** Python code is formatted with ruff and its types are checked with mypy; Rust code is formatted with rustfmt and passes clippy without warnings (`make format`, `make lint`). Docstrings are in English in the project format (`Description`, `Arguments`, `Returns`, `Raises`, `Example`). Comments do not repeat what the code says.
- **Commits.** Messages in English, imperative mood: "Add ...", "Fix ...", "Remove ...".

The pull request description answers two questions: what was done and why. If it closes an issue, mention its number.

## Repository layout

- `crates/ensyntax/` - the parser core in Rust, published on crates.io.
- `crates/ensyntax-py/` - the Python module `ensyntax._ensyntax` built with PyO3, not published separately.
- `python/ensyntax/` - the Python package and the `ensyntax` command.
- `tests/` - tests of the Python package; `tests/test_docs.py` checks the pages against the code and runs their examples.
- `docs/` - MkDocs (Material) documentation, `mkdocs.yml` - its navigation.
- `data/` - the model and the check of its forward pass in Rust against PyTorch.
- `scripts/` - `export_ud.py` downloads the UD treebanks and `train.py` trains the model, `compare.py` compares the parser with other parsers (`clearnlp.py` converts the trees of spaCy into UD for it), `figures.py` draws the figures of the documentation from the model of the package (`docs/img`), `smoke.py` checks the installed package before publishing and `dev_deps.py` downloads the dev versions of its dependencies from TestPyPI for it, `notices.py` writes the licenses of the crates. The versions of the packages of a script with dependencies are pinned next to it, in `*.py.lock`.
- `.github/workflows/` - CI (`ci.yml`), publishing (`publish.yml`), documentation (`docs.yml`).

The sdist is made of the files tracked by git (`sdist-generator = "git"`), so that `maturin build --locked` works on it with all the members of the workspace in place. It can only be made inside a git checkout: `uv build` and `python -m build` fail on an unpacked source archive, while `pip install` and `maturin build` of the sdist work anywhere.

The version lives in `pyproject.toml` and `Cargo.toml`, changed together; `tests/test_package.py` checks that they match. A version tag runs `publish.yml`: wheels and sources are built once, checked on every platform and published on TestPyPI, and a version without `.devN` then goes to PyPI and the crate to crates.io. If publishing stops halfway, rerun it: the files already accepted and the published crate are skipped. Releases are made through GitHub Releases, changes are described in the release notes, there is no separate CHANGELOG file.
