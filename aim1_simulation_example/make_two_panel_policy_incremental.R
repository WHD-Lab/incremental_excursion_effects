#!/usr/bin/env Rscript

args <- commandArgs(trailingOnly = TRUE)
base_dir <- if (length(args) >= 1) {
  normalizePath(args[[1]], winslash = "/", mustWork = TRUE)
} else {
  normalizePath(getwd(), winslash = "/", mustWork = TRUE)
}

tab_dir <- file.path(base_dir, "tables")
fig_dir <- file.path(base_dir, "figures")
dir.create(fig_dir, showWarnings = FALSE, recursive = TRUE)

summary_path <- file.path(tab_dir, "sim_time_series_summary.csv")
if (!file.exists(summary_path)) {
  stop("Missing sim_time_series_summary.csv. Run simulate_cee_vs_incremental.py first.")
}

d <- read.csv(summary_path, stringsAsFactors = FALSE)
t_mid <- floor(max(d$time) / 2)

draw_panel <- function(device_fun, out_path) {
  device_fun(out_path, width = 11.2, height = 4.6)
  op <- par(no.readonly = TRUE)
  on.exit({
    par(op)
    dev.off()
  })

  par(mfrow = c(1, 2), mar = c(4.2, 4.4, 3.2, 1.0), oma = c(0, 0, 0, 0))

  y_left <- range(c(d$p_pos_lo, d$p_pos_hi, d$p_neg_lo, d$p_neg_hi), na.rm = TRUE)
  plot(
    d$time, d$p_pos_mean,
    type = "n",
    ylim = c(max(0.05, y_left[1]), min(0.95, y_left[2])),
    xlab = "Decision time",
    ylab = "Treatment probability",
    main = "Thompson sampling in state 1"
  )
  polygon(
    c(d$time, rev(d$time)),
    c(d$p_pos_lo, rev(d$p_pos_hi)),
    col = adjustcolor("#1b9e77", alpha.f = 0.18),
    border = NA
  )
  polygon(
    c(d$time, rev(d$time)),
    c(d$p_neg_lo, rev(d$p_neg_hi)),
    col = adjustcolor("#d95f02", alpha.f = 0.18),
    border = NA
  )
  lines(d$time, d$p_pos_mean, col = "#1b9e77", lwd = 2)
  lines(d$time, d$p_neg_mean, col = "#d95f02", lwd = 2)
  abline(v = t_mid, lty = 2, col = "gray45")
  legend(
    "bottomright",
    legend = c("U=+1", "U=-1"),
    col = c("#1b9e77", "#d95f02"),
    lwd = 2,
    bty = "n",
    cex = 0.9
  )

  y_right <- range(c(d$inc_deploy_lo, d$inc_deploy_hi, 0), na.rm = TRUE)
  plot(
    d$time, d$inc_deploy_mean,
    type = "n",
    ylim = y_right,
    xlab = "Decision time",
    ylab = "Incremental effect",
    main = "Time-varying incremental effect"
  )
  polygon(
    c(d$time, rev(d$time)),
    c(d$inc_deploy_lo, rev(d$inc_deploy_hi)),
    col = adjustcolor("#1f78b4", alpha.f = 0.18),
    border = NA
  )
  lines(d$time, d$inc_deploy_mean, col = "#1f78b4", lwd = 2)
  abline(h = 0, lty = 2, col = "gray45")
  abline(v = t_mid, lty = 2, col = "gray45")
  mtext("Deployable direction with pointwise 95% Monte Carlo bands", side = 3, line = 0.2, cex = 0.8, col = "gray25")
}

pdf_path <- file.path(fig_dir, "sim_two_panel_policy_incremental.pdf")
png_path <- file.path(fig_dir, "sim_two_panel_policy_incremental.png")

draw_panel(pdf, pdf_path)
draw_panel(function(path, width, height) png(path, width = width, height = height, units = "in", res = 220), png_path)

message("Wrote ", normalizePath(pdf_path, winslash = "/"))
message("Wrote ", normalizePath(png_path, winslash = "/"))
