from pathlib import Path
import shutil

b = Path.cwd()
src = b / 'output/JTD_adjusted_model_revision_20261110'
dst = b / 'output/JTD_review_response_strengthened_20261110'
if dst.exists():
    raise RuntimeError('Output already exists; do not overwrite this pass')
shutil.copytree(src, dst)
for name in ['SHA256SUMS.txt', 'final_document_validation.json', 'visual_review_record.json']:
    p = dst / name
    if p.exists():
        p.rename(p.with_name('prior_' + name))
out = dst / 'Analysis/Review_followup'
out.mkdir()
print(dst)
