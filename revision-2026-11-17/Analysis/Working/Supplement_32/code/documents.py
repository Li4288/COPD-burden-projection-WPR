from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
import csv,math
base=Path(__file__).resolve().parent.parent
result=base
F=[
["Pandemic-period indicator sensitivity","The reference model and the model with a 2020–2023 indicator use the same reference exposure, SDI and population paths. The indicator is set to zero after 2023. The vertical line separates GBD estimates from projections."],
["Particulate exposure sensitivity in 25 matched locations","Models share the same four-risk index, SDI, outcomes, population weights and evaluation rows. Ambient particulate matter or household air pollution is added separately. All models train through 2018. Errors pool 2019–2023; lower values indicate smaller errors."],
["Importance of the four exposures in auxiliary XGBoost models","Bars show mean absolute TreeSHAP values over all 5,440 held-out observations per outcome, with equal weight per row. Age, sex, location and SDI are also included. Only the four exposures are displayed."],
["Distribution of exposure contributions in auxiliary models","Each row displays a fixed-seed sample of 1,500 held-out contributions. Color denotes the exposure value; gray indicates an unavailable value. Positive contributions raise the predicted log rate or logit prevalence relative to the model baseline."],
["Retrospective forecasts against GBD estimates","Curves show adult age-standardized rates per 100,000. Models were fitted through 2018 and forecast 2019–2023 with covariates extrapolated from training years. GBD estimates from 2010 provide historical context. We use held-out denominators to aggregate the predictions."],
["Female–male difference in 2050 reference counts","Differences are female minus male. The symmetric decomposition separates total population size, location–age composition and stratum rates. The three contributions sum to the net difference."],
["Change in counts from 2023 to 2050 by scenario","For each joint exposure and SDI path, the contributions of adult population size, location–age–sex composition and stratum rates sum to the net change. The method averages over the six orders for changing these factors."],
["Historical and projected SDI by location","Local training slopes define the reference. Faster and slower paths use the upper and lower cross-location slope thresholds, respectively. The vertical line separates historical SDI from conditional projections."],
["Adult age-standardized COPD rates under three paths","Rates per 100,000 use WHO 2001 weights renormalized to ages 15 and older. Each path jointly varies exposure and SDI. The vertical line separates estimates through 2023 from projections."],
["Regional COPD counts by sex","Counts are summed across locations and ages within sex. Values from 2024 use the reference path and the same population assumptions as the main analysis."],
["Crude COPD rates ranked by the 2050 projection","Each outcome panel orders the 32 locations by increasing 2050 reference crude rate, from top to bottom. The 1990 and 2023 estimates are shown for comparison. All denominators are adults aged 15 or older."],
["Adult age-standardized rates and SDI in 2023","Each point is one location. Panel headings give the unweighted Spearman rank correlation across 32 locations. The associations are ecological."],
["Reference adult age-standardized rates and SDI in 2050","Each point pairs one location’s projected adult-standardized rate and reference SDI. Panel headings give the unweighted Spearman rank correlation. Both coordinates are projections."],
["COPD counts by location","Each panel shows annual counts for one location. Historical estimates extend through 2023 and the reference path continues to 2050. Vertical scales vary by location. K and M denote thousands and millions."],
["COPD counts by location and sex","Annual counts are shown separately for females and males in each location. The vertical line separates historical estimates from reference projections. Vertical scales vary by location."],
["COPD counts by location and age","Lines combine the 17 modeled age groups into four age bands for readability. Counts for all 17 original age groups are provided in the accompanying numerical data. Vertical scales vary by location."]]
T=[
["Counts by age and sex","1990 and 2023 are GBD estimates. The 2050 column gives reference projections. Values are counts, rounded to whole numbers."],
["Annualized change across three periods","Values are endpoint-based geometric average annual changes in adult age-standardized rates (% per year). The last period uses the 2023 estimate and the 2030 reference projection. Timing alone cannot identify a pandemic effect."],
["Residual diagnostics in final models","Fits are enumerated by location and outcome. LB is the Ljung–Box test on fitted residuals with degrees of freedom adjusted for p + q. A pass indicates P > 0.05 among evaluable fits. The columns give the actual lag range. Drift fallbacks are included."],
["Validation at two historical cutoffs","Training starts in 1990 and ends at the listed origin. Each test extends from the following year through 2023 (13 or 5 years). Both cutoffs cover all 32 locations; their test windows overlap."],
["Benchmark comparison over 2019–2023","All four models are tested on the same annual stratum rates and trained through 2018. Results pool all five held-out years. Drift is a random walk with drift."],
["Validation by location","Results for the four-risk ARIMAX specification pool the five test years (2019–2023) across ages and sexes within each location and outcome."],
["Cumulative validation from the 2018 cutoff","Horizon h pools forecast years 1 through h, starting in 2019. For example, h = 5 covers all of 2019–2023."],
["Sensitivity to a second residual random walk","Post hoc comparison adds the last training residual on the link scale to every forecast, equivalent to a no-drift ARIMA(0,1,0) forecast of residuals. The primary fit uses no second correction. Percentages give strata with strictly lower errors. Delta MAPE is corrected minus primary, in percentage points."],
["Largest projected counts in 2050","The five largest locations are ranked for each outcome under the reference scenario. Count is an absolute number. ASR is the age-standardized rate per 100,000 adults."],
["Largest relative increases in projected counts","The top five locations per outcome are ranked by percentage increase from 2023 to 2050 under the reference scenario. Small baseline counts can yield large relative changes."]]
def rows(f):return list(csv.DictReader(open(base/f,encoding='utf-8-sig')))
F[10][1]=F[10][1].replace("the 32 locations","eligible locations")+" Locations subject to small-number suppression are excluded from the ranking."
for i in (13,14,15):F[i][1]+=" Locations subject to suppression are combined into a single pooled series."
for i in (8,9):T[i][1]+=" Locations subject to the Table 1 suppression rule were excluded before ranking."
def doc(title,wide=False):
 d=Document();s=d.sections[0]
 if wide:s.orientation=WD_ORIENT.LANDSCAPE
 s.page_width=Inches(11 if wide else 8.5);s.page_height=Inches(8.5 if wide else 11)
 s.left_margin=s.right_margin=Inches(.65);s.top_margin=Inches(.65);s.bottom_margin=Inches(.62)
 s.header_distance=Inches(.28);s.footer_distance=Inches(.27)
 st=d.styles["Normal"];st.font.name="Calibri";st.font.size=Pt(10.5);st.paragraph_format.space_after=Pt(4)
 for n,size in [("Title",23),("Heading 1",16),("Heading 2",12)]:
  st=d.styles[n];st.font.name="Calibri";st.font.size=Pt(size);st.font.color.rgb=RGBColor.from_string("163342");st.paragraph_format.space_before=Pt(2);st.paragraph_format.space_after=Pt(5)
 s.header.paragraphs[0].text="COPD projections across 32 Western Pacific locations   |   "+title
 footer=s.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
 fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),"PAGE");footer._p.append(fld)
 return d
def heading(d,title,new=True):
 p=d.add_paragraph(title,style="Heading 1");p.paragraph_format.page_break_before=new
def section(d,title,body):
 d.add_heading(title,2);d.add_paragraph(body)
def table(d,headers,records,widths,width=7.2,font=9):
 t=d.add_table(rows=1,cols=len(headers));t.autofit=False
 normalized=[Inches(width*w/sum(widths)) for w in widths]
 for c,val in zip(t.columns,normalized):c.width=val
 for i,vals in enumerate([headers]+records):
  r=t.rows[0] if i==0 else t.add_row()
  for j,v in enumerate(vals):
   c=r.cells[j];c.width=normalized[j];p=c.paragraphs[0];p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(1);p.paragraph_format.line_spacing=1
   run=p.add_run(str(v));run.font.size=Pt(font);run.bold=i==0
   if i==0 or i%2==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DCE9EB' if i==0 else 'F1F5F5');c._tc.get_or_add_tcPr().append(sh)
 return t
def figures():
 d=doc("Supplementary figures");d.add_paragraph("Supplementary figures",style="Title");d.add_paragraph("Future burden of chronic obstructive pulmonary disease in 32 selected Western Pacific locations through 2050. Figures S1–S16 cover sensitivity analyses, validation, population decomposition and location-specific projections.")
 for i,(t,c) in enumerate(F,1):d.add_paragraph(f"S{i}   {t}")
 for i,(t,c) in enumerate(F,1):
  files=list((base/"fig").glob(f"S{i:02}*.png"))
  files.sort(key=lambda f: next((n for n,o in enumerate(["Deaths","DALYs","Prevalence","Incidence"]) if o in f.stem),0))
  assert len(files)==(4 if i in (11,14,15,16) else 1)
  for file in files:
   heading(d,f"Figure S{i}. {t}");d.add_paragraph(c)
   im=Image.open(file);wi=min(7.15,(7.55 if i>=14 else 8.1)*im.width/im.height)
   pp=d.add_paragraph();pp.alignment=WD_ALIGN_PARAGRAPH.CENTER;pp.add_run().add_picture(str(file),width=Inches(wi))
 d.save(result/"Supplementary Figures S1-S16.docx")
labels={'outcome':'Outcome','age':'Age','location':'Location','origin':'Training cutoff','model':'Model','wCoverage':'Weighted coverage (%)','coverage':'Coverage (%)','n':'Rows','n50':'Count 2050','n23':'Count 2023','asr50':'ASR 2050','pct':'Change (%)','LB_pass_pct':'LB pass (%)','min_lag':'Min lag','max_lag':'Max lag','median_delta_MAPE':'Median Δ MAPE','horizon':'Horizon','rank':'Rank'}
def number(val,k):
 try:n=float(val)
 except ValueError:return {'risk4':'ARIMAX','ets':'ETS','arima':'ARIMA','drift':'Drift'}.get(val,val)
 if k in ('origin','n','strata','rank','horizon','fits','fallback','min_lag','max_lag','LB_evaluated','LB_pass','n50','n23') or k.startswith(('Female_','Male_')):return f'{n:,.0f}' if k!='origin' else str(int(n))
 return f'{n:,.2f}'
def tables():
 d=doc("Supplementary tables",True);d.add_paragraph("Supplementary tables",style="Title")
 for i,(t,_) in enumerate(T,1):d.add_paragraph(f"S{i}   {t}")
 d.add_paragraph("Rates and absolute errors use units per 100,000 adults. MAPE and coverage are percentages. Prefix w denotes population-weighting. Each remaining observation contributes equally to unweighted summaries.")
 for i,(t,c) in enumerate(T,1):
  allrows=rows(f"tables/S{i:02}.csv");keys=list(allrows[0])
  for start in range(0,len(allrows),16):
   data=allrows[start:start+16];heading(d,f"Table S{i}. {t}");d.add_paragraph(c)
   if len(allrows)>16:d.add_paragraph(f"Rows {start+1}–{start+len(data)} of {len(allrows)}")
   names=[labels.get(k,k.replace('_pct',' (%)').replace('_',' ')) for k in keys]
   table(d,names,[[number(r[k],k) for k in keys] for r in data],[2.6 if k=='location' else 1.3 if k in ('outcome','age','model') else 1 for k in keys],9.65,8.5)
 d.save(result/"Supplementary Tables S1-S10.docx")
def appendix():
 d=doc("Supplementary methods");d.add_paragraph("Supplementary methods and sensitivity analyses",style="Title")
 section(d,"Scope and estimands","We analyzed adults aged 15 years and older in 32 matched Western Pacific locations. Each outcome has 1,088 location–sex–age series (32 × 2 × 17). GBD estimates cover 1990–2023. Reference projections cover 2024–2050. Historical counts are GBD numbers. Future counts multiply fitted rates by the corresponding population and divide by 100,000. Adult age-standardized rates use WHO 2001 weights renormalized over the 17 included age groups.")
 section(d,"Exposure and development paths","SEVs are supplied on a 0–100 scale and divided by 100. For each available exposure series, successive annual changes in logit SEV are averaged with a ten-year half-life. The local slope, extrapolated from the last training value, defines the reference. Under the lower-exposure path the slope is the smaller of that slope and the age-, sex- and risk-specific 15th percentile across locations. Under the higher-exposure path it is the larger of that slope and the 85th percentile. SDI is extrapolated on the logit scale. Faster and slower paths apply the 85th and 15th percentile SDI slopes, respectively (Figure S8).")
 section(d,"Four-risk index","The empirical index is log S = Σ log[1 + v × (RR − 1)], where v denotes each available SEV proportion. Weights are 13.200 for smoking, 1.815 for secondhand smoke, 1.063 for ambient ozone and 2.409 for occupational particulates, gases and fumes. The sum uses the available risks within each age group. The index is a predictor and does not estimate attributable fractions or mediation among risks.")
 d.add_paragraph("The reporting rule pools the following locations in Figures S14–S16 and excludes them from the rankings in Figure S11 and Tables S9–S10: "+", ".join(r["location"] for r in rows("derived/pooled_locations.csv"))+". Each still contributes to the regional estimates. Individual forecasts in these settings are unreliable.")
 section(d,"Projection model","We fit separate regressions with ARIMA errors to each stratum and outcome. Predictors are SDI and log S. Outcomes are log rates, except for prevalence, which uses logit(Rate/100,000). Training-scale means and standard deviations are applied to future predictors. Constant covariates are dropped. The automatic AICc search uses p,q ≤ 2, d ≤ 1 and maximum total order 3. Failed fits fall back to a random walk with drift. The fitted model is held fixed when comparing covariate paths.")
 heading(d,"Validation and pandemic-period sensitivity")
 section(d,"Forecast validation","We trained through 2018, forecast 2019–2023 and compared predictions with GBD estimates. A second fit through 2010 forecast 2011–2023. Each training cutoff uses only earlier covariates to construct its future path. Table S4 pools years within each cutoff. Tables S5–S7 report benchmarks, location-specific performance and cumulative horizons. A five-year pooled error differs from the fifth-year error in the main text.")
 section(d,"Errors and intervals","For observed and predicted stratum rates y and ŷ, the weighted RMSE is the square root of Σw(ŷ − y)² / Σw, where w is the corresponding historical population implied by the GBD count and rate. Weighted MAE uses absolute errors. MAPE divides absolute errors by observed rates and reports percentages. Coverage is the proportion within nominal 95% model intervals, with or without population weights. Inputs, historical GBD uncertainty and population projections are treated as fixed.")
 section(d,"Residual and period-indicator analyses","Table S3 reports Ljung–Box diagnostics at the fitted lag, adjusting for p + q degrees of freedom. Table S8 compares a post hoc second random walk on residuals, which carries the last training residual forward on the link scale, against the original forecast. The main model uses no second correction. Figure S1 adds a 2020–2023 indicator and returns it to zero after 2023. The resulting 2050 death count is 2.69 million versus 2.47 million for the reference model.")
 section(d,"Population and decomposition","Future denominators multiply the 2023 GBD stratum population by its UN WPP 2022 relative growth. Where old-age denominators require pooling, the age groups share a pooled growth ratio. Figures S6–S7 average contributions over all six orders for replacing total adult population, stratum population shares and rates. The composition term includes geographic shifts as well as shifts in age or sex. Conditional model intervals in the main analysis assume independent stratum errors unless otherwise specified.")
 heading(d,"Particulate exposure sensitivity")
 loc=[r['location'] for r in rows("derived/PM_locations.csv")]
 section(d,"Matched comparison","Twenty-five locations had both additional exposure series available. We joined ambient PM and household solid-fuel exposure to the 32-location study outcomes using location, sex, age and year. For the 2018 cutoff, the four-risk reference and two models with one extra logit-SEV predictor each used the same strata. The extra exposures were projected from their training history. All comparisons below use 4,250 held-out rows per outcome (Figure S2).")
 scores=rows("derived/PM_model_scores.csv")
 table(d,["Outcome","Four risks","Four + ambient PM","Four + household air pollution"],[[o]+[f"{float(next(r['wRMSE'] for r in scores if r['model']==m and r['outcome']==o)):.2f}" for m in ["risk4","risk4_pm","risk4_hap"]] for o in ["Deaths","DALYs","Prevalence","Incidence"]],[1.2,1,1.35,1.55])
 d.add_paragraph("Population-weighted RMSE per 100,000 across 2019–2023. A smaller value denotes a smaller error. These comparisons concern the matched subset.")
 section(d,"Locations in the particulate comparison",", ".join(loc)+".")
 section(d,"Locations outside the comparison","American Samoa, Cook Islands, Fiji, Guam, Niue, Northern Mariana Islands and Tokelau contribute to the 32-location main and auxiliary analyses. The matched additional exposure series used here do not cover these seven locations.")
 heading(d,"Auxiliary XGBoost and TreeSHAP")
 section(d,"Design and temporal split","For each outcome, one pooled XGBoost regression used age-group lower bound, sex, one-hot location, SDI and the four separate SEVs. A comparator used the same contextual variables without the SEVs. We trained on 1990–2018 (31,552 rows per outcome) and evaluated on 2019–2023 (5,440). Covariates are contemporaneous GBD/SDI estimates in both periods. This evaluates prediction given observed covariates and addresses a different question from forecasting future covariates.")
 section(d,"Fitting and attribution","The target has the same link as the ARIMAX model. Rows receive equal training weight. We used R xgboost 1.7.9.1, squared-error loss, 250 boosting rounds, learning rate 0.05, maximum depth 4, minimum child weight 5, histogram trees and seed 3221. Missing SEVs follow the tree’s learned missing branch. Smoking was unavailable in 960 and ozone in 640 of the 5,440 test rows per outcome. TreeSHAP contributions plus the bias term reproduced each model prediction on the link scale within 0.0002. Correlated exposures and age-specific availability limit interpretation.")
 metrics=rows("derived/xgb_metrics.csv")
 table(d,["Outcome","Context only","Context + four SEVs"],[[o]+[f"{float(next(r['wrmse'] for r in metrics if r['model']==m and r['outcome']==o)):.2f}" for m in ["context","context_and_exposures"]] for o in ["Deaths","DALYs","Prevalence","Incidence"]],[1,1,1.4])
 d.add_paragraph("Population-weighted RMSE, in rates per 100,000. Adding exposures reduced error for deaths and DALYs and increased it for prevalence and incidence. Among the four exposures, smoking had the largest mean absolute SHAP value for each outcome (Figures S3–S4). These values explain the auxiliary model’s predictions; they do not quantify causal effects or establish the value of ARIMAX over a benchmark.")
 heading(d,"Interpretation of the joint scenario paths")
 section(d,"Why the lower-exposure curve can exceed reference","The alternative paths change both the exposure index and SDI. We verified that the lower-exposure index never exceeds its matched reference value and that its SDI never falls below reference. The ARIMAX coefficients are unconstrained and estimated separately in each stratum. A smaller index can therefore predict a higher rate in some strata. The regional population path is identical across these scenarios.")
 section(d,"2050 contrasts","To separate the contributions of the two predictors, we evaluated the fitted link with each predictor changed separately and both changed together. We averaged over the two orders of changing predictors to allocate the nonlinear inverse-link difference. The result partitions predicted counts under this specific model. It does not estimate the effect of reducing exposures.")
 vals=rows("derived/scenario_aggregate.csv")
 table(d,["Outcome","Exposure term","SDI term","Net difference"],[[r['outcome']]+[f"{float(r[k]):+,.0f}" for k in ('risk','sdi','net')] for r in vals],[1.1,1.2,1.2,1.3])
 d.add_paragraph("Lower-exposure / faster-SDI path minus reference. Values are counts (DALYs are years); rounding may affect column sums. For deaths, the net contrast is +220,225, including +174,133 in China and +87,879 in the Republic of Korea. Offsetting contributions elsewhere reduce the regional contrast. The higher-exposure / slower-SDI path gives 3.18 million deaths. The reference gives 2.47 million.")
 section(d,"Interpreting long-range results","Projections condition on the fitted historical relationships. Observed holdout coverage, correlated predictors, geographic differences and the joint movement of the scenario inputs limit causal or intervention interpretation. Auxiliary exposure rankings and the particulate sensitivity cannot resolve the sign of a particular ARIMAX coefficient.")
 heading(d,"Isolating the SDI trajectory")
 section(d,"Design","We held each stratum’s exposure-index trajectory, UN population, fitted coefficients and forecast errors at their reference settings. Only the SDI input changed. Faster growth uses the greater of the local slope and the across-location 85th percentile; slower growth uses the smaller of the local slope and the 15th percentile. These are historical-slope sensitivities. Percentage differences are relative to the reference count.")
 sc=rows("derived/SDI_only_2050.csv")
 scopes=["32 locations","China"];outcomes=["Deaths","DALYs","Prevalence","Incidence"]
 grid=[]
 for scope in scopes:
  for outcome in outcomes:
   subset={r['scenario']:r for r in sc if r['scope']==scope and r['outcome']==outcome}
   def count(key):
    r=subset[key];value=f"{float(r['count'])/1e6:.3f}"
    return value if key=="Reference" else value+f" ({float(r['percent']):+.2f}%)"
   grid.append([scope,outcome,count("Reference"),count("Faster SDI"),count("Slower SDI")])
 table(d,["Scope","Outcome","Reference","Faster SDI","Slower SDI"],grid,[1,1,1,1.4,1.4])
 d.add_paragraph("Counts in millions (DALYs in millions of years). Faster and reference SDI coincide in China under this slope rule. A slower SDI path adds about 505,781 deaths across the 32 locations, including 487,236 in China. These are conditional model contrasts; they do not estimate deaths preventable by changing SDI.")
 heading(d,"Population sensitivity across the five SSPs")
 section(d,"Separate demographic comparison","We held age-, sex- and location-specific reference rates fixed and varied population growth using WIC2023 SSP1–SSP5 for 23 matched locations. Nine unmatched locations use UN medium growth in each regional total. China has a matched SSP series. The table reports 2050 absolute counts in millions. These SSPs describe demographic assumptions; they do not supply the SDI inputs used in the preceding table.")
 ss=rows("../SSP_population_sensitivity.csv")
 table(d,["Scope","Outcome","SSP1","SSP2","SSP3","SSP4","SSP5"],[[scope,o]+[f"{float(next(r['count'] for r in ss if r['scope']==source and r['outcome']==o and int(r['scenario'])==n))/1e6:.3f}" for n in range(1,6)] for scope,source in [("32 hybrid","32 hybrid"),("China","China")] for o in outcomes],[1.1,1.15,1,1,1,1,1])
 d.add_paragraph("The reference path extrapolates the study’s measured inputs and provides a common baseline. No probability is assigned to any scenario. The alternative counts show how service-planning assumptions change with a different demographic or SDI trajectory.")
 heading(d,"Validation without the four-risk index")
 d.add_paragraph("We refit the 2018-origin model retaining SDI and removing only the four-risk index, with the same 4,352 strata, training years, error-model selection, fallback rule and held-out outcomes as the full model. The table reports population-weighted RMSE per 100,000. Values for 2019–2023 pool five test years; the final two columns use 2023 only.")
 bench=rows("derived/SDI_ablation.csv")
 table(d,["Outcome","SDI only, pooled","Full, pooled","SDI only, year 5","Full, year 5"],[[o]+[f"{float(next(r['wRMSE'] for r in bench if r['outcome']==o and r['model']==m and r['window']==period)):.2f}" for period in ["2019-2023","2023"] for m in ["sdi","risk4"]] for o in outcomes],[1.2,1.3,1.2,1.4,1.2])
 d.add_paragraph("Weighted empirical interval coverage for both specifications is reported in SDI_ablation.csv. The separate ARIMA, ETS and drift comparisons remain in Table S5. Across the five annual mortality horizons, drift had lower weighted RMSE than four-risk ARIMAX at every horizon. These tests provide no validated cutoff at which year-2050 estimates become uninformative.")
 heading(d,"Mortality comparison using the Foreman framework")
 section(d,"Matched internal validation","We adapted the three-component cause-specific mortality model of Foreman et al. (main reference 18) using the study’s available predictors. We fitted separate models by sex. The response was log mortality minus the four-risk log index (fixed coefficient of one). Predictors included a location-by-age intercept, an age-specific linear time trend, and two continuous linear SDI segments with a knot at 0.8. We added the projected index once to recover the total log rate. A stratum-specific random walk without drift carried the final training residual forward. The 95% conditional intervals use the training root mean squared residual increment and square-root horizon scaling. They exclude parameter, input and cross-series uncertainty.")
 d.add_paragraph("The adaptation shares the primary model’s training-only exposure and SDI paths. It omits the full GBD risk and intervention set, mediation adjustment and hierarchical all-cause reconciliation. It targets COPD mortality only. We evaluated the same 1,088 adult strata per year, with identical target rates and population weights for both models. The 2010 and 2018 test windows overlap and use a single retrospective GBD 2023 vintage.")
 fm=rows("derived/foreman_mortality_validation.csv");records=[]
 for origin,h,window in [(2010,0,"2011–2023"),(2018,0,"2019–2023"),(2018,5,"2023 only")]:
  for mod in ("Primary","Foreman-style"):
   r=next(r for r in fm if r["origin"]==str(origin) and r["horizon"]==str(h) and r["model"]==mod)
   records.append([window,mod,r["rows"],f"{float(r['wRMSE']):.2f}",f"{float(r['coverage']):.1f}%"])
 table(d,["Test years","Model","Rows","wRMSE","Weighted coverage"],records,[1.15,1.35,.8,.95,1.3])
 d.add_paragraph("wRMSE is expressed per 100,000 adults. Rankings differed by training cutoff; neither model achieved nominal pooled coverage in either window. No official IHME forecast was scored. The original release directs detailed forecasts to GBD Foresight, whose current public interface identifies its release as GBD 2021. We did not obtain authenticated vintage-matched 2016 forecasts for the same adult strata. Horizon-specific results are in foreman_mortality_validation.csv.")
 heading(d,"Published 2040 reference forecasts")
 d.add_paragraph("Foreman et al. (18), Supplementary Results Appendix, Table 1 reports COPD deaths for 2016 and 2040. It does not tabulate the annual adult age-by-sex forecasts needed to score our held-out years. We matched every location eligible for individual display (23 of 32) and converted source values reported in thousands to counts. Nine sparse-data locations were excluded by the study reporting rule. The original forecast gives all-age deaths from the GBD 2016 vintage; our forecast covers ages 15+ from the GBD 2023 vintage. Both columns are projections. Differences also reflect training dates and population assumptions.")
 published=sorted(rows("derived/foreman_published_2040.csv"),key=lambda r:r["location"])
 table(d,["Location","Foreman 2040","Study 2040","Source PDF page"],[[r["location"],f"{float(r['published_2040']):,.0f}",f"{float(r['study_adult_2040']):,.0f}",r["pdf_page"]] for r in published],[2.2,1.2,1.2,1.2],font=8)
 d.add_paragraph("Published interval limits and source unit conversions are in foreman_published_2040.csv. These comparisons cannot establish calibration or accuracy against future observed deaths.")
 d.save(result/"Supplementary Appendix.docx")
def manuscript():
 d=Document(base.parent/"Manuscript_JTD_original_structure.docx")
 p=d.paragraphs[20];p.text=p.text.split(" This manuscript follows the GBD protocol")[0]
 p=d.paragraphs[51];p.text=p.text.split(" AI tools assisted")[0]
 p=d.paragraphs[80];p.text="AI tools assisted with data analysis, code revision, figure preparation and writing."
 p=d.paragraphs[48];p.text=p.text.replace("Household solid-fuel and ambient particulate pollution, auxiliary risk importance, and associated uncertainty should be considered when interpreting exposure relationships. Six-risk and SHAP analyses from other samples cannot be transferred to the present cohort.","In 25 locations with matched additional exposures we separately added ambient particulate matter or household air pollution (Figure S2). Across all 32 locations, auxiliary XGBoost models used 1990–2018 for training and 2019–2023 for evaluation with contemporaneous predictors. TreeSHAP summarized the contributions of the four SEVs (Figures S3–S4; Supplementary Appendix).")
 for i,t in {45:" A second historical cutoff (2010) tested the primary model through 2023 (Table S4).",46:" Tables S3 and S5–S8 report the diagnostics, benchmarks, location-specific errors, cumulative horizons and residual-correction sensitivity. Figure S5 shows the held-out trajectories.",54:" Figures S7 and S9 show the decomposition and age-standardized rates by scenario.",57:" Figures S11 and S14–S16 and Tables S9–S10 provide the location-level comparisons.",60:" Table S1 and Figures S6 and S10 show age- and sex-specific results.",62:" Figures S8, S12 and S13 show the SDI paths and the location-level correlations.",64:" Table S2 reports the endpoint-based annual changes.",66:" The lower-exposure / faster-SDI scenario projected 2.69 million deaths in 2050, 0.22 million above reference. Partitioning this model contrast gave +224,598 deaths for the exposure-index change and −4,373 for the SDI change (Supplementary Appendix). In auxiliary XGBoost models, adding the exposures reduced held-out weighted RMSE for deaths and DALYs but increased it for prevalence and incidence. Figure S1 presents the period-indicator sensitivity."}.items():d.paragraphs[i].add_run(t)
 p=d.paragraphs[141];p.text=p.text.replace("Units are 100,000 deaths, DALYs or cases.","Counts are in millions. The lower-exposure path pairs a smaller exposure index with faster SDI growth; its projected death count exceeds reference. Scenario contrasts are conditional model comparisons.")
 p=d.paragraphs[57];p.text=p.text.replace("Figure 3 retains the three-year comparison by location and uses alphabetical ordering so that differences in uncertain point estimates are not given a rank interpretation.","Figure 3 compares 1990, 2023 and 2050 rates for the 23 locations eligible for ordering. Each outcome is sorted by its own 2050 reference rate. Nine sparse-data locations are excluded from this ordering and retained in regional estimates.")
 p=d.paragraphs[142];p.text="Figure 2. Geometric average annual change (% per year) in adult age-standardized COPD rates from 2023 to 2050 under the reference scenario. Panels A–D show deaths, DALYs, prevalence and incidence. Below each regional map, six insets show continuous geographic areas across maritime Southeast Asia and the Pacific. All four panels use identical windows and a shared color scale. Leader lines identify selected islands; the accompanying percentages give the location-wide annual change. Asterisks flag locations subject to sparse-data reporting. Boundaries from Natural Earth, 1:10 million, v5.1.1."
 p=d.paragraphs[143];p.text="Figure 3. Adult age-standardized COPD rates per 100,000 in the 23 locations eligible for ordering. Each panel is ordered from top to bottom by increasing 2050 reference rate. The smallest blue circles denote 1990, medium amber circles 2023 and largest red circles 2050. Size identifies year only. Columns of rates compare historical estimates with conditional projections; ordering does not establish significant differences between locations. Nine sparse-data locations are excluded from this figure and included in the 32-location totals."
 d.paragraphs[48].add_run(" We also varied SDI alone between faster, reference and slower trajectories while fixing the exposure index and population at reference values. A separate 2018-origin validation refitted the model with SDI alone to isolate the predictive contribution of the risk index.")
 d.paragraphs[54].add_run(" Absolute counts increased for all four outcomes under each of the three joint exposure and SDI paths.")
 d.paragraphs[62].add_run(" With exposure and population held fixed, 2050 projected deaths across the 32 locations were 2.468 million under faster SDI growth, 2.473 million under reference growth and 2.979 million under slower growth. The slower-growth difference was 20.45%, with China accounting for 487,236 of the additional 505,781 projected deaths (Supplementary Appendix).")
 d.paragraphs[66].add_run(" Across the five held-out years, removing the exposure index while retaining SDI reduced mortality wRMSE from 31.49 to 17.05 per 100,000. This model also had smaller errors for DALYs and prevalence, whereas the full model had smaller errors for incidence (Supplementary Appendix).")
 d.paragraphs[45].add_run(" For mortality, we also evaluated a restricted implementation of the three-component Foreman framework (18) using our four-risk index, a piecewise SDI regression with age-specific secular trends and a residual random walk. Both historical cutoffs used the same observations and weights for the two models (Supplementary Appendix).")
 d.paragraphs[66].add_run(" The Foreman-style mortality comparator had lower pooled wRMSE than ARIMAX after the 2018 cutoff (19.23 vs 31.49) but higher pooled wRMSE after the 2010 cutoff (93.28 vs 88.19). Neither model achieved nominal pooled coverage.")
 d.paragraphs[70].add_run(" As a descriptive external comparison, we matched published 2040 COPD death projections (18) in all 23 locations eligible for individual reporting. In China, Foreman et al. projected 1.52 million all-age deaths versus 1.60 million deaths among adults aged 15+ in our study. Differences were larger in some locations, including Viet Nam (32,260 vs 64,816). Differences in age coverage, data vintage and population assumptions preclude interpreting this comparison as validation (Supplementary Appendix).")
 d.save(result/"Manuscript_JTD_supplement_updated.docx")
if __name__=="__main__":figures();tables();appendix();manuscript()

