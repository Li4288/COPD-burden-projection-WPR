# Run from Analysis. Reproduce Table 1 without death-draw population censoring.
Sys.setlocale('LC_CTYPE','English_United States.utf8')
suppressPackageStartupMessages(library(data.table));setDTthreads(1)
s<-readLines('Working/secondary.R',encoding='UTF-8')
s<-s[seq_len(grep("fwrite(tt,'Table1_data.csv')",s,fixed=TRUE))]
s<-s[!grepl("if(z$outcome[1]=='Deaths')draws<-pmin(draws,1e5)",s,fixed=TRUE)]
s<-gsub("fwrite(tt,'Table1_data.csv')","fwrite(tt,'../Primary_nonnegative/Raw_interval_diagnostics/Table1_data_reproduced.csv')",s,fixed=TRUE)
setwd('Working');eval(parse(text=s));setwd('..')
raw<-fread('Primary_nonnegative/Raw_interval_diagnostics/Table1_data.csv')
new<-fread('Primary_nonnegative/Raw_interval_diagnostics/Table1_data_reproduced.csv')
setkey(raw,location,outcome);setkey(new,location,outcome)
stopifnot(isTRUE(all.equal(raw,new,tolerance=1e-12)))
cat('Uncensored Table 1 exactly reproduced at tolerance 1e-12.\n')
