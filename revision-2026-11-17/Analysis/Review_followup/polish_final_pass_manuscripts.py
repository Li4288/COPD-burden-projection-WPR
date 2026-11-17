from pathlib import Path
from docx import Document
from docx.shared import RGBColor
import shutil
root=Path.cwd()/'output/JTD_review_response_strengthened_20261110'
new1='In 2019–2023, the revised model’s population-weighted RMSE was 16.59 for deaths, 196.18 for DALYs, 218.91 for prevalence and 15.59 for incidence, in rates per 100,000. Each was lower than the original model, ARIMA and ETS; drift had lower error for deaths and DALYs (Table S5). Across 2011–2023, revised wRMSE was 85.34, 1053.58, 788.62 and 55.57, respectively (Tables S36–S40). Population-weighted interval coverage in 2019–2023 was 68.9%, 73.8%, 76.9% and 77.5%; across 2011–2023 it was 32.9%, 38.8%, 11.5% and 15.3%, all below the nominal 95%.'
new2='Descriptive location-bootstrap comparisons did not establish consistent superiority over simpler models. Alternative-model projections are reported alongside the main conditional scenario results (Tables S19–S21 and S31–S40).'
for name in ['Revised_Manuscript.docx','Revised_Manuscript_marked.docx']:
    d=Document(root/'Revised_documents'/name);is_marked='marked' in name;found=0
    # Replace the first model-choice paragraph (Results), retaining the more
    # detailed rationale in the Discussion.
    replaced_choice=False
    for p in d.paragraphs:
        if p.text.startswith('For deaths, pooled 2019–2023 population-weighted RMSE'):
            p.text=new1;found+=1
            for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000' if is_marked else '000000')
        elif p.text.startswith('We use the revised model as the common reference') and not replaced_choice:
            p.text=new2;found+=1;replaced_choice=True
            for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000' if is_marked else '000000')
    assert found==2
    major={'Abstract','Introduction','Methods','Results','Discussion','References','Figure legends'}
    for p in d.paragraphs:
        for br in p._p.xpath('.//w:br[@w:type="page"]'):br.getparent().remove(br)
        p.paragraph_format.page_break_before=p.text in major and p.text!='Abstract'
        if p.style.name.startswith(('Heading','Title','Subtitle')):
            for run in p.runs:run.font.color.rgb=RGBColor(0,0,0)
    d.save(root/'Revised_documents'/name)
for n in ['strengthen_final_response.py','polish_final_pass_manuscripts.py']:
    shutil.copy2(Path('tmp')/n,root/'Analysis/Review_followup'/n)
