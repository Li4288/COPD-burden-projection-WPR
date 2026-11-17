# Software versions and fixed parameters

The session records below describe the executed analyses, rather than a newly installed or rerun environment. R 4.3.3 and forecast 8.24.0 were used in the recorded main analysis. Preserve analysis-specific package versions when reproducing a particular extension.

The forecast error search uses nonseasonal p,q <= 2 and d <= 1, stepwise AICc and no likelihood approximation. Covariates are scaled within training data. Exposure and SDI logit slopes use a ten-year half-life. Exposure scenarios use the location slope and the 15th/85th percentiles across matched locations. The current primary model uses the nonnegative exposure boundary refit and each fit's own final training innovation. Fallbacks remain in the outputs.

The earlier simulation seeds are 3221, 3222 and 3223, as recorded in the methods/source. The November 16 interval extension uses seed 20261116, 2,000 draws, cross-stratum copula rho 0, 0.5 and 1, and horizon-8 error scaling by sqrt(27/8) or 27/8. These are stress assumptions, not empirically calibrated horizon-27 error. Refer to the executed source for every analysis-specific seed and parameter; figures can use additional deterministic plotting settings.

## Analysis/Crossed_sensitivity/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] C
system code page: 65001

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] stats     graphics  grDevices utils     datasets  methods   base     

other attached packages:
[1] data.table_1.15.4

loaded via a namespace (and not attached):
[1] compiler_4.3.3

```

## Analysis/Exposure_constraint/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Five_year_focus_20261113/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Innovation/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Long_horizon/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Original_review_analysis/Dependence_analysis/external_PAF/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] data.table_1.15.4

loaded via a namespace (and not attached):
[1] compiler_4.3.3 tools_4.3.3    foreign_0.8-87

```

## Analysis/Original_review_analysis/Dependence_analysis/forecast/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Original_review_analysis/Interval_audit/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] stats     graphics  grDevices utils     datasets  methods   base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        parallel_4.3.3     scales_1.4.0       lattice_0.22-6    
 [9] ggplot2_3.5.2      R6_2.6.1           generics_0.1.4     curl_5.2.1        
[13] lmtest_0.9-40      tibble_3.2.1       nnet_7.3-19        timeDate_4041.110 
[17] pillar_1.10.2      RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27   
[21] urca_1.3-3         quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3    
[25] xts_0.13.2         grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164      
[29] fracdiff_1.5-3     vctrs_0.6.5        glue_1.7.0         farver_2.1.1      
[33] tseries_0.10-55    zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4        
[37] pkgconfig_2.0.3   

```

## Analysis/Original_selection/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Practical_validation/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Primary_nonnegative/Crossed_sensitivity/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] stats     graphics  grDevices utils     datasets  methods   base     

other attached packages:
[1] patchwork_1.3.0   scales_1.4.0      maps_3.4.2.1      ggplot2_3.5.2    
[5] data.table_1.15.4

loaded via a namespace (and not attached):
 [1] labeling_0.4.3     RColorBrewer_1.1-3 R6_2.6.1           tidyselect_1.2.1  
 [5] farver_2.1.1       magrittr_2.0.3     gtable_0.3.6       glue_1.7.0        
 [9] tibble_3.2.1       pkgconfig_2.0.3    generics_0.1.4     dplyr_1.1.4       
[13] lifecycle_1.0.5    cli_3.6.2          grid_4.3.3         vctrs_0.6.5       
[17] textshaping_0.3.7  withr_3.0.2        systemfonts_1.2.2  compiler_4.3.3    
[21] tools_4.3.3        ragg_1.3.3         pillar_1.10.2      rlang_1.1.3       

```

## Analysis/Primary_nonnegative/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Restoration_20261113/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] stats     graphics  grDevices utils     datasets  methods   base     

other attached packages:
[1] ggplot2_3.5.2     data.table_1.15.4

loaded via a namespace (and not attached):
 [1] labeling_0.4.3     RColorBrewer_1.1-3 R6_2.6.1           tidyselect_1.2.1  
 [5] farver_2.1.1       magrittr_2.0.3     gtable_0.3.6       glue_1.7.0        
 [9] tibble_3.2.1       pkgconfig_2.0.3    generics_0.1.4     dplyr_1.1.4       
[13] lifecycle_1.0.5    cli_3.6.2          scales_1.4.0       grid_4.3.3        
[17] vctrs_0.6.5        textshaping_0.3.7  withr_3.0.2        systemfonts_1.2.2 
[21] compiler_4.3.3     tools_4.3.3        ragg_1.3.3         pillar_1.10.2     
[25] rlang_1.1.3       

```

## Analysis/Review_followup/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Working/ARIMAX32_code/reference/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Analysis/Working/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] parallel  stats     graphics  grDevices utils     datasets  methods  
[8] base     

other attached packages:
[1] forecast_8.24.0   data.table_1.15.4

loaded via a namespace (and not attached):
 [1] gtable_0.3.6       dplyr_1.1.4        compiler_4.3.3     tidyselect_1.2.1  
 [5] Rcpp_1.0.12        scales_1.4.0       lattice_0.22-6     ggplot2_3.5.2     
 [9] R6_2.6.1           generics_0.1.4     curl_5.2.1         lmtest_0.9-40     
[13] tibble_3.2.1       nnet_7.3-19        timeDate_4041.110  pillar_1.10.2     
[17] RColorBrewer_1.1-3 rlang_1.1.3        quantmod_0.4.27    urca_1.3-3        
[21] quadprog_1.5-8     cli_3.6.2          magrittr_2.0.3     xts_0.13.2        
[25] grid_4.3.3         lifecycle_1.0.5    nlme_3.1-164       fracdiff_1.5-3    
[29] vctrs_0.6.5        glue_1.7.0         farver_2.1.1       tseries_0.10-55   
[33] zoo_1.8-12         colorspace_2.1-0   TTR_0.24.4         pkgconfig_2.0.3   

```

## Interval_assessment_20261116/sessionInfo.txt

```text
R version 4.3.3 (2024-02-29 ucrt)
Platform: x86_64-w64-mingw32/x64 (64-bit)
Running under: Windows 11 x64 (build 26200)

Matrix products: default


locale:
[1] LC_COLLATE=C                        LC_CTYPE=English_United States.utf8
[3] LC_MONETARY=C                       LC_NUMERIC=C                       
[5] LC_TIME=C                          

time zone: Asia/Shanghai
tzcode source: internal

attached base packages:
[1] stats     graphics  grDevices utils     datasets  methods   base     

other attached packages:
[1] data.table_1.15.4

loaded via a namespace (and not attached):
[1] compiler_4.3.3

```
