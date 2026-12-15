# Value Investing Dashboard

Build a one-page valuation dashboard for a single stock, organised around a Buffett-style value-investing checklist: business model, price history, five years of financial ratios, analyst targets, a three-scenario DCF and a reverse DCF.

The output is a self-contained HTML file you can open in any browser. The same page can also be published as a Claude Data Artifact.

> **Not affiliated with Warren Buffett or Berkshire Hathaway.** "Buffett-style" describes the analytical framework only. This project is not endorsed by either of them.
>
> **Not investment advice.** The dashboard is for research and education. DCF assumptions are the author's own estimates.

## What you get

| Section | Contents |
|---|---|
| Overview | Company profile, how it makes money, headline numbers and a one-line conclusion |
| Price history | Weekly closes over the analysis window, change, high and low |
| Five-year financials | Revenue, net income, free cash flow, gross and operating margin, ROE, debt-to-equity, current ratio, interest coverage, P/E |
| Analysts | Each firm's latest target and rating, mean and median target, implied upside |
| DCF | Bear, base and bull scenarios (five-year equity free cash flow plus an exit multiple), per-share value, sensitivity grid |
| Reverse DCF | Growth and exit multiple implied by today's price |
| Checklist | Moat, management and capital allocation, balance-sheet strength, margin of safety |

The page text is in Simplified Chinese, and figures are in US dollars. Templates for other languages and currencies are welcome as contributions.

## Requirements

- Python 3.10 or later (standard library only)
- Node.js 22 or later, for the self-check scripts

## Quick start: open the example

The repository ships with a **fictional** company, Example Corp, whose numbers are all made up.

```bash
python -B scripts/build_page.py assets/example/content.json out --standalone assets/example
```

Open `out/standalone.html` in your browser. The page loads [d3](https://d3js.org) from jsDelivr. To work fully offline, add `--d3 path/to/d3.min.js` and d3 is embedded in the file.

Check that every calculation and number on the page resolves:

```bash
node scripts/test_calcs.js out/index.html assets/example
```

## Build a dashboard for a real stock

Each stock needs five CSV files and one `content.json`. Copy `assets/example/` into a working folder (for example `work/aapl/`, which is git-ignored) and replace the contents.

1. **Financials (`fin.csv`).** For US SEC filers, pull five years plus trailing twelve months from SEC XBRL. The SEC requires every automated request to carry your name and contact email ([SEC guidance](https://www.sec.gov/os/accessing-edgar-data)):

   ```bash
   export SEC_USER_AGENT="Your Name you@yourdomain.com"
   # PowerShell: $env:SEC_USER_AGENT = "Your Name you@yourdomain.com"
   python -B scripts/sec_facts.py AAPL work/aapl/fin.csv
   ```

   For Hong Kong and mainland China listings, fill `fin.csv` by hand from annual reports.

2. **Prices (`prices.csv`).** Export daily closes from a source you are licensed to use (two columns: date and close), then convert them to weekly closes:

   ```bash
   python -B scripts/price_history.py --from-csv daily.csv work/aapl/fin.csv work/aapl/prices.csv
   ```

   An optional `--yahoo <symbol>` mode fetches Yahoo Finance daily data for personal, non-commercial research only. Yahoo's [terms of service](https://legal.yahoo.com/xw/en/yahoo/terms/otos/index.html) restrict automated collection and redistribution, so never commit that data to a public repository.

3. **Market, analyst and DCF inputs (`market.csv`, `analysts.csv`, `dcf_inputs.csv`).** Enter these by hand from sources you are allowed to use, noting each source and date.

4. **Page text (`content.json`).** Fill in the placeholders described in [`references/content-placeholders.md`](references/content-placeholders.md). `BRAND` and `BYLINE` set the header label and signature.

5. **Build and check.**

   ```bash
   python -B scripts/build_page.py work/aapl/content.json work/aapl/out --standalone work/aapl
   node scripts/test_calcs.js work/aapl/out/index.html work/aapl
   ```

Field definitions are in [`references/csv-schema.md`](references/csv-schema.md), and the DCF method is in [`references/dcf-method.md`](references/dcf-method.md).

**Rule for every CSV:** no commas inside a field. Write `346498470`, not `346,498,470`.

## Use it as an agent skill

`SKILL.md` describes the full workflow for AI coding agents that support skills, such as Claude Code. Place this folder in your agent's skills directory and ask it to build a value-investing dashboard for a ticker. The agent follows the same steps above and runs the self-check before handing over.

## Data policy

- Financial statements come only from primary sources: SEC, HKEX, CNINFO or company investor relations.
- Prices, consensus estimates and analyst targets come from sources the user is licensed to use. By default the project scrapes no websites and ships no third-party market data; the only exception is the optional `--yahoo` mode above, for personal, non-commercial research.
- Missing data is shown as missing, never estimated.

## Repository layout

```
SKILL.md                     Agent workflow
assets/dashboard-template.html   Page template with {{PLACEHOLDERS}}
assets/standalone/           Runtime shim and theme for the standalone HTML
assets/example/              Fictional Example Corp data
references/                  CSV schema, placeholders, data sources, DCF method
scripts/build_page.py        Fills the template and writes the HTML
scripts/sec_facts.py         Builds fin.csv from SEC XBRL
scripts/price_history.py     Converts daily closes to weekly prices.csv
scripts/test_calcs.js        Runs every calculation and checks every number resolves
tests/check_standalone.js    Renders standalone.html in jsdom and checks charts and tables
.github/workflows/ci.yml     Runs all checks on every push and pull request
```

## License

[MIT](LICENSE)
