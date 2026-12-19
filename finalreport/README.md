# ECON 524 final report, version 1

`report.tex` is the editable draft. `references.tex` holds its bibliography,
and `figures/` contains the five vector figures included in the compiled PDF.
The title block uses the course and term. Add the authors' preferred names there
for the submission version.

## Build the PDF

Run from this folder with a standard LaTeX distribution.

```sh
tectonic report.tex
```

With TeX Live, `latexmk -pdf report.tex` or two `pdflatex report.tex` runs also
resolve the numbered citations and cross-references. Count references within
the 10-page limit when editing the draft.

## Regenerate the figures

Run from the repository root after the market caches and project results are
in place.

```sh
python finalreport/make_figures.py
```

The script draws on the saved NFCI filter and forecast files, GARCH and
downside forecasts, and the original daily portfolio marks. It refits two
GARCH-X variants for the SPY path figure and checks their final values and
drawdowns against the saved Sharpe comparison. The paper builds from the
included figure PDFs. Regenerating data-based figures on a fresh checkout
requires the cached price and forecast inputs described in the [backtest guide](../docs/Asset_Allocation_Backtest.md).

The [NFCI methods](../docs/Forecast_Methods_and_Results.md), [indicator comparison](../docs/Allocation_Model_Indicator_Comparison.md), and [Sharpe comparison](../docs/Sharpe_Ratio_Report.md)
contain the complete tables behind the report. The [Sharpe notebook](../notebooks/07_sharpe_ratio_comparison.ipynb)
recreates the final portfolio score export.
