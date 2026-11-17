from pathlib import Path
from docx import Document
p=Path('output/JTD_nonnegative_primary_revision_20261113/Review_package/Submission_documents/Response_Letter.docx');d=Document(p)
for q in d.paragraphs:
 if q.text.startswith('Methods, sparse-data reporting rule;'):
  q.text=q.text.replace('Tables S9–S10','Table S15')
 if q.text.startswith('Discussion, prevalence and detection; Supplementary Appendix'):
  q.text='Discussion, paragraph on the limits of prevalence and detection decomposition.'
d.save(p)
