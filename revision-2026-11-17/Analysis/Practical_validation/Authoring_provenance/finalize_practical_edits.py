from pathlib import Path
from docx import Document

B=Path.cwd(); O=B/'output/JTD_practical_validation_20261112'
p=O/'Revised_documents/Response_Letter.docx';d=Document(p)
for x in d.paragraphs:
    if x.text.startswith('Main figure legends; Supplementary Appendix; Figures S1–S17; Tables S1–S47'):
        x.text='Main figure legends; Supplementary Appendix; Figures S1–S17; Tables S1–S50, including the separate S41–S43, S44–S47 and S48–S50 documents.'
    if x.text.startswith('The main simulation seeds are 3221–3223.'):
        x.add_run(' The added seven-year assessment and prior-error interval construction are deterministic. Practical_validation/practical_validation.R, its analysis plan and session information accompany all 52,224 fits and 456,960 held-out prediction rows.')
d.save(p)
p=O/'Analysis/Practical_validation/practical_validation.R';s=p.read_text(encoding='utf8')
s=s.replace('# Run from the new Analysis directory, supplying the previous package Analysis path.','# Run from this package Analysis directory. An optional first argument overrides the local input directory.')
s=s.replace("else '../../JTD_long_horizon_validation_20261110/Analysis'","else '.'")
p.write_text(s,encoding='utf8')
print('Final cross-references, reproducibility statement and portable R input path updated.')
