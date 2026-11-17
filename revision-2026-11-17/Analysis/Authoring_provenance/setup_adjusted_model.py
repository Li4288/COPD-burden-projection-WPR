from pathlib import Path
import shutil

B=Path.cwd(); A=B/'output/JTD_innovation_followup_20261110'
O=B/'output/JTD_adjusted_model_revision_20261110'; W=O/'Analysis/Working'
W.mkdir(parents=True,exist_ok=True)
kit=W/'ARIMAX32_code'
shutil.copytree(B/'output/JTD_original_structure/ARIMAX32_code',kit,dirs_exist_ok=True)
supp=W/'Supplement_32';supp.mkdir(exist_ok=True)
for name in ['derived','code']:
 shutil.copytree(B/'output/JTD_original_structure/Supplement_32'/name,supp/name,dirs_exist_ok=True)
(supp/'cache').mkdir(exist_ok=True)
shutil.copy2(B/'output/JTD_original_structure/Supplement_32/cache/inset_boundaries.geojson',supp/'cache/inset_boundaries.geojson')
for name in ['displays.R','secondary.R','sensitivities.R']:
 text=(kit/'code'/name).read_text(encoding='utf8').replace("'../inputs/", "'ARIMAX32_code/inputs/")
 (W/name).write_text(text,encoding='utf8')
shutil.copy2(B/'tmp/run_innovation_followup.R',A/'run_innovation_followup.R')
shutil.copy2(B/'tmp/innovation_followup_plan.md',A/'assessment_plan.md')
print(W)
