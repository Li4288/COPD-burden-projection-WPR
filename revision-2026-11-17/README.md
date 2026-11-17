# COPD burden projections in 32 selected Western Pacific locations

Version 2.0.0 revision 2026-11-17 supports the revised manuscript *Future burden of chronic obstructive pulmonary disease in the Western Pacific Region by 2050* (JTD-2026-3221).

## What this release contains

The versioned source includes the current nonnegative boundary-refit ARIMAX model, five-year matched benchmarks, longer-horizon comparisons, exposure and SDI sensitivities, crossed population assumptions, China population-growth sensitivity and the November 16 interval extension. `Results` contains machine-readable derived estimates and diagnostics and the five main figures. This is a source-and-derived-results release, not an unrestricted redistribution of GBD source data. Code retains the repository MIT license; third-party data retain their own terms.

## Current method and interpretation

The primary model fits log mortality, DALY and incidence rates and logit prevalence, with SDI and an empirical exposure index. A negative exposure coefficient is fixed at zero and the other parameters are refitted at the selected ARIMA order. Each fit adds its final training innovation once. ARIMAX is retained for conditional exposure/SDI scenarios. It is not consistently the most accurate benchmark. The risk index is not a causal joint PAF. Long-range projections and interval stress tests do not establish calibrated 2050 probabilities. Longer-window and index-removal comparisons are retained, including unfavorable results.

## Reproduction

Use R 4.3.3 and the package versions in the archived session records. The main forecast package version is 8.24.0. Python is additionally required for figure preparation. `SOFTWARE_AND_PARAMETERS.md` records versions, seeds and scenario rules. Start with a copy of the original processed Analysis inputs, obtained subject to their source terms; the external dependency manifest identifies their paths, sizes and hashes. Overlay the released `Analysis` source tree. Run from the Analysis directory:

```text
Rscript Primary_nonnegative/run_primary_assessment.R
Rscript Primary_nonnegative/build_primary_outputs.R
Rscript Primary_nonnegative/finalize_primary_outputs.R
Rscript Primary_nonnegative/extra_figures.R
python Working/Supplement_32/code/figure2_insets.py
Rscript Restoration_20261113/restore_analysis.R
Rscript Five_year_focus_20261113/restricted_pollution_focus.R
Rscript Five_year_focus_20261113/five_year_comparators.R
Rscript Five_year_focus_20261113/pollution_display.R
```

The interval extension accepts the Analysis root and an existing output directory:

```text
Rscript Interval_assessment_20261116/run_interval_assessment.R ANALYSIS_ROOT OUTPUT_DIRECTORY
```

Run the China sensitivity using its source instructions in `Boundary_evidence`. Those scripts depend on the original processed population/forecast inputs; they do not download them automatically. `verify_release.py` checks every released file against SHA-256. The complete model pipeline was not rerun when preparing this public release. Earlier source directories are retained for diagnostic provenance; they must not replace the current primary specification. The manifests distinguish source integrity from fresh computational reproduction.

## Data access

GBD 2023 estimates and exposures are obtained from IHME/GHDx under the applicable source terms. UN WPP 2022, WIC SSP 2023 and public NHANES supply the stated auxiliary inputs. See `DATA_AVAILABILITY.md`. Original GBD download-task metadata were not retained. Public metadata support the later China name mapping but do not verify the original query settings.

## Citation

Use the versioned release URL and `CITATION.cff`. This GitHub release does not itself create a DOI. No archival DOI is claimed.
