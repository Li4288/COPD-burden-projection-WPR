from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement
from docx.shared import Pt

p=Path('output/JTD_long_horizon_validation_20261110/Revised_documents/Response_Letter.docx')
d=Document(p)
for z in list(d.paragraphs):
    if z.text.startswith('We have now added a separate interval-update diagnostic'):
        text=z.text.replace('We have now added a separate interval-update diagnostic for the revised model. We also assessed an exploratory interval update for the revised 1996-origin forecasts.','We added an exploratory interval update for the revised 1996-origin forecasts.')
        marker=' The interval-update multipliers were '
        first,second=text.split(marker,1);z.text=first
        e=OxmlElement('w:p');z._p.addnext(e);n=Paragraph(e,z._parent);n.style='Normal';n.paragraph_format.space_after=Pt(7);n.text='The interval-update multipliers were '+second
    elif z.text.startswith('Thank you for asking us to test the projection horizon directly.'):
        z.text=z.text.replace('We have added 27-, 23- and 20-year historical holdouts and an interval-update diagnostic (Tables S44–S47), in addition to the existing 1–13-year profiles. We added historical projections from training cutoffs in 1996, 2000 and 2003, giving 27-, 23- and 20-year holdouts through 2023.','We added historical projections from training cutoffs in 1996, 2000 and 2003, giving 27-, 23- and 20-year holdouts through 2023. We also added an interval-update diagnostic (Tables S44–S47), alongside the existing 1–13-year profiles.')
    elif z.text.startswith('Methods, forecasting specification and validation; Results, Model validation and sensitivity analyses;'):
        z.text=z.text.replace('S31–S42','S31–S47')
    elif z.text.startswith('Tables S23–S30 retain the original'):
        z.text=z.text.replace('S41–S43 add the horizon profiles and pollution-exposure projections.','S41–S43 add the horizon profiles and pollution-exposure projections; S44–S47 report the 20–27-year stress tests and interval-update diagnostics.')
    elif z.text.startswith('Main figure legends; Supplementary Appendix; Figures S1–S17;'):
        z.text='Main figure legends; Supplementary Appendix; Figures S1–S17; Tables S1–S47, including the separate S41–S43 and S44–S47 documents.'
    elif z.text.startswith('The main simulation seeds are 3221–3223.'):
        z.text+=' The new regional endpoint simulation seeds use 20261112 plus the training cutoff, an outcome-specific offset and the assumed error correlation; the exact rule is in Long_horizon/long_horizon_additional_diagnostics.R. The new point forecasts and interval-update factors are deterministic.'
d.save(p)
