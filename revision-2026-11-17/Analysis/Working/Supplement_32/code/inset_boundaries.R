# Run from Supplement_32 before drawing Figure 2.
library(sf)
z<-"cache/ne_10m_admin_0_map_units.zip"
dir.create("cache",showWarnings=FALSE)
if(!file.exists(z)) download.file("https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_map_units.zip",z,mode="wb")
stopifnot(digest::digest(file=z,algo="sha256")=="45bebe2aaf8bf42b9daf4428594925bcb11eabd32fe9dc6e0acf681438053eb5")
world<-st_read(paste0("/vsizip/",normalizePath(z,winslash="/")),quiet=TRUE)
st_write(world[,c("GU_A3","ADM0_A3")],"cache/inset_boundaries.geojson",delete_dsn=TRUE,quiet=TRUE)

