#!/usr/bin/env Rscript

args <- commandArgs(trailingOnly = TRUE)
base_dir <- if (length(args) >= 1) {
  normalizePath(args[[1]], winslash = "/", mustWork = TRUE)
} else {
  normalizePath(file.path("aim1_simulation_example", "paper_run"), winslash = "/", mustWork = TRUE)
}
talk_fig_dir <- if (length(args) >= 2) {
  normalizePath(args[[2]], winslash = "/", mustWork = FALSE)
} else {
  normalizePath(file.path("figures", "policy_simulation"), winslash = "/", mustWork = FALSE)
}

tab_dir <- file.path(base_dir, "tables")
fig_dir <- file.path(base_dir, "figures")
dir.create(fig_dir, showWarnings = FALSE, recursive = TRUE)
dir.create(talk_fig_dir, showWarnings = FALSE, recursive = TRUE)

summary_path <- file.path(tab_dir, "sim_time_series_summary.csv")
if (!file.exists(summary_path)) {
  stop("Missing sim_time_series_summary.csv. Run simulate_cee_vs_incremental.py first.")
}

d <- read.csv(summary_path, stringsAsFactors = FALSE)
t_mid <- floor(max(d$time) / 2)

band_limits <- function(mean_col, sd_col) {
  lo <- d[[mean_col]] - 1.96 * d[[sd_col]]
  hi <- d[[mean_col]] + 1.96 * d[[sd_col]]
  list(lo = lo, hi = hi)
}

save_plot <- function(stem, width, height, draw_fun) {
  pdf_path <- file.path(fig_dir, paste0(stem, ".pdf"))
  png_path <- file.path(fig_dir, paste0(stem, ".png"))

  pdf(pdf_path, width = width, height = height)
  draw_fun()
  dev.off()

  png(png_path, width = width, height = height, units = "in", res = 220)
  draw_fun()
  dev.off()

  c(pdf_path, png_path)
}

draw_policy_probs <- function(show_bands = TRUE) {
  pos_band <- band_limits("p_pos_mean", "p_pos_sd")
  neg_band <- band_limits("p_neg_mean", "p_neg_sd")
  y_left <- if (show_bands) {
    range(c(pos_band$lo, pos_band$hi, neg_band$lo, neg_band$hi), na.rm = TRUE)
  } else {
    range(c(d$p_pos_mean, d$p_neg_mean), na.rm = TRUE)
  }
  plot(
    d$time, d$p_pos_mean,
    type = "n",
    ylim = c(max(0.05, y_left[1]), min(0.95, y_left[2])),
    xlab = "Decision time",
    ylab = "TS treatment probability (state 1)",
    main = if (show_bands) {
      "TS probabilities in state 1 by latent type"
    } else {
      "TS probabilities in state 1 by latent type, no uncertainty bands"
    }
  )
  if (show_bands) {
    polygon(c(d$time, rev(d$time)), c(pos_band$lo, rev(pos_band$hi)),
            col = adjustcolor("#1b9e77", alpha.f = 0.18), border = NA)
    polygon(c(d$time, rev(d$time)), c(neg_band$lo, rev(neg_band$hi)),
            col = adjustcolor("#d95f02", alpha.f = 0.18), border = NA)
  }
  lines(d$time, d$p_pos_mean, col = "#1b9e77", lwd = 2)
  lines(d$time, d$p_neg_mean, col = "#d95f02", lwd = 2)
  abline(v = t_mid, lty = 2, col = "gray45")
  legend("bottomright", legend = c("U=+1", "U=-1"),
         col = c("#1b9e77", "#d95f02"), lwd = 2, bty = "n", cex = 0.9)
}

draw_direction <- function(mean_col, sd_col, title, color, show_band = TRUE) {
  band <- band_limits(mean_col, sd_col)
  y_rng <- if (show_band) {
    range(c(band$lo, band$hi, d[[mean_col]], 0), na.rm = TRUE)
  } else {
    range(c(d[[mean_col]], 0), na.rm = TRUE)
  }
  plot(
    d$time, d[[mean_col]],
    type = "n",
    ylim = y_rng,
    xlab = "Decision time",
    ylab = "State-1 policy-local incremental effect",
    main = title
  )
  if (show_band) {
    polygon(c(d$time, rev(d$time)), c(band$lo, rev(band$hi)),
            col = adjustcolor(color, alpha.f = 0.20), border = NA)
  }
  lines(d$time, d[[mean_col]], col = color, lwd = 2.4)
  abline(h = 0, lty = 2, col = "gray45")
  abline(v = t_mid, lty = 2, col = "gray45")
  if (show_band) {
    mtext("Across-replicate variability band: mean +/- 1.96 SD", side = 3, line = 0.2, cex = 0.8, col = "gray25")
  }
}

draw_two_panel <- function(show_bands = TRUE) {
  op <- par(mfrow = c(1, 2), mar = c(4.2, 4.4, 3.2, 1.0))
  on.exit(par(op))
  draw_policy_probs(show_bands = show_bands)
  draw_direction(
    "inc_deploy_mean", "inc_deploy_sd",
    if (show_bands) "Time-varying incremental effect" else "Time-varying incremental effect, no uncertainty bands",
    "#1f78b4", show_band = show_bands
  )
}

draw_three_panel <- function() {
  op <- par(mfrow = c(1, 3), mar = c(4.2, 4.4, 3.2, 1.0))
  on.exit(par(op))
  draw_direction("inc_g1_mean", "inc_g1_sd", "g=1", "#4daf4a", show_band = TRUE)
  draw_direction("inc_deploy_mean", "inc_deploy_sd", "Deployable g", "#1f78b4", show_band = TRUE)
  draw_direction("inc_oracle_mean", "inc_oracle_sd", "Oracle g=U", "#984ea3", show_band = TRUE)
}

generated <- c(
  save_plot("sim_policy_probs_by_type", 8, 4.8, function() draw_policy_probs(TRUE)),
  save_plot("sim_policy_probs_by_type_no_uncertainty", 8, 4.8, function() draw_policy_probs(FALSE)),
  save_plot("sim_incremental_g1_state1", 8, 4.8, function() {
    draw_direction("inc_g1_mean", "inc_g1_sd", "State-1 incremental effect, g=1", "#4daf4a", TRUE)
  }),
  save_plot("sim_incremental_g1_state1_no_uncertainty", 8, 4.8, function() {
    draw_direction("inc_g1_mean", "inc_g1_sd", "State-1 incremental effect, g=1", "#4daf4a", FALSE)
  }),
  save_plot("sim_incremental_deployable_g_state1", 8, 4.8, function() {
    draw_direction("inc_deploy_mean", "inc_deploy_sd", "State-1 incremental effect, deployable g", "#1f78b4", TRUE)
  }),
  save_plot("sim_incremental_deployable_g_state1_no_uncertainty", 8, 4.8, function() {
    draw_direction("inc_deploy_mean", "inc_deploy_sd", "State-1 incremental effect, deployable g", "#1f78b4", FALSE)
  }),
  save_plot("sim_incremental_oracle_g_state1", 8, 4.8, function() {
    draw_direction("inc_oracle_mean", "inc_oracle_sd", "State-1 incremental effect, oracle g=U", "#984ea3", TRUE)
  }),
  save_plot("sim_incremental_oracle_g_state1_no_uncertainty", 8, 4.8, function() {
    draw_direction("inc_oracle_mean", "inc_oracle_sd", "State-1 incremental effect, oracle g=U", "#984ea3", FALSE)
  }),
  save_plot("sim_two_panel_policy_incremental", 11.2, 4.6, function() draw_two_panel(TRUE)),
  save_plot("sim_two_panel_policy_incremental_no_uncertainty", 11.2, 4.6, function() draw_two_panel(FALSE)),
  save_plot("sim_incremental_g_three_panel", 12, 4.6, draw_three_panel)
)

copied <- file.copy(generated, file.path(talk_fig_dir, basename(generated)), overwrite = TRUE)
if (!all(copied)) {
  warning("Some figure files were not copied to the talk folder.")
}

manifest <- file.path(talk_fig_dir, "README.md")
writeLines(
  c(
    "# Policy Simulation Figures",
    "",
    "Generated by `aim1_simulation_example/make_policy_talk_figures.R` from refreshed simulation CSVs.",
    "",
    paste0("Source figure folder: `", fig_dir, "`"),
    "",
    "## Files",
    "",
    paste0("- `", basename(generated), "`")
  ),
  manifest
)

message("Wrote figures to ", normalizePath(fig_dir, winslash = "/"))
message("Copied talk figures to ", normalizePath(talk_fig_dir, winslash = "/"))
