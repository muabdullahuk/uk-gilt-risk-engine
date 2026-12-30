# UK gilt valuation and yield curve risk

Two hypothetical portfolios had the same value to the nearest penny and the same sensitivity to a parallel shift in yields. When the curve steepened, their values moved in opposite directions. **The difference was £21,123.91.**

| Portfolio | Initial value | Parallel DV01 | Change under steepening |
|---|---:|---:|---:|
| Intermediate gilt | £798,988.52 | £709.78/bp | +£3,550.47 |
| Short and long gilts | £798,988.52 | £709.78/bp | −£17,573.45 |

The long gilt lost £22,910, more than offsetting the short gilt’s £5,336 gain. A single DV01 figure concealed where the exposure sat along the curve. The calculation uses the 22 September 2022 Bank of England nominal spot curve and holds settlement fixed. Portfolio differences use unrounded values.

[Walk through the calculation](docs/INTERVIEW.md) · [Inspect the valuation rows](reports/risk-attribution.csv) · [Read the validation evidence](reports/Gilt-Risk-Quality-Audit.md)

The local Python workstation covers three conventional UK gilts. It lets you inspect cash flows, compare portfolios and apply custom yield shocks. For an illustrated case study without installation, download [the standalone research brief](reports/Research-brief.html) and open it locally.

![Comparison of the two gilt portfolios across six interest rate scenarios](docs/example.png)

## Run from a clean checkout

The included [research brief](reports/Research-brief.html) and [cash flows](reports/cashflows.csv) can be inspected offline. Run the following in a Linux shell. The verify step uses local examples. Data refresh contacts the Bank of England and is required for the full historical replay.

```bash
git clone https://github.com/muabdullahuk/uk-gilt-risk-engine.git
cd uk-gilt-risk-engine
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
./gilt-risk verify
./gilt-risk data refresh
./gilt-risk case-study reproduce --manifest reports/run.json
./gilt-risk serve
```

Open **http://localhost:8765** in Chrome. Stop the foreground server with **Ctrl+C**. On subsequent sessions activate the same virtual environment, enter the repository and run the serve command. The first archive download is approximately 39 MB; after import, pricing and the six views work offline. To inspect a real gilt without a curve download:

```bash
./gilt-risk instruments inspect GB00BM8Z2T38 --settle 2025-01-22 --yield-pct 3.25
```

Test environment: Debian Linux x86-64, Python 3.12.14, fresh virtual environment. Physical Chromebook hardware, ARM Crostini and ChromeOS port forwarding require device verification. The core needs Python 3.10+ syntax, curl, Git and venv. If any prerequisite is missing, install Debian packages git, curl, python3 and python3-venv using the Linux environment's package manager. The optional benchmark is separate from the workstation. A compatible x86-64 Linux machine can run audit/quantlib_check.py with requirements-validation.txt if a Chromebook lacks a QuantLib wheel.

## Use your own portfolio

In the browser expand **Portfolio and scenario inputs**. Replace the sample rows or import a CSV. Keep private files under private/ or outside the repository. Choose an imported observation and a valid settlement; select a shock, apply it and open the inspector to follow each discounted cash payment. CSV export downloads the editor contents; Apply inputs validates them. Errors suppress complete totals. Manual edits live in the browser until exported. The default barbell and all published examples are hypothetical.

```bash
./gilt-risk portfolio validate data/barbell.csv
./gilt-risk portfolio value data/barbell.csv --curve-date 2022-09-22
./gilt-risk portfolio stress data/barbell.csv --scenario steepener
./gilt-risk portfolio stress data/barbell.csv --scenario custom --pairs '[[0.5,-50],[10,0],[40,50]]'
./gilt-risk portfolio stress data/barbell.csv --scenario historical --later 2022-09-27
./gilt-risk portfolio stress data/barbell.csv --trade-date 2022-09-22 --scenario parallel --bp 100
```

One file = one portfolio. Header is exactly portfolio_id,isin,nominal_gbp. Face amount is sterling nominal. A matured gilt may be valid historically. Structural validation checks identity, shape, duplicates and amount; value/stress additionally check settlement and coverage. CLI JSON outputs can be redirected to private files. See docs/DATA.md for units and reports/risk-attribution.csv for a portable result. Source observations and their ages appear in the curve and validation views. A newly downloaded archive can contain old observations.

## Backup, recovery and updates

Use the default state directory from the repository working directory or point GILT_STATE at a private directory. Keep separately exported private holdings alongside your own records. The backup helper copies curve state into a mode-600, uniquely named private archive. Restore into a new directory and keep the current state intact. Use only your own trusted backups. These commands capture the paths automatically:

```bash
backup_file=$(audit/ops.sh backup)
restore_folder=$(audit/ops.sh restore "$backup_file")
GILT_STATE="$restore_folder/state" ./gilt-risk case-study reproduce --manifest reports/run.json
```

To update a clean checkout, back up the state, run `git pull --ff-only`, reinstall the requirements and run `./gilt-risk verify`.

If the provider archive changes, old versioned snapshots remain readable. Restore the original state backup to reproduce a retired version. A private raw archive can be reimported with the data refresh --archive option. If a pinned version is unavailable, the reproducer fails visibly. Hardware/libm differences can affect the byte-exact digest; the numerical benchmark tolerances are separately documented.

## Release map

The ledger and audit reports describe the archived release. Its numerical inputs and results are preserved. The reproduction manifest in this repository points to the imported version of the engine. Use a full clone for replay.

| File | Contents |
|---|---|
| reports/Research-brief.html | Offline research report and original figures |
| reports/run.json, study.json, cashflows.csv | Pinned inputs, calculated results and complete entitled case schedules |
| reports/one-bond-schedule.csv, entitlement.csv | Contractual schedule and worked three-date gate |
| reports/risk-attribution.csv, model-choices.csv | Full-repricing and approximation differences, model sensitivity |
| docs/sources.csv, DATA.md, data/support.csv | Source and rights register, dictionary, support matrix |
| docs/METHODOLOGY.md, ENGINEERING.md | Conventions, risk definitions, operations and validation |
| docs/INTERVIEW.md | Worked example of the matched portfolios and their exposure by maturity |
| STATUS.md, reports/validation.json | Phase gates, outstanding scope, release checks |
| audit/, tests/, .github/workflows/ | Re-runnable audits, unit tests, CI definition |

Read-only research software. No brokerage, market-price feed, hosted service or subscription is required.

### v1.0.1 quality audit

See **reports/Gilt-Risk-Quality-Audit.md** for the extended financial checks and defects corrected after v1.0.0. Standard verification includes the QA regression tests. The release's saved portfolio study retains the original numerical output. Run the historical source version alongside its original manifest when reproducing v1.0.0. On a Git clone, reproduction verifies the input files against their recorded Git revision; the unpacked source tree uses file digests. The manifest is a consistency record, not a signed authenticity certificate.

## Offline verification

For a saved verification ZIP containing the original provider archive, index and two dated snapshots, run the following from a full clone after installing the requirements.

```bash
python audit/replay_archive.py /path/to/Gilt_Verification_Data.zip
```

The verifier reads the ZIP without extracting its paths, checks the original data against the release fingerprints and rebuilds both curves in temporary storage. It then reproduces the case and checks the full output digest. The reference steepener difference is £21,123.91, calculated as the intermediate portfolio change less the barbell change. Keep the ZIP outside Git.

The separate browser check uses an artificial flat curve in a disposable directory. It checks navigation, a zero shock, error recovery, CSV export and a narrow viewport. It does not measure historical pricing accuracy. With Playwright and Chrome installed, run `python audit/offline_browser.py`. Set CHROMIUM to a Chrome executable if it is outside the default search path.

## Independent pricing checks

The independent-pricing job runs the settlement calendar and eligible settlement comparisons using QuantLib 1.40. To repeat them locally, use a separate Python 3.12 environment and run the following from the root.

```bash
python -m pip install -r requirements-validation.txt
python audit/calendar_check.py
python audit/lifetime_check.py
```

These checks cover date conventions, accrual and yield-based pricing. Historical curve replay is a separate check.
