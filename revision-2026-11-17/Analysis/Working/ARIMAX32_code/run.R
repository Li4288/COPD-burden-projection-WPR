if (.Platform$OS.type == "windows") Sys.setlocale("LC_CTYPE","English_United States.utf8")
args <- commandArgs(trailingOnly=TRUE)
mode <- if(length(args)) args[1] else "check"
stopifnot(mode %in% c("check","figures","full"))
entry <- sub("^--file=","",grep("^--file=",commandArgs(),value=TRUE)[1])
root <- dirname(normalizePath(entry,mustWork=TRUE))
setwd(root)
packages <- c("forecast","data.table","ggplot2","maps")
absent <- packages[!vapply(packages,requireNamespace,logical(1),quietly=TRUE)]
if(length(absent)) stop("Install these R packages: ",paste(absent,collapse=", "))
checks <- read.csv("checksums.csv",stringsAsFactors=FALSE)
if(any(!file.exists(checks$file)) || !all(unname(tools::md5sum(checks$file))==checks$md5)) stop("Package content differs from manifest. Use a fresh extraction.")
for(f in list.files("code",pattern="[.]R$",full.names=TRUE)) invisible(parse(f))
cat("Package integrity and R dependencies checked.\n")
if(mode=="check") quit(save="no",status=0)
out <- if(mode=="full") paste0("refit_",format(Sys.time(),"%Y%m%d_%H%M%S")) else "from_saved_fit"
if(mode=="full" && dir.exists(out)) stop("Output directory already exists")
dir.create(out,showWarnings=FALSE);setwd(out)
exe <- file.path(R.home("bin"),if(.Platform$OS.type=="windows") "Rscript.exe" else "Rscript")
execute <- function(f){cat("Running ",f,"\n",sep="");status<-system2(exe,c("--vanilla",shQuote(file.path("..","code",f))));if(status!=0)stop(f," failed")}
if(mode=="full") execute("fit32.R") else {
 if(!all(file.copy(file.path("..","reference",c("pred.rds","diagnostics.csv")),".",overwrite=TRUE))) stop("Cannot copy reference predictions")
}
for(f in c("displays.R","secondary.R","sensitivities.R")) execute(f)
stopifnot(all(file.exists(sprintf("Fig.%d.pdf",1:5))),nrow(read.csv("Table1_data.csv"))==132)
cat("Completed: ",normalizePath("."),"\n",sep="")
