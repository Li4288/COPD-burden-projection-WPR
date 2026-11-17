from pathlib import Path
from copy import deepcopy
import csv, json, re, shutil
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

B=Path.cwd(); OLD=B/'output/JTD_adjusted_model_revision_20261110'; O=B/'output/JTD_review_response_strengthened_20261110'
R=O/'Revised_documents'; A=O/'Analysis/Review_followup'
def rows(name):
    return list(csv.DictReader((A/name).open(encoding='utf-8-sig',newline='')))
def num(x,n=1): return f'{float(x):,.{n}f}'
def para(d,t,style=None):
    p=d.add_paragraph(t,style);p.paragraph_format.space_after=Pt(7)
    p.paragraph_format.widow_control=True
    if t:
        prev=p._p.getprevious()
        while prev is not None and prev.tag==qn('w:p') and not ''.join(prev.xpath('.//w:t/text()')):
            prev=prev.getprevious()
        if prev is not None and prev.tag==qn('w:tbl'):p.paragraph_format.space_before=Pt(8)
    return p
def plain(p,t,red=False):
    p.text=t
    for run in p.runs:run.font.color.rgb=RGBColor.from_string('C00000' if red else '000000')
def base_doc(source):
    d=Document(source)
    for el in list(d.element.body):
        if el.tag!=qn('w:sectPr'): d.element.body.remove(el)
    for s in d.sections:
        ln=s._sectPr.find(qn('w:lnNumType'))
        if ln is not None:s._sectPr.remove(ln)
    return d
def table(d,headers,data,widths=None):
    t=d.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    if widths is None:widths=[6.35/len(headers)]*len(headers)
    for c,w in zip(t.columns,widths):c.width=Inches(w)
    pr=t._tbl.tblPr
    borders=OxmlElement('w:tblBorders')
    for side in ['top','left','bottom','right','insideH','insideV']:
        e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
    pr.append(borders)
    for i,vals in enumerate([headers]+data):
        cells=t.rows[0].cells if i==0 else t.add_row().cells
        for j,(c,v,w) in enumerate(zip(cells,vals,widths)):
            c.width=Inches(w);c.text=str(v);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cp=c._tc.get_or_add_tcPr();shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'DCE6F1' if i==0 else ('F4F6F8' if i%2==0 else 'FFFFFF'));cp.append(shade)
            margins=OxmlElement('w:tcMar')
            for side in ['top','left','bottom','right']:
                e=OxmlElement('w:'+side);e.set(qn('w:w'),'70');e.set(qn('w:type'),'dxa');margins.append(e)
            cp.append(margins)
            for p in c.paragraphs:
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT if j==0 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after=Pt(0);p.paragraph_format.space_before=Pt(0);p.paragraph_format.line_spacing=1.0
                for run in p.runs:run.font.size=Pt(9.5);run.font.bold=(i==0);run.font.color.rgb=RGBColor(0,0,0)
        if i==0:
            repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
    para(d,'')
    return t

# Derive all new response numbers directly from the retained numerical outputs.
poll=rows('additional_exposure_2050_sensitivity.csv')
checks=rows('additional_exposure_plausibility.csv')
diag=rows('additional_exposure_fit_diagnostics.csv')
fallback_counts={m:sum(x['model']==m and x['fallback']=='TRUE' for x in diag) for m in ['risk4_pm','risk4_hap','risk6']}
fallback_note=f"Among 3,400 fits per added-exposure specification, drift fallbacks occurred in {fallback_counts['risk4_pm']} ambient-PM fits, {fallback_counts['risk4_hap']} household-air-pollution fits and {fallback_counts['risk6']} joint-addition fits. All strata were retained."
low=(A/'low_SDI_definition.txt').read_text(encoding='utf8').strip().splitlines()[1:]
def pv(scope,outcome,model):return next(x for x in poll if x['scope']==scope and x['outcome']==outcome and x['model']==model)
pollution_detail=[]
for scope,label in [('25 matched locations','the 25 matched locations'),('SDI below 0.5','the four matched locations with SDI below 0.5 in 2023 (Cambodia, Papua New Guinea, Solomon Islands and Vanuatu)')]:
    ref=pv(scope,'Deaths','risk4')
    vals=[]
    for md,label2 in [('risk4_pm','ambient particulate matter'),('risk4_hap','household air pollution'),('risk6','both additional exposures')]:
        r=pv(scope,'Deaths',md);vals.append(f"{num(r['count'],0)} after adding {label2} ({float(r['percent_change']):+.1f}%)")
    pollution_detail.append(f"For {label}, the 2050 reference mortality total was {num(ref['count'],0)} with four risks, compared with "+'; '.join(vals)+'.')
invalid=sum(int(x['above_population'] or 0) for x in checks if x['above_population'] not in ['NA',''])
nonfinite=sum(int(x['nonfinite']) for x in checks)
pollution_validity=(f"The extra-exposure variants produced {invalid:,} death/prevalence forecast rows above the population bound and {nonfinite:,} non-finite rows across all 27 projection years. We retain these failures in the numerical supplement; the associated projection contrasts are diagnostics of extrapolation sensitivity, not plausible alternative burden estimates." if invalid or nonfinite else "All extra-exposure projection centers were finite and nonnegative, and death and prevalence rates stayed within the population bound. Passing these checks does not establish their long-range accuracy.")
pollution_reply=[
    'Thank you for asking us to quantify the effect of the omitted exposures. We have added a projection sensitivity, in addition to the temporal validation already reported. Ambient particulate matter and household air pollution were available in 25 locations. We added each as a separate logit-SEV predictor, and added both together in a third specification. Every variant used its own training fit and final training-year innovation, the same four-risk index and SDI paths, and the same population assumptions.',
    *pollution_detail,
    'Table S43 reports counts and changes for all four outcomes, with the reference restricted to the same locations. The low-SDI group is defined explicitly as SDI <0.5 in 2023; it does not represent every low-resource setting. '+pollution_validity,
    'These are differences between refitted predictive specifications. They include changes in fitted coefficients and are not exposure-specific attributable burdens. We cannot identify the direction or magnitude of causal omission bias from these inputs. The 25-location 2019–2023 comparison remains in Table S11: mortality wRMSE was 16.59 with four risks, 17.75 after adding ambient particulate matter and 25.95 after adding household air pollution. The joint-addition future sensitivity has not established superior predictive accuracy. We therefore retain the common four-risk model and state the geographic and causal limits of that choice.'
]
changes={
'Comment 2': 'Methods, Sensitivity analyses; Results, Sensitivity of future projections; Supplementary Appendix, Additional exposures and auxiliary models; Tables S11 and S43; numerical exposure sensitivity files.',
'Question 1': 'Methods, Sensitivity analyses; Results, Sensitivity of future projections; Supplementary Appendix, Additional exposures and auxiliary models; Tables S11 and S43.',
}
replacement={'Comment 2':pollution_reply,'Question 1':pollution_reply}
replacement['Comment 3']=[
    'Thank you for raising this concern. The original description of the multiplicative scalar as a joint causal PAF was not justified. We have withdrawn that interpretation throughout the manuscript. The scalar is now an empirical exposure index in a predictive regression; SDI is a contextual predictor rather than an attributable exposure.',
    'We report all ten pairwise correlations among the four SEVs and SDI within location, sex and age across all 32 study locations, for annual levels and first differences. These describe population time series. They do not supply individual joint exposure distributions: SEV is a risk-weighted exposure measure, not binary exposure prevalence. Correlation of time trends, individual co-exposure, biological interaction and mediation are different quantities.',
    'We also tested separate exposure terms and a smoking × occupation product using the original unmodified forecasting specification (Tables S23–S26). The product did not consistently improve validation and produced implausible extrapolations in Palau. These analyses assess predictive structure and cannot be relabeled as corrected PAFs.',
    'Public NHANES data provide a separate methodological example with 7,095 US adults and two exposures. Holding the outcome model and exposure marginals fixed, the independent-minus-dependent fraction difference with the product term was −0.176 percentage points (95% bootstrap interval −0.572 to 0.083). At the same observed endpoint burden, this corresponds to −35.7 airflow-obstruction cases per 100,000 (−117.2 to 17.7). The interval includes both directions. These estimates concern US prebronchodilator airflow obstruction and cannot be transferred to national COPD deaths or DALYs (Tables S27–S28).',
    'The requested corrected four-risk national PAF and its absolute causal bias remain unidentified from the study inputs. Compatible joint exposure distributions, outcome-specific combined-risk functions, mediation assumptions and a counterfactual are needed. Public individual data or sufficiently detailed aggregate joint-exposure tables could support such an analysis; private data are not inherently required. We have removed the unsupported attribution claim rather than treating an assumed correlation or a predictive product term as an estimated causal correction.'
]
changes['Comment 3']='Methods, exposure index and Exposure dependence and predictor structure; Discussion, limitations; Supplementary Appendix; Tables S23–S28; ecological correlation files.'
replacement['Comment 4']=[
    'Thank you for asking us to show the algebra and test the contribution of the exposure index. The editable equations now give the full chain z = log(y/S) = log(y) − log(S), followed by log(y) = z + log(S). For a fixed regression specification in which log(S) is a predictor, reconstruction adds it once and changes its coefficient from γ to γ + 1. This identity does not justify a causal interpretation of S.',
    'The current model directly regresses the outcome on log(S) and SDI. It does not first remove risk burden and then apply a second risk adjustment. We fitted prevalence separately on the logit scale; the log-rate identity is not presented as an identity for logit prevalence. The additional innovation adjustment is applied once on the fitted link scale after the ARIMAX forecast.',
    'We reran the index-removal comparison with the same innovation procedure applied to both models, using each model’s own training innovation. In 2019–2023, mortality wRMSE was 16.59 with the index and 15.66 for SDI alone. The index also gave slightly higher DALY error but lower prevalence and incidence errors (Table S16). Thus, it did not improve accuracy for every outcome.',
    'The corresponding 2050 mortality totals were 2.419 million with the index and 2.566 million without it. We retain the exposure predictors to examine conditional exposure paths and report the mixed ablation results. We no longer use the transformation or its fit as evidence of a joint PAF or a general accuracy advantage.'
]
changes['Comment 4']='Methods, Projection of risk exposures and construction of the exposure index and ARIMAX projection of COPD burden rates; Table S16; original unmodified comparisons in Tables S23–S26.'
replacement['Comment 6']=[
    'Thank you for identifying the uncertainty that was missing from our interpretation. All future ranges are now labeled nominal 95% conditional model prediction intervals. They condition on fitted coefficients, the added training innovation, GBD estimates, population and future SDI/exposure paths. They are not comprehensive uncertainty intervals.',
    'The validation shows that relabeling alone does not establish calibration. Population-weighted coverage in 2019–2023 was 68.9%, 73.8%, 76.9% and 77.5% for deaths, DALYs, prevalence and incidence, respectively. Across 2011–2023 it was 32.9%, 38.8%, 11.5% and 15.3%. We report this undercoverage in the Abstract, Results and Discussion, and do not claim 95% empirical coverage or calibrated uncertainty in 2050.',
    'Regional ranges are obtained by aggregating simulated stratum counts before taking quantiles. The main simulation assumes independent stratum errors; endpoint sensitivities consider assumed error correlations of 0, 0.5 and 1. These do not propagate GBD posterior, coefficient, scenario or model-selection uncertainty. The added training innovation is fixed in these simulations, so its estimation uncertainty is also omitted.',
    'The earlier widening exercise in Tables S29–S30 belongs to the unmodified model. Its factors are not transferred to the revised model or used to imply a validated 27-year interval. We retain the conditional ranges to describe uncertainty within the stated model and explicitly limit their planning interpretation.'
]
changes['Comment 6']='Abstract; Methods, conditional intervals and validation; Results; Discussion; Table 1 and figure legends; Tables S4–S7, S29–S30 and S36–S42.'
replacement['Comment 7']=[
    'Thank you for asking us to distinguish descriptive period comparisons from a breakpoint analysis. The three windows were chosen in advance for description. We now call their summary a geometric average annual percentage change and give the endpoint formula, using 9, 4 and 7 elapsed years. The same annualization is applied to every location.',
    'We have not performed a Joinpoint permutation analysis and do not report tested joinpoints. The 2019 boundary is therefore a chosen comparison boundary, not an estimated structural change. We removed interpretations that attribute the change to COVID-19 or imply a detected pandemic breakpoint. The Abstract and figure legends identify the historical comparisons as descriptive and the final period as a conditional projection.'
]
changes['Comment 7']='Abstract; Methods, Temporal trend analysis using AAPC; Results, Temporal patterns; Figure 5; Table S2.'
replacement['Comment 8']=[
    'Thank you for asking us to compare additional benchmarks and assess calibration. We now report ARIMA, ETS, drift and a restricted Foreman-style mortality comparator alongside the original and revised ARIMAX models. All scored comparisons use the same held-out outcomes, strata and population weights.',
    'The revised forecast adds the final training-year one-step innovation to the original ARIMAX forecast on its fitted link scale, once at every future horizon and under every covariate scenario within a stratum. This innovation uses training outcomes only. ARIMA already accounts for historical errors; the additional offset is an empirical model modification. We developed it after seeing the initial validation and report it as exploratory.',
    '__BENCHMARK_TABLE__',
    'In pooled 2019–2023 evaluation, the revised model had lower wRMSE than the original, ARIMA and ETS for all four outcomes. Drift remained slightly better for deaths and DALYs. Across four five-year origins, 14 of 16 outcome comparisons improved over the original. Pooled 13-year improvements were smaller: deaths 88.19 to 85.34, DALYs 1074.68 to 1053.58, prevalence 805.43 to 788.62 and incidence 56.44 to 55.57 (Tables S36–S40).',
    'The restricted Foreman-style mortality comparator had wRMSE 19.23 in 2019–2023 and 93.28 in 2011–2023, versus 16.59 and 85.34 for the revised model. Its five-year coverage was higher, 80.6% versus 68.9%. It omits parts of the full GBD input and modeling system and is not a reproduction of official GBD forecasting. We do not claim superiority over the full GBD approach (Table S17).',
    'We report empirical coverage as well as error. Revised five-year population-weighted coverage was 68.9%, 73.8%, 76.9% and 77.5% for the four outcomes, all below 95%; longer-horizon coverage was worse overall. Descriptive location-bootstrap contrasts do not establish consistent superiority. The original 18-candidate development rule selected ETS overall and ridge variants among covariate models, not the later innovation adjustment. Those results remain fully available (Tables S31–S35).',
    'Our model choice therefore concerns the study’s conditional exposure/SDI comparisons. We retain the revised ARIMAX model as a common scenario specification because it represents those predictors and improves overall on the original across the assessed windows. We report alternative-model future totals alongside it and do not designate it the best general forecast of realized burden. Neither the error improvement nor the later assessment makes the reused evaluation data an untouched test set.'
]
changes['Comment 8']='Methods, forecasting specification and validation; Results, Model validation and sensitivity analyses; Discussion; Tables S4–S8, S16–S22 and S31–S42; alternative-model projections and numerical files.'
replacement['Comment 19']=[
    'Thank you for asking us to define the geography precisely. We now list all 32 included locations and provide a crosswalk of source names, official IDs and exclusions. The scope is fixed to the WHO regional list after Indonesia’s 2025 transfer; the historical series use this fixed set rather than changing membership over time. We refer to included locations and do not equate the GBD units with the number of WHO member states.',
    'China and Taiwan are separate entries in the GBD hierarchy; the study follows direct matches to the selected WHO list. Hong Kong SAR and Macao SAR were not added as separate series. The hierarchy alone does not verify their inclusion within the China burden series. Future populations are anchored to the source burden denominator in 2023, but this does not prove geographic consistency of subsequent growth assumptions.',
    'We retain the China population-boundary sensitivity and state that it changes only the demographic growth component. It does not settle the source burden boundary. Exact alignment of that boundary remains a limitation; we no longer present the sensitivity as resolving it.'
]
changes['Comment 19']='Methods, Data sources and processing; Discussion, limitations; geographic_crosswalk.csv and China population-boundary sensitivity.'
ssp_reply=[
    'Thank you for asking us to evaluate socioeconomic pathways. We now distinguish the SDI sensitivity from the SSP population sensitivity, because they answer different questions.',
    'With exposure and population held fixed, faster, reference and slower historical-slope SDI paths produce 2.414, 2.419 and 2.912 million deaths in 2050 across the 32 locations. The slower path is 20.40% above reference. For China the corresponding totals are 2.004, 2.004 and 2.478 million (Table S14). These are explicitly defined SDI sensitivities, not SSP-specific development paths.',
    'Holding the revised reference disease rates fixed, SSP1–SSP5 population projections yield 1.58–2.28 million deaths in China and 1.97–2.81 million in the regional hybrid. Twenty-three locations have matched SSP paths; nine retain common UN medium growth. Table S15 reports every SSP and outcome. These ranges isolate population assumptions and cannot be interpreted as complete SSP disease-burden scenarios.',
    'A full SSP analysis would jointly change population, SDI and every exposure using compatible paths for each SSP. That joint input system is not available in this analysis, and we have not completed the requested fully harmonized analysis. We label the partial sensitivities accordingly. The lower-exposure/faster-SDI fitted path also gives a higher death count than reference, illustrating that these unconstrained regression contrasts do not identify intervention benefits (Table S13).',
    'We assign no probability or preferential accuracy to the reference path. It provides a reproducible common baseline for comparing assumptions. We revised the planning discussion to emphasize increasing burden across evaluated models, model/scenario variation and the need to update projections as new data become available. A planner should not adopt the central path as a uniquely most likely forecast.'
]
replacement['Comment 20']=ssp_reply;replacement['Question 7']=ssp_reply
changes['Comment 20']=changes['Question 7']='Methods, Sensitivity analyses; Results, SDI and Sensitivity of future projections; Discussion; Tables S13–S15 and model-choice projection tables.'
replacement['Comment 21']=[
    'Thank you for asking us to make the baseline and precision clear. The Abstract now states the 2023 baseline and gives the revised percentage increases with nominal 95% conditional prediction ranges: deaths 101.3% (88.2%–120.1%), DALYs 61.5% (52.8%–73.9%), prevalence 91.5% (87.6%–96.4%) and incidence 86.1% (81.1%–94.3%). These ranges transform the same endpoint simulations as Table 1 while holding the 2023 denominator fixed; they are not comprehensive uncertainty intervals or evidence of calibrated long-range coverage.',
    'We also corrected the sex-specific summary. The revised model gives more female absolute deaths but more male DALYs. Comparisons using a common age distribution yield lower female death rates. The Abstract and Results now distinguish these quantities and avoid attributing the absolute difference to equal intrinsic risks.'
]
changes['Comment 21']='Abstract; Table 1; Results, Sex- and age-specific trends; Methods, interval construction; Review_followup/abstract_conditional_changes.csv.'
replacement['Comment 23']=[
    'Thank you for specifying the information needed for reproducibility. The review attachments now include the analysis inputs, revised scripts, scenario definitions, model diagnostics, package versions, seeds, forecast rows and numerical checks. They retain all candidate-model comparisons and unsuccessful alternatives. The new horizon and additional-exposure sensitivities have a separate portable script and input file; neither changes the main forecast.',
    'The main simulation seeds are 3221–3223. The descriptive location bootstrap uses 20261110, and paired scenario simulations use outcome/scenario seeds based on 20261111. The new horizon summaries and extra-exposure point forecasts are deterministic. The package records the sources and environments needed to rerun them.',
    'A tagged public release with a DOI has not yet been published. We state this explicitly in the Data Sharing Statement rather than presenting an older repository link as the archived revised analysis. The attached review package improves reproducibility but does not fulfill the requested public DOI requirement.'
]
changes['Comment 23']='Data Sharing Statement; Supplementary Appendix, Reproducibility and scope; Analysis/RUN_ANALYSES.md; scripts, inputs, session information and numerical audit files.'
replacement['Question 2']=[
    'Thank you for asking for the corrected fractions in China and Papua New Guinea. These two countries are reported separately because they are specified in your question; the ecological correlation analysis covers all 32 study locations.',
    'The median smoking–occupation correlations in annual levels were −0.493 in China and +0.700 in PNG; the first-difference correlations were −0.126 and −0.010. These are correlations between population SEV series, not individual exposure probabilities. Their signs cannot determine whether a four-risk causal PAF is overestimated or underestimated. SDI is a contextual covariate, not another attributable exposure.',
    'Our original unmodified index-versus-product comparison gave China 2,067,706 versus 1,557,166 deaths in 2050 and PNG 9,191 versus 10,644. These are predictive specification contrasts, not corrected attributable deaths. They are retained with that label in Tables S23–S26, alongside the product model’s extrapolation failures. They do not belong to the revised main forecast and are not used to infer national attribution bias.',
    'The public NHANES example demonstrates a dependence comparison with an individual joint distribution, but concerns two exposures and US airflow obstruction. It cannot supply China’s or PNG’s four-risk COPD PAF. Compatible national joint distributions and endpoint-specific risk/mediation assumptions remain missing. We therefore cannot give validated corrected fractions or an absolute causal bias direction for either country. We have withdrawn the original joint-PAF claim and made this unmet request explicit.'
]
changes['Question 2']='Methods, exposure index and Exposure dependence and predictor structure; Discussion; Tables S23–S28; correlation files and external benchmark documentation.'
replacement['Question 3']=[
    'Thank you for asking when the projections cease to be sufficiently informative. We now report the complete 1–13-year error profile, separate years 1–5 from years 6–13, and add a scale-relative description of error (Tables S36–S42). The 2010-origin validation remains limited to 13 years; there is no 27-year holdout.',
    'For each horizon, normalized wRMSE is 100 times population-weighted rate RMSE divided by the population-weighted mean held-out GBD rate in that same year. Table S41 also reports relative absolute error, signed aggregate bias and empirical coverage. This avoids interpreting the same absolute RMSE as equally consequential across outcomes. The targets are retrospective GBD estimates, not independent surveillance observations. The metric summarizes stratum-rate errors and is not a prediction interval for the regional total.',
    'For illustration, at a 20% normalized-wRMSE reference, the 2010-origin forecast first exceeds that level in year 2 for deaths and DALYs, year 8 for prevalence and year 9 for incidence, and remains above it through year 13. At year 13, normalized wRMSE is 159.3%, 104.7%, 30.7% and 24.9%, respectively. Table S42 gives the 10%, 20% and 30% crossings, including thresholds not reached. These descriptive cutoffs were chosen during revision; they are not validated clinical or planning utility thresholds.',
    'There is therefore no defensible universal year at which a point estimate becomes uninformative. That judgment requires a specified decision and acceptable error. The profiles show substantial horizon dependence and do not support precise 2050 forecasting. Population-weighted nominal-95% coverage over the 13 years was only 32.9%, 38.8%, 11.5% and 15.3% for the four outcomes. A smaller point RMSE does not remedy this undercoverage.',
    'The adjustment was developed after the initial validation was inspected, and the original candidate-selection rule did not select it. The evaluation is exploratory and reuses a retrospective GBD release. The revised text therefore presents 2050 as a conditional scenario horizon for comparing demographic and covariate assumptions, with alternative-model totals, rather than a horizon with established predictive accuracy or calibrated uncertainty.'
]
changes['Question 3']='Methods, Framework validation and performance assessment; Results, Model validation; Discussion, limitations; Supplementary Appendix; Tables S36–S42 and numerical horizon profiles.'
replacement['Question 6']=[
    'Thank you for asking us to separate disease onset, survival and detection. Annual aggregate prevalence, incidence and deaths are insufficient to identify those contributions. Changes in prevalence also depend on remission, migration, case definitions and ascertainment; COPD deaths alone do not supply all-cause mortality among people with COPD. Applying a simple prevalence-balance identity to these totals would therefore not identify diagnostic effects.',
    'Quantifying the share due to spirometry would require compatible longitudinal disease transitions and information on testing and detection over time. Those inputs are not part of this study. We cannot report a numerical detection share or an onset/survival/detection decomposition. We removed interpretations that treat increased recognition as an observed explanation and retain it only as a possible mechanism supported by case-finding literature.'
]
changes['Question 6']='Discussion, prevalence and detection; Supplementary Appendix, Limits of the prevalence interpretation.'
replacement['Question 8']=[
    'Thank you for asking for an explicit suppression rule. We corrected the original Fiji–Niue location-label mismatch using names and official IDs. Their corrected 2023 estimates are approximately 190.50 and 0.80 deaths, respectively.',
    'We suppress individual future counts for the small locations named in your comment and for locations with fewer than 20 estimated adult COPD deaths in 2023. The resulting nine locations are American Samoa, Cook Islands, Marshall Islands, Nauru, Niue, Northern Mariana Islands, Palau, Tokelau and Tuvalu. They are excluded before all displayed rankings and pooled for count trajectories, but still contribute to the regional total.',
    'The threshold is a reporting safeguard chosen during revision, not a validated population-size cutoff or proof that all other forecasts are reliable. Estimated death counts also do not measure the quantity or quality of underlying source data. We state these limits and retain unpooled output only for reproducibility, without interpreting it as reliable individual forecasts.'
]
changes['Question 8']='Methods, sparse-data reporting rule; Results, National trends; Table 1; Figure 3; Figures S11 and S14–S16; Tables S9–S10; Supplementary Appendix.'
replacement['Comment 22']=[
    'Thank you for the wording and display suggestions. We use American “age-standardized” consistently. The main figures, supplementary figures, Table 1 and Tables S1–S22 use the revised ARIMAX forecast. Legends identify outcomes, units, population scope and historical versus projected years.',
    'Tables S23–S30 retain the original unmodified-model dependence and interval analyses, explicitly labeled. Tables S31–S35 report all original candidate models, S36–S40 report the revised-model assessment, and S41–S43 add the horizon profiles and pollution-exposure projections. The supplementary figure document contains S1–S17. Sparse-data locations are excluded before displayed rankings, and individual future counts remain suppressed.'
]
changes['Comment 22']='Main figure legends; Supplementary Appendix; Figures S1–S17; Tables S1–S43, including the new S41–S43 document.'

source=Document(OLD/'Revised_documents/Response_Letter.docx')
sections=[];current=None;part=None
for p in source.paragraphs:
    t=p.text.strip()
    m=re.match(r'^(Comment|Question) (\d+):',t)
    if m:
        if current:sections.append(current)
        current={'key':m[1]+' '+m[2],'heading':t,'question':[],'reply':[],'changes':[]};part='question'
    elif current:
        if t=='Response':part='reply'
        elif t=='Changes in the manuscript':part='changes'
        elif t:current[part].append(t)
if current:sections.append(current)
assert len(sections)==31
d=base_doc(OLD/'Revised_documents/Response_Letter.docx')
para(d,'Response to the editor and reviewers','Title')
para(d,'Manuscript JTD-2026-3221')
para(d,'Dear Editor and Reviewers,')
para(d,'On behalf of all authors, thank you for reviewing our manuscript, “Future burden of chronic obstructive pulmonary disease in the Western Pacific Region by 2050.” We have revised the manuscript and added analyses in response to your comments. Changes are shown in red in the marked manuscript.')
para(d,'The revision reports the full model comparisons and interval coverage, clarifies the exposure index, and adds horizon-specific error summaries and additional pollution-exposure projections. We have narrowed interpretations where the data do not identify causal attribution or reliable long-range prediction. The responses below distinguish completed analyses from requests that remain unresolved and give section and table locations in the revised files.')
for sec in sections:
    d.add_page_break();p=para(d,sec['heading'],'Heading 1')
    for t in sec['question']:
        p=para(d,t)
        for r in p.runs:r.italic=True
    para(d,'Response','Heading 2')
    for t in replacement.get(sec['key'],sec['reply']):
        if t=='__BENCHMARK_TABLE__':
            para(d,'Pooled 2019–2023 population-weighted RMSE per 100,000')
            table(d,['Outcome','Original','Revised','ARIMA','ETS','Drift'],[
                ['Deaths','31.49','16.59','18.19','22.95','15.69'],
                ['DALYs','408.19','196.18','213.05','262.57','191.38'],
                ['Prevalence','428.15','218.91','342.49','284.76','265.28'],
                ['Incidence','19.46','15.59','17.07','20.83','17.53']], [1.25,1.02,1.02,1.02,1.02,1.02])
        else:para(d,t)
    para(d,'Changes in the manuscript','Heading 2')
    for t in ([changes[sec['key']]] if sec['key'] in changes else sec['changes']):para(d,t)
d.save(R/'Response_Letter.docx')

# Update the manuscript consistently without altering equations or numerical forecasts.
mp=Document(OLD/'Revised_documents/Revised_Manuscript.docx')
updates={
    1:'Background: We examined future chronic obstructive pulmonary disease (COPD) burden among adults aged 15 years and older in 32 Western Pacific locations through 2050.',
    2:'Methods: GBD 2023 estimates informed conditional ARIMAX projections of mortality, DALYs, prevalence and incidence. The revised model used an exposure index, SDI and a final training-year innovation adjustment. We compared retrospective errors, interval coverage, alternative models and covariate scenarios.',
    3:'Results: Relative to 2023, reference deaths increased by 101.3% (nominal 95% conditional prediction range, 88.2%–120.1%); corresponding increases were 61.5% (52.8%–73.9%) for DALYs, 91.5% (87.6%–96.4%) for prevalence and 86.1% (81.1%–94.3%) for incidence. Adults aged 75 years or older accounted for 87% of deaths and 72% of DALYs. Female deaths exceeded male deaths; male DALYs were higher. Revised five-year errors were lower than the original model’s for all outcomes. Interval coverage remained substantially below 95%. Adding both pollution predictors lowered 2050 deaths by 27.1% in matched locations.',
    4:'Conclusions: Absolute burden increased across evaluated model specifications. The estimates are conditional scenarios, with magnitudes sensitive to model and input assumptions. Retrospective validation does not establish reliable 27-year prediction or causal effects of exposure reduction or COVID-19. Historical period comparisons are descriptive.',
    88:'In 2019–2023, the revised model’s population-weighted RMSE was 16.59 for deaths, 196.18 for DALYs, 218.91 for prevalence and 15.59 for incidence, in rates per 100,000. Each was lower than the original model, ARIMA and ETS; drift had lower error for deaths and DALYs (Table S5). Across 2011–2023, revised wRMSE was 85.34, 1053.58, 788.62 and 55.57, respectively (Tables S36–S40). Population-weighted interval coverage in 2019–2023 was 68.9%, 73.8%, 76.9% and 77.5%; across 2011–2023 it was 32.9%, 38.8%, 11.5% and 15.3%, all below the nominal 95%.',
    91:'Descriptive location-bootstrap comparisons did not establish consistent superiority over simpler models. Alternative-model projections are reported alongside the main conditional scenario results (Tables S19–S21 and S31–S40).',
}
for i,t in updates.items():plain(mp.paragraphs[i],t)
changed_ids=set(updates)
def insert_after(p,t,red=False):
    el=OxmlElement('w:p');p._p.addnext(el)
    from docx.text.paragraph import Paragraph
    q=Paragraph(el,p._parent);q.style=p.style;q.paragraph_format.space_after=Pt(6);plain(q,t,red);return q
new_methods='To describe error relative to outcome scale, we divided horizon-specific population-weighted RMSE by the population-weighted mean observed rate and multiplied by 100. We also report absolute error relative to the observed burden, signed aggregate bias and coverage. The 10%, 20% and 30% error references are descriptive choices made during revision, not validated utility thresholds. First and sustained crossings are reported without treating them as universal forecast expiry dates (Tables S41–S42).'
new_results='In the 2010-origin validation, normalized wRMSE first exceeded the descriptive 20% reference in year 2 for deaths and DALYs, year 8 for prevalence and year 9 for incidence, remaining above it through year 13. At year 13 the corresponding values were 159.3%, 104.7%, 30.7% and 24.9%. These scale-relative summaries concern stratum-rate errors and do not calibrate regional count intervals or establish a useful 27-year horizon (Tables S41–S42).'
poll_methods='We additionally refitted the 25-location pollution sensitivities through 2023 and projected each extra exposure from its own training history. Ambient particulate matter and household air pollution were included separately and jointly as additional logit-SEV predictors; each fit used its own final training innovation. Counts were compared with the revised four-risk reference on exactly the same locations and populations. We separately summarized the four matched locations with SDI <0.5 in 2023. These are predictive specification contrasts, not attributable burdens (Table S43).'
poll_result=' '.join(pollution_detail)+' '+pollution_validity+' These contrasts do not quantify causal omission bias or establish that the added-exposure models are more accurate (Table S43).'
anchors={58:[new_methods],65:[poll_methods],90:[new_results],96:[poll_result],101:[
    'Annual aggregate prevalence, incidence and COPD deaths cannot identify separate contributions from onset, survival, remission, migration and diagnostic ascertainment. We cannot quantify the share of increasing prevalence caused by greater spirometry use. The China population-boundary sensitivity also does not establish the geographic boundary of its source burden series.'
]}
# Use original paragraph objects so insertions do not invalidate source indices.
orig=list(mp.paragraphs)
for idx,vals in anchors.items():
    p=orig[idx]
    for t in vals:p=insert_after(p,t)
mp.save(R/'Revised_Manuscript.docx')
marked=Document(R/'Revised_Manuscript.docx')
# Preserve all earlier red paragraphs and mark this pass's changes red.
old_mark=Document(OLD/'Revised_documents/Revised_Manuscript_marked.docx')
old_red={p.text for p in old_mark.paragraphs if any(r.font.color.rgb and str(r.font.color.rgb).upper() not in ['000000','00000000'] for r in p.runs)}
new_text=set(updates.values())|{new_methods,new_results,poll_methods,poll_result}|set(anchors[101])
for p in marked.paragraphs:
    if p.text in old_red|new_text:
        for r in p.runs:r.font.color.rgb=RGBColor.from_string('C00000')
for doc in [mp,marked]:
    major={'Abstract','Introduction','Methods','Results','Discussion','References','Figure legends'}
    for p in doc.paragraphs:
        for br in p._p.xpath('.//w:br[@w:type="page"]'):br.getparent().remove(br)
        p.paragraph_format.page_break_before=p.text in major and p.text!='Abstract'
        if p.style.name.startswith(('Heading','Title','Subtitle')):
            for run in p.runs:run.font.color.rgb=RGBColor(0,0,0)
mp.save(R/'Revised_Manuscript.docx')
marked.save(R/'Revised_Manuscript_marked.docx')

# Update the existing methods appendix and add the new analysis definitions.
ap=Document(OLD/'Revised_documents/Supplementary_Appendix.docx')
for p in ap.paragraphs:
    if p.text.startswith('Corrected national four-risk PAFs,'):
        plain(p,'Corrected national four-risk PAFs, harmonized SSP input paths, calibrated long-range intervals and a tagged public code DOI remain unavailable. The additional analyses do not identify those quantities. Public data can support joint-PAF work when compatible joint distributions and risk functions exist; private data are not a prerequisite in principle.')
    if p.text.startswith('Table S41'):
        raise RuntimeError('Appendix already updated')
ap.add_page_break();para(ap,'Forecast error by horizon','Heading 1')
para(ap,new_methods)
para(ap,'For stratum i and forecast horizon h, population wᵢₕ is the weight. The numerator is sqrt[Σᵢ wᵢₕ(ŷᵢₕ − yᵢₕ)² / Σᵢ wᵢₕ]. The denominator is Σᵢ wᵢₕyᵢₕ / Σᵢ wᵢₕ. Their ratio times 100 is normalized wRMSE. Relative absolute error is 100 × Σᵢ wᵢₕ|ŷᵢₕ − yᵢₕ| / Σᵢ wᵢₕyᵢₕ. Signed aggregate bias replaces the absolute difference with the signed difference. These summaries use the held-out populations, consistent with the original rate-validation weights. Observed values denote held-out retrospective GBD estimates rather than independent surveillance observations.')
para(ap,'The first crossing is the earliest tested horizon strictly exceeding a specified reference. The sustained crossing is the earliest horizon from which all remaining tested horizons exceed it. The 2010 origin supplies one realization at each of 13 horizons. These are retrospective descriptive results from the same GBD release; the cutoffs were introduced in revision and are not independent validation or decision-theoretic thresholds.')
para(ap,new_results)
para(ap,'The normalized RMSE can exceed 100%, because squared stratum-rate errors are compared with a population-weighted mean rate. It is not a regional percentage count error, and it is not a population-weighted mean of stratum percentage errors. Table S41 reports the relative absolute error and signed aggregate bias separately to make those distinctions visible.')
para(ap,'Additional pollution exposure projections','Heading 1')
para(ap,poll_methods)
para(ap,'The 25 matched locations and their 2023 SDI values are listed in the numerical attachment. The SDI <0.5 subset comprises Cambodia, Papua New Guinea, Solomon Islands and Vanuatu. The cutoff was defined for this descriptive sensitivity before the added future fits; the subset is not a representative sample of all low-SDI settings.')
para(ap,poll_result)
para(ap,fallback_note)
para(ap,'The joint variant adds both logit-SEV predictors to the original four-risk index and SDI. It does not reconstruct a six-risk causal PAF. Exposure paths use the same ten-year half-life extrapolation, ARIMA search and drift fallback as the main analysis. Differences reflect both new covariates and refitted coefficients. All 27 forecast years, fit diagnostics and population-bound checks are retained. No model was chosen by these new future totals.')
para(ap,'Percentage changes and their conditional ranges','Heading 1')
para(ap,'For the Abstract, the percentage increase is 100 × (N₂₀₅₀/N₂₀₂₃ − 1). The lower and upper ranges substitute the conditional lower and upper endpoint counts from Table 1 while keeping the 2023 count fixed. This monotone transformation uses the same simulations; it adds no source-data uncertainty or long-horizon calibration. These ranges must retain the conditional label.')
para(ap,'Interpreting joint exposure information','Heading 1')
para(ap,'An individual joint-exposure distribution can sometimes be obtained from public survey microdata or detailed aggregate cross-tabulations. Access to private data is not inherently necessary. Compatibility with the target population, age/sex groups, exposure definitions and outcome-specific risk functions remains essential. Marginal SEVs and ecological time correlations alone do not identify the requested national joint PAF. Co-exposure dependence, effect modification and mediation must be specified separately.')
ap.save(R/'Supplementary_Appendix.docx')

# New numerical tables, with one outcome or scope per page for readable rows.
td=base_doc(OLD/'Revised_documents/Revised_Model_Assessment_Tables_S36-S40.docx')
for s in td.sections:s.left_margin=Inches(.85);s.right_margin=Inches(.85)
para(td,'Additional forecast horizon and exposure assessments','Title')
para(td,'Tables S41 to S43','Subtitle')
para(td,'These analyses describe remaining forecast limitations and sensitivity to added pollution predictors. They supplement the revised main model and do not provide causal PAFs or calibrated 2050 uncertainty.')
hr=rows('horizon_scaled_errors.csv')
for k,outcome in enumerate(['Deaths','DALYs','Prevalence','Incidence']):
    if k:td.add_page_break()
    para(td,'Table S41 '+outcome+' errors by forecast horizon','Heading 1')
    para(td,'Training through 2010; outcomes evaluated in 2011–2023. Each row contains 1,088 location–sex–age rates. RMSE and the observed mean are rates per 100,000.')
    vals=[x for x in hr if x['origin']=='2010' and x['outcome']==outcome]
    table(td,['Year ahead','Observed mean','wRMSE','Normalized RMSE %','Relative absolute error %','Signed bias %','Coverage %'],[
        [x['horizon'],num(x['observed_mean_rate']),num(x['wRMSE']),num(x['normalized_wRMSE_pct']),num(x['relative_absolute_error_pct']),num(x['signed_bias_pct']),num(x['coverage_pct'])] for x in vals
    ],[.55,.9,.8,1.0,1.15,.95,.85])
    para(td,'Normalized RMSE = 100 × population-weighted RMSE / population-weighted mean observed rate. Observed refers to held-out GBD estimates, not independent surveillance observations. Relative absolute error and signed bias divide the population-weighted absolute or signed error sum by the corresponding observed burden sum. Coverage is population-weighted empirical coverage of the nominal 95% conditional stratum intervals.')
    para(td,'Normalized RMSE can exceed 100% and is not the percentage error in the regional count. These quantities do not establish a clinical utility threshold or calibrate a 27-year forecast. Full results at all evaluated origins are supplied in horizon_scaled_errors.csv.')
td.add_page_break();para(td,'Table S42 Descriptive error threshold crossings','Heading 1')
para(td,'Crossings use the 2010-origin normalized RMSE profiles in Table S41. Reference levels were selected during revision to make error scale explicit. They are not clinical or planning acceptability criteria.')
cross=rows('descriptive_threshold_crossings.csv')
table(td,['Outcome','Reference %','First year above','First year remaining above','Year 13 normalized RMSE %'],[
    [x['outcome'],x['threshold_pct'],x['first_crossing'] or 'Not reached',x['first_remaining_above'] or 'Not reached',num(x['last_normalized_wRMSE_pct'])] for x in cross
],[1.25,.85,1.15,1.45,1.5])
para(td,'Above means strictly greater than the reference. Remaining above means above at that year and every subsequent observed horizon through year 13. Not reached means no crossing in the available 13 years; it does not establish that the forecast is reliable beyond them. A universal informative horizon cannot be inferred without a decision and acceptable loss.')
for scope,title in [('25 matched locations','Matched locations'),('SDI below 0.5','Matched locations with SDI below 0.5')]:
    td.add_page_break();para(td,'Table S43 Additional pollution predictors '+title,'Heading 1')
    para(td,'2050 counts use the same population assumptions and the same matched reference. Each additional-exposure fit uses its own training innovation. Ambient particulate and household air pollution are separate logit-SEV predictors; the joint variant contains both.')
    model_names={'risk4':'Four risks','risk4_pm':'+ ambient PM','risk4_hap':'+ household air pollution','risk6':'+ both'}
    dat=[]
    for outcome in ['Deaths','DALYs','Prevalence','Incidence']:
        for md in ['risk4','risk4_pm','risk4_hap','risk6']:
            x=pv(scope,outcome,md);dat.append([outcome,model_names[md],num(x['count'],0),num(x['difference'],0),f"{float(x['percent_change']):+.1f}"])
    table(td,['Outcome','Predictors added','2050 count','Difference from matched reference','Change %'],dat,[1.0,1.7,1.25,1.4,.85])
    para(td,'Counts and differences are rounded independently; contrasts use unrounded counts. Matched low-SDI locations are Cambodia, Papua New Guinea, Solomon Islands and Vanuatu, defined by SDI <0.5 in 2023. All 25 matched locations and values are listed in the numerical files. Individual sparse-data forecasts are not ranked here.')
    para(td,pollution_validity)
    para(td,fallback_note)
    para(td,'These refitted-model differences are not marginal causal contributions, corrected PAFs or estimates of omission bias. Passing numerical bounds does not establish accuracy. Joint-addition future results are not a temporal validation of that variant. Fit diagnostics, all future years and location-level outputs remain in the numerical files.')
td.save(R/'Additional_Horizon_Exposure_Tables_S41-S43.docx')

manifest={'source':str(OLD),'output':str(O),'reviewer_comments_preserved':31,'modified_reply_keys':list(replacement),'new_tables':['S41','S42','S43'],
          'low_SDI_locations':low,'pollution_invalid_population_rows':invalid,'pollution_nonfinite_rows':nonfinite,
          'edited_docx':['Response_Letter.docx','Revised_Manuscript.docx','Revised_Manuscript_marked.docx','Supplementary_Appendix.docx','Additional_Horizon_Exposure_Tables_S41-S43.docx']}
(A/'revision_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
shutil.copy2(__file__,A/'strengthen_final_response.py')
print(json.dumps(manifest,ensure_ascii=False,indent=2))
