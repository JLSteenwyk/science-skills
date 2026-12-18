#!/usr/bin/env Rscript
# Base R cross-check of the Python analysis. Read the source, never Python objects.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2) stop("Usage: Rscript verify.R measurements.csv output_directory")
raw <- read.csv(args[1])
ledger <- read.csv(file.path(args[2], "observations.csv"))
est <- read.csv(file.path(args[2], "estimates.csv"))
raw <- raw[order(raw$species, raw$sample), ]
rownames(raw) <- NULL
ok <- complete.cases(raw[c("length_mm", "depth_mm")])
stopifnot(identical(raw, ledger[names(raw)]), identical(ok, as.logical(ledger$included)),
          nrow(raw) == 344, sum(ok) == 342, !anyDuplicated(raw[c("season","species","individual")]))
xy <- with(raw[ok, ], paste(length_mm, depth_mm))
stopifnot(length(unique(xy)) == 338, sum(table(xy) == 2) == 4,
          all(ledger$at_coordinate[ok] == table(xy)[xy]), all(is.na(ledger$at_coordinate[!ok])))
stopifnot(nrow(est) == 16, !anyDuplicated(est[c("group","season")]))
for (g in c("Pooled", unique(raw$species))) {
  for (s in c("All", unique(raw$season))) {
    keep <- (g == "Pooled" | raw$species == g) & (s == "All" | raw$season == s)
    d <- raw[keep & ok, ]
    e <- subset(est, group == g & season == s)
    model <- lm(depth_mm ~ length_mm, data = d)
    expected <- c(cor(d$length_mm, d$depth_mm), unname(coef(model)), range(d$length_mm))
    reported <- c(e$r, e$intercept, e$slope, e$x_min, e$x_max)
    stopifnot(nrow(e) == 1, e$n == nrow(d), e$excluded == sum(keep & !ok),
              max(abs(reported - expected)) < 1e-9, (e$r < 0) == (g == "Pooled"))
  }
}
message("R verified 344 records, all exclusions and ties, 16 counts, correlations, fits and ranges.")
