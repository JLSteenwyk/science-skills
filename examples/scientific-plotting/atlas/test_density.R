#!/usr/bin/env Rscript
# Independent geometry checks on the native R planner.
file <- sub("^--file=", "", grep("^--file=", commandArgs(), value=TRUE)[1])
base <- normalizePath(file.path(dirname(file),"../../.."))
source(file.path(base,"scientific-plotting/templates/plot_template.R"))
inspect <- function(d, n) {
  z <- pack_points(d,72,range(d$value)+c(-1,1)*diff(range(d$value))*.075,1.28,146)
  stopifnot(sum(z$width)<=72.0001, nrow(z$marks)==3*n, all(z$marks$count==1),
            identical(z$marks$value[match(d$id,z$marks$id)],d$value),
            all(z$marks$x>.65),all(z$marks$x<72-.65))
  pos <- cbind(z$marks$x,z$marks$value*z$h/(diff(range(d$value))*1.15))
  stopifnot(min(dist(pos))>=1.50)
}
for(n in c(20,30,50,100)) for(seed in seq_len(200)) {
  set.seed(seed)
  d <- data.frame(group=factor(rep(letters[1:3],each=n)),id=seq_len(3*n),
                  value=rnorm(3*n,rep(c(10,13,8),each=n),2))
  tryCatch(inspect(d,n),error=function(e) stop(sprintf("n=%d seed=%d %s",n,seed,e$message)))
}
d$value <- 1
z <- pack_points(d,72,c(0,2),1.28,146)
stopifnot(nrow(z$marks)==3,all(z$marks$count==100))
message("Native R passed 800 packing cases and the exact-tie case.")
