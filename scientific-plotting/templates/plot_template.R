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

# ---- Plot: show the data (box + jittered points) ----------------------------
p <- ggplot(df, aes(x = group, y = value, fill = group)) +
  geom_boxplot(width = 0.5, outlier.shape = NA, alpha = 0.6) +
  geom_jitter(aes(color = group), width = 0.12, size = 1.5, alpha = 0.8) +
  scale_fill_manual(values = group_cols) +
  scale_color_manual(values = group_cols) +
  # plotmath superscripts render on every device (Unicode superscripts fail in pdf())
  labs(x = NULL, y = expression("Growth rate (h"^-1*")")) +
  theme_simple() +
  theme(legend.position = "none")

# ---- Export at final print size ----------------------------------------------
ggsave("figure.pdf", p, width = 89, height = 70, units = "mm")
ggsave("figure.png", p, width = 89, height = 70, units = "mm", dpi = 300)

message("ggplot2 ", packageVersion("ggplot2"), "; ggpubfigs ", packageVersion("ggpubfigs"))
