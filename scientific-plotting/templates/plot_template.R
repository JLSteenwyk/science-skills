#!/usr/bin/env Rscript
# Publication figure template: ggplot2 + ggpubfigs (colorblind-friendly)
# Cite: Steenwyk JL, Rokas A. 2021. Microbiol Resour Announc 10(44):e00871-21. doi:10.1128/MRA.00871-21

suppressPackageStartupMessages({
  library(ggplot2)
  library(ggpubfigs)
})

# ---- Data -------------------------------------------------------------------
# Replace with: df <- read.csv("data.csv")
set.seed(1)
df <- data.frame(
  group = factor(rep(c("Control", "Drug A", "Drug B"), each = 20),
                 levels = c("Control", "Drug A", "Drug B")),
  value = c(rnorm(20, 10, 2), rnorm(20, 13, 2), rnorm(20, 8, 2))
)

# ---- Colors: one fixed mapping reused across all figures --------------------
group_cols <- setNames(friendly_pal("ito_seven")[seq_len(nlevels(df$group))],
                       levels(df$group))

# ---- Plot: box and observations side by side ---------------------------------
# A dot takes up roughly 1/26 of the usable height at this print size.
# Stack close observations horizontally. Keep all measured y coordinates exact.
point_lanes <- function(values, gap) {
  ends <- rep(-Inf, 5)
  lanes <- integer(length(values))
  for (i in order(values)) {
    lane <- which(values[i] - ends >= gap)[1]
    if (is.na(lane)) stop("Points need more space. Widen the group or split it into panels.")
    ends[lane] <- values[i]
    lanes[i] <- lane - 1
  }
  lanes
}
observed <- df[!is.na(df$value), ]
span <- diff(range(observed$value))
gap <- if (span > 0) span / 26 else 1
observed$lane <- ave(observed$value, observed$group, FUN = function(v) point_lanes(v, gap))
observed$index <- as.numeric(observed$group)
labels <- paste0(levels(df$group), "\nn = ", table(observed$group))
p <- ggplot(observed, aes(x = index, y = value, group = group, fill = group)) +
  geom_boxplot(width = .26, outlier.shape = NA, alpha = .6, linewidth = .32) +
  geom_point(aes(x = index + .24 + .085*lane, color = group), size = 1.25, shape = 16) +
  scale_fill_manual(values = group_cols) +
  scale_color_manual(values = group_cols) +
  scale_x_continuous(breaks = seq_along(labels) + .12, labels = labels,
                     limits = c(.62, length(labels) + .62), expand = c(0, 0)) +
  labs(x = NULL, y = expression("Simulated growth rate (h"^-1*")")) +
  theme_simple() +
  theme(legend.position = "none",
        axis.text.x = element_text(size = 9), axis.text.y = element_text(size = 9),
        axis.title.y = element_text(size = 10), axis.line = element_line(linewidth = .3),
        axis.ticks = element_line(linewidth = .3))

# ---- Export at final print size ----------------------------------------------
# Keep palette RGB values consistent across raster and vector exports.
if (capabilities("cairo")) options(bitmapType = "cairo")
pdf_device <- if (capabilities("cairo")) cairo_pdf else pdf
ggsave("figure.pdf", p, device = pdf_device, width = 89, height = 70, units = "mm")
ggsave("figure.png", p, width = 89, height = 70, units = "mm", dpi = 300, bg = "white")

message("ggplot2 ", packageVersion("ggplot2"), "; ggpubfigs ", packageVersion("ggpubfigs"))
