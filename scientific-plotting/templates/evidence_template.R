#!/usr/bin/env Rscript
# Two views of simulated paired RNA counts. Run in the desired output directory.
# Cite Steenwyk & Rokas (2021), doi:10.1128/MRA.00871-21, and Wickham (2016).
suppressPackageStartupMessages({
  library(ggplot2)
  library(ggpubfigs)
  library(grid)
})

# One row per plant. Each tissue has included and skipped full-length read counts.
reads <- data.frame(
  plant = paste0("P", 1:6),
  root_in = c(8, 12, 16, 21, 9, 24), root_out = c(32, 28, 64, 29, 21, 16),
  leaf_in = c(32, 33, 48, 35, 21, 18), leaf_out = c(8, 17, 12, 15, 9, 22)
)
stopifnot(!anyDuplicated(reads$plant), all(reads[-1] >= 0),
          all(reads$root_in + reads$root_out > 0), all(reads$leaf_in + reads$leaf_out > 0))
pairs <- transform(reads, root = 100 * root_in / (root_in + root_out),
                   leaf = 100 * leaf_in / (leaf_in + leaf_out), row = rev(seq_len(nrow(reads))))
pool <- rbind(root = c(sum(reads$root_in), sum(reads$root_out)),
              leaf = c(sum(reads$leaf_in), sum(reads$leaf_out)))
totals <- rowSums(pool)
cut <- 100 * pool[, 1] / totals
bars <- data.frame(row = c(2, 1, 2, 1), start = c(0, 0, cut), end = c(cut, 100, 100),
                   form = rep(c("included", "skipped"), each = 2), count = as.vector(pool))
ink <- setNames(friendly_pal("contrast_three"), c("included", "skipped", "cassette"))

# The two plots share a numeric scale and physical height.
percent_plot <- function(data, title) {
  ggplot(data) +
    scale_x_continuous(limits = c(0, 100), breaks = seq(0, 100, 25), expand = c(0, 0)) +
    labs(x = title, y = NULL) + theme_simple() +
    theme(axis.line.y = element_blank(), axis.ticks.y = element_blank(),
          axis.line.x = element_line(linewidth = .24), axis.ticks.x = element_line(linewidth = .24),
          axis.ticks.length = unit(1, "mm"), axis.title.x = element_text(size = 8.5, margin = margin(t = 3)),
          axis.text.x = element_text(size = 8), axis.text.y = element_text(size = 8, margin = margin(r = 5)),
          plot.margin = margin(0, 0, 0, 0), legend.position = "none")
}

composition <- percent_plot(bars, "Share of informative reads (%)") +
  geom_rect(aes(xmin = start, xmax = end, ymin = row - .285, ymax = row + .285, fill = form)) +
  geom_text(aes(x = (start + end)/2, y = row, label = count),
            color = "white", fontface = "bold", size = 8 / .pt) +
  scale_fill_manual(values = ink) +
  scale_y_continuous(breaks = c(2, 1), labels = paste0(c("Root", "Leaf"), "\nn = ", totals),
                     limits = c(.5, 2.5), expand = c(0, 0))
individual <- percent_plot(pairs, "Reads including exon 2 (%)") +
  geom_segment(aes(x = root, xend = leaf, y = row, yend = row), color = ink["included"], alpha = .55) +
  geom_point(aes(root, row), shape = 21, fill = "white", color = ink["included"], size = 2, stroke = .7) +
  geom_point(aes(leaf, row), shape = 15, color = ink["included"], size = 2) +
  scale_y_continuous(breaks = pairs$row, labels = pairs$plant, limits = c(.5, nrow(pairs) + .5),
                     expand = c(0, 0))

# Illustration in mm measured from the top left. Resizing requires reflowing the art.
width <- 178
height <- 119
X <- function(x) unit(x, "mm")
Y <- function(y) unit(height - y, "mm")
label <- function(x, y, text, size = 8, align = "centre", face = "plain", col = "black") {
  grid.text(text, X(x), Y(y), just = c(align, "centre"), gp = gpar(fontsize = size, fontface = face, col = col))
}
heading <- function(x, y, letter, text) {
  label(x, y, letter, 11, "left", "bold")
  label(x + 6, y, text, 9.4, "left")
}
transcript <- function(x, y, keep, scale = 1) {
  # The same exon glyph doubles as a compact key above the bars.
  color <- if (keep) ink["included"] else ink["skipped"]
  exons <- if (keep) 1:3 else c(1, 3)
  centers <- x + (seq_along(exons) - (length(exons) + 1)/2) * 10 * scale
  grid.rect(X(centers), Y(y), X(10 * scale), X(6 * scale),
            gp = gpar(fill = ifelse(exons == 2, ink["cassette"], color), col = "white", lwd = .9))
  if (scale == 1) label(centers, y, exons, face = "bold", col = ifelse(exons == 2, "black", "white"))
}
splice_row <- function(y, keep) {
  color <- if (keep) ink["included"] else ink["skipped"]
  grid.lines(X(c(6, 50)), Y(c(y, y)))
  centers <- c(10, 28, 46)
  grid.rect(X(centers), Y(y), X(8), X(5.2), gp = gpar(fill = c("white", ink["cassette"], "white")))
  label(centers, y, 1:3)
  t <- seq(0, 1, length.out = 65)
  for (ends in if (keep) list(c(14, 24), c(32, 42)) else list(c(14, 42))) {
    grid.lines(X(ends[1] + t * diff(ends)), Y(y - 2.6 - 5 * sin(pi * t)), gp = gpar(col = color, lwd = 1.6))
  }
  head <- arrow(type = "closed", length = X(1.5), angle = 22)
  grid.lines(X(c(53, 65)), Y(c(y, y)), arrow = head, gp = gpar(col = color, fill = color))
  transcript(87, y, keep)
  # Dashed translation and segments are hypothetical.
  grid.lines(X(c(107, 129)), Y(c(y, y)), arrow = head, gp = gpar(col = color, fill = color, lty = 2))
  for (dx in if (keep) c(-10, 0, 10) else c(-5, 5)) {
    edge <- if (dx == 0) ink["cassette"] else color
    grid.roundrect(X(150 + dx), Y(y), X(9.4), X(6), r = X(3),
                   gp = gpar(col = edge, fill = adjustcolor(edge, alpha.f = .12), lty = 2, lwd = 1.3))
  }
}

draw <- function() {
  grid.newpage()
  heading(4, 6, "a", "Skipping exon 2 could shorten the protein")
  label(174, 6, "Simulated data", 8, "right", "italic")
  label(c(28, 87, 150), 16, c("Splice junctions", "Observed RNA forms", "Proposed proteins"), 8.5, face = "bold")
  splice_row(32, TRUE)
  splice_row(50, FALSE)
  grid.lines(X(c(4, 174)), Y(c(59, 59)), gp = gpar(alpha = .25))
  heading(4, 66, "b", "Pooled reads by tissue")
  heading(92, 66, "c", sprintf("Higher inclusion in leaves for %d of %d plants", sum(pairs$leaf > pairs$root), nrow(pairs)))
  transcript(15, 75, TRUE, .48)
  transcript(54, 75, FALSE, .48)
  label(c(24, 63), 75, c("Included", "Skipped"), align = "left")
  grid.points(X(c(111, 140)), Y(c(75, 75)), pch = c(21, 15), size = X(2.6),
              gp = gpar(col = ink["included"], fill = "white", lwd = 1.3))
  label(c(115, 144), 75, c("Root", "Leaf"), align = "left")
  place <- function(plot, center) {
    print(plot, vp = viewport(X(center), Y(99), X(76), X(34)))
  }
  place(composition, 45)
  place(individual, 132)
}

# Keep palette RGB values consistent across raster and vector exports.
if (capabilities("cairo")) options(bitmapType = "cairo")
pdf_device <- if (capabilities("cairo")) cairo_pdf else pdf
pdf_device("evidence.pdf", width = width/25.4, height = height/25.4)
draw()
invisible(dev.off())
png("evidence.png", width = width, height = height, units = "mm", res = 300)
draw()
invisible(dev.off())
message("R ", getRversion(), ", ggplot2 ", packageVersion("ggplot2"), ", ggpubfigs ", packageVersion("ggpubfigs"))
