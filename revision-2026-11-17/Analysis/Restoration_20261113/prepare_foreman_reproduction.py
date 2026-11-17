from pathlib import Path
P=Path('output/JTD_ARIMAX_restored_revision_20261113/Review_package/Analysis/Restoration_20261113')
src=(P/'foreman_comparator_provenance.R').read_text(encoding='utf8')
block=src.split('# A matched seven-year internal mortality comparator, explicitly a restricted architecture.')[1].split('# SSP sensitivity')[0]
block=block.replace('Archive/Working/','Working/')
header="""# Run from Analysis. Reproduces the matched internal mortality comparator only.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages({library(data.table);library(forecast)})
setDTthreads(1)
source('Working/ARIMAX32_code/code/model_functions.R')
x<-readRDS('Working/ARIMAX32_code/inputs/analysis_inputs_32.rds')
O<-'Restoration_20261113'
previous<-fread(file.path(O,'foreman_style_2016_metrics.csv'))
"""
footer="""
current<-fread(file.path(O,'foreman_style_2016_metrics.csv'))
stopifnot(abs(current$wRMSE-previous$wRMSE)<1e-8,abs(current$coverage_pct-previous$coverage_pct)<1e-8,current$n==7616)
fwrite(data.table(check='Matched Foreman 2016 comparator reproduced',passed=TRUE,rmse=current$wRMSE,coverage_pct=current$coverage_pct),file.path(O,'foreman_reproduction_check.csv'))
print(current)
"""
(P/'reproduce_foreman_2016.R').write_text(header+block+footer,encoding='utf8')
print('Portable comparator reproduction script prepared.')
