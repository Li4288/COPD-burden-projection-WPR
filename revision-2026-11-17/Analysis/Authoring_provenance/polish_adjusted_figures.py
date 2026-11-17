from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
import re,shutil
import pypdfium2 as pdfium
B=Path.cwd();O=B/'output/JTD_adjusted_model_revision_20261110';Q=B/'tmp/adjusted_model_qa'
p=O/'Figures/Supplementary_Figures_S1-S17.docx';d=Document(p)
generic='Counts and rates are conditional projections after 2023. Historical values are GBD estimates. Model contrasts and SHAP values do not identify causal effects.'
captions={
1:'The period indicator is set to zero after 2023. Both forecasts use their own final training innovation. Counts are in millions; DALYs are millions of years. Historical values are GBD estimates.',
2:'Population-weighted RMSE per 100,000 adults in 2019–2023, using the same 25 locations and each model’s own final training innovation. See Table S11.',
5:'Training ends in 2018; predictions cover 2019–2023. risk4 denotes the revised ARIMAX model; arima, ets and drift denote the benchmark models. Rates use the adult WHO standard weights.',
6:'Female minus male 2050 reference counts, decomposed into population size, age composition and age-specific rates. Values are in millions; DALYs are millions of years. These descriptive contrasts are not causal effects.',
7:'Change from 2023 to 2050 under each conditional scenario. Composition includes age, sex and location. Values are in millions; DALYs are millions of years. Contributions average all six replacement orders.',
8:'Historical and extrapolated SDI paths across 32 locations. Colours identify the specified covariate scenarios. These paths are scenario assumptions and are not a harmonized SSP analysis.',
9:'Rates per 100,000 adults use renormalized WHO standard weights. Values after 2023 are conditional projections; the scenario names describe covariate paths and do not guarantee an ordering of outcomes.',
10:'Regional reference counts by sex. Values are in millions; DALYs are millions of years. Historical values are GBD estimates; values after 2023 are conditional projections.',
11:'Crude rates per 100,000 adults in 23 individually reportable locations. Historical values are GBD estimates; 2050 values are conditional reference projections. DALY rates are years per 100,000 adults.',
12:'Location-level adult age-standardized rates and SDI in 2023. rho is Spearman’s correlation across 32 locations. These ecological associations do not identify causal effects.',
13:'Location-level adult age-standardized rates and SDI under the 2050 reference scenario. rho is Spearman’s correlation across 32 locations. These fitted ecological associations are not causal effects.',
14:'Reference trajectories; nine sparse-data locations are pooled. K and M denote thousands and millions; DALYs are years. The dotted line marks 2023. Later values are conditional projections.',
15:'Reference trajectories by sex; nine sparse-data locations are pooled. K and M denote thousands and millions; DALYs are years. The dotted line marks 2023. Later values are conditional projections.',
16:'Reference trajectories by age band; nine sparse-data locations are pooled. K and M denote thousands and millions; DALYs are years. The dotted line marks 2023. Later values are conditional projections.',
17:'All models use the same population paths. sdi is the unmodified SDI-only benchmark; the full adjusted ablation is in Table S16. Counts are millions and DALYs are millions of years. Long-horizon accuracy is unvalidated.'
}
number=None;n=0
for pp in d.paragraphs:
 m=re.match(r'Figure S(\d+)\b',pp.text)
 if m:number=int(m.group(1))
 if pp.text==generic:
  assert number in captions,number
  for el in list(pp._p):
   if el.tag!=qn('w:pPr'):pp._p.remove(el)
  pp.add_run(captions[number]);n+=1
d.save(p)
for name in ['RUN_ANALYSES.md']:
 r=O/'Analysis'/name;t=r.read_text(encoding='utf8').replace('and figure2_insets.py (Figure 2)','and code/figure2_insets.py (Figure 2)');r.write_text(t,encoding='utf8')
pk=B/'tmp/package_adjusted_analysis.py';t=pk.read_text(encoding='utf8').replace('and figure2_insets.py (Figure 2)','and code/figure2_insets.py (Figure 2)');pk.write_text(t,encoding='utf8')
for name in ['polish_adjusted_figures.py','package_adjusted_analysis.py']:
 shutil.copy2(B/'tmp'/name,O/'Analysis/Authoring_provenance'/name)
for i in range(1,6):
 pdf=pdfium.PdfDocument(O/f'Figures/Fig.{i}.pdf')
 assert len(pdf)==1
 pg=pdf[0];bmp=pg.render(scale=1.6);bmp.to_pil().save(Q/f'Final_Figure_{i}.png');bmp.close();pg.close();pdf.close()
print('Clarified',n,'supplementary captions and rasterized five final figures')
