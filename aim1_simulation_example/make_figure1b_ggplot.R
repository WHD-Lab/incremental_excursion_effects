#!/usr/bin/env Rscript
# Person-specific vs run-level state-1 CEE: faceted densities (shared x, free y)
# so wide person-level spread does not flatten the run-level peak.
# Usage: Rscript make_figure1b_ggplot.R [path_to_aim1_simulation_example]

suppressPackageStartupMessages({
  if (!requireNamespace("ggplot2", quietly = TRUE)) {
    install.packages("ggplot2", repos = "https://cloud.r-project.org")
  }
  library(ggplot2)
})

args <- commandArgs(trailingOnly = TRUE)
base_dir <- if (length(args) >= 1) {
  normalizePath(args[[1]], winslash = "/", mustWork = TRUE)
} else {
  normalizePath(getwd(), winslash = "/", mustWork = TRUE)
}

tab_dir <- file.path(base_dir, "tables")
fig_dir <- file.path(base_dir, "figures")
dir.create(fig_dir, showWarnings = FALSE, recursive = TRUE)

person_path <- file.path(tab_dir, "cee_state1_person_level.csv")
mc_path <- file.path(tab_dir, "cee_state1_mc_aggregate.csv")
if (!file.exists(person_path) || !file.exists(mc_path)) {
  stop("Missing CSV. Run simulate_cee_vs_incremental.py first (writes tables/*.csv).")
}

person <- read.csv(person_path, stringsAsFactors = FALSE)
mc <- read.csv(mc_path, stringsAsFactors = FALSE)

layer_person <- "Person-specific (MRT, state 1)"
layer_mc <- "Run-level aggregate (state 1)"

d_person <- data.frame(
  x = person$cee_person_s1,
  layer = layer_person,
  stringsAsFactors = FALSE
)
d_mc <- data.frame(
  x = mc$cee_s1_aggregate,
  layer = layer_mc,
  stringsAsFactors = FALSE
)
d <- rbind(d_person, d_mc)
d$layer <- factor(d$layer, levels = c(layer_person, layer_mc))

col_person <- "#2166AC"
col_mc <- "#B2182B"

# Facet: same x (comparable CEE scale), free_y (each density uses full height)
p_facet <- ggplot(d, aes(x = x, fill = layer)) +
  facet_wrap(~layer, ncol = 1, scales = "free_y", strip.position = "top") +
  geom_density(alpha = 0.55, color = "#333333", linewidth = 0.35, bw = "nrd0", adjust = 1) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "gray35", linewidth = 0.35) +
  scale_fill_manual(values = c(col_person, col_mc), guide = "none") +
  labs(
    title = "State-1 CEE: person-level heterogeneity vs. run-level aggregate",
    subtitle = paste0(
      "Shared horizontal axis (estimated state-1 contrast); separate vertical scales so both densities are readable. ",
      "Person-level n = ", nrow(d_person), "; one aggregate per Monte Carlo run, n = ", nrow(d_mc), "."
    ),
    x = "Estimated state-1 contrast (outcome under treatment minus control)",
    y = "Density"
  ) +
  theme_bw(base_size = 11) +
  theme(
    plot.title = element_text(face = "bold"),
    plot.subtitle = element_text(size = 8.5, color = "gray25"),
    strip.text = element_text(face = "bold"),
    strip.background = element_rect(fill = "gray92", color = "gray70"),
    panel.spacing = unit(0.9, "lines")
  )

out_pdf <- file.path(fig_dir, "sim_person_specific_cee_state1_ggplot.pdf")
ggsave(out_pdf, plot = p_facet, width = 8, height = 6.2, device = "pdf")
message("Wrote ", normalizePath(out_pdf, winslash = "/"))

# Optional: peak-normalized overlay (shape comparison on one panel)
dens_person <- density(d_person$x, bw = "nrd0", adjust = 1)
dens_mc <- density(d_mc$x, bw = "nrd0", adjust = 1.2)
dn_person <- data.frame(
  x = dens_person$x,
  y = dens_person$y / max(dens_person$y),
  layer = layer_person
)
dn_mc <- data.frame(
  x = dens_mc$x,
  y = dens_mc$y / max(dens_mc$y),
  layer = layer_mc
)
dn <- rbind(dn_person, dn_mc)
dn$layer <- factor(dn$layer, levels = c(layer_person, layer_mc))

p_norm <- ggplot(dn, aes(x = x, y = y, color = layer, fill = layer)) +
  geom_line(linewidth = 0.9) +
  geom_ribbon(aes(ymin = 0, ymax = y), alpha = 0.2, color = NA) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "gray35", linewidth = 0.35) +
  scale_color_manual(values = c(col_person, col_mc), name = NULL) +
  scale_fill_manual(values = c(col_person, col_mc), name = NULL) +
  labs(
    title = "State-1 CEE (peak-normalized overlay)",
    subtitle = "Each curve scaled to unit maximum height for shape comparison only (not comparable density scale).",
    x = "Estimated state-1 contrast (outcome under treatment minus control)",
    y = "Density (relative to peak)"
  ) +
  theme_bw(base_size = 11) +
  theme(
    plot.title = element_text(face = "bold"),
    plot.subtitle = element_text(size = 8.5, color = "gray25"),
    legend.position = "bottom"
  )

out_norm <- file.path(fig_dir, "sim_person_specific_cee_state1_ggplot_overlay_norm.pdf")
ggsave(out_norm, plot = p_norm, width = 8, height = 4.6, device = "pdf")
message("Wrote ", normalizePath(out_norm, winslash = "/"))
