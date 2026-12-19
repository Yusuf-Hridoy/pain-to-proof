# Pain to Proof

Real problems people have with AI-built software. For each one, I build a small
fix and prove it works with real numbers.

Live site: https://yusuf-hridoy.github.io/pain-to-proof/

## How a case is shaped

Every case page tells the same story in the same order:

Pain -> My fix -> Proof it works -> Use it yourself -> Limits

## The cases

| Case | Title | Status |
|---|---|---|
| 01 | Green checks that prove nothing | Coming next |
| 02 | AI-built sites that shut people out | Coming next |
| 03 | Hidden text that hijacks AI agents | Coming next |

## How to run the checks locally

You need Python 3.11 or newer and Node 22 or newer.

```bash
python -m venv .venv
.venv/Scripts/activate        # on Windows
# source .venv/bin/activate   # on macOS or Linux

pip install -e ".[dev]"
pytest tools -v
python -m tools.lab_common.check_repo_text
```

```bash
cd site
npm install
npm run build
npm test
```

`pytest tools` runs the unit tests. `check_repo_text` checks every case page,
every `results/summary.json`, and the words that must never appear in this repo.
`npm test` checks the built pages in `site/dist`.

## How the numbers reach the site

Each case writes `cases/NN-name/results/summary.json`. The site reads those
files when it builds, so no number is ever typed by hand into a page.

## License

MIT. See [LICENSE](LICENSE).
