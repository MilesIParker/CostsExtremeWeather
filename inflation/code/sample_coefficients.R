library(MASS)

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 4) {
  stop("Usage: sample_coefficients.R COEFFICIENTS_DIR OUTPUT_DIR SAMPLES SEED")
}
coefficient_dir <- normalizePath(args[1], mustWork = TRUE)
output_dir <- args[2]
samples <- as.integer(args[3])
seed <- as.integer(args[4])
stopifnot(is.finite(samples), samples > 0, is.finite(seed))
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

for (category in c("CPI0100", "CPIPROCX", "CPIUNPROC")) {
  prefix <- file.path(coefficient_dir, paste0(category, "_population_Tmean_lintren_lag"))
  coefficients <- read.csv(paste0(prefix, "_coef_lagN11.csv"), row.names = 1)
  covariance <- as.matrix(read.csv(
    paste0(prefix, "_cov_lagN11.csv"), row.names = 1, check.names = FALSE
  ))
  terms <- rownames(covariance)
  stopifnot(all(terms %in% rownames(coefficients)),
            isTRUE(all.equal(covariance, t(covariance), tolerance = 1e-12)))
  set.seed(seed)
  draws <- MASS::mvrnorm(
    n = samples,
    mu = coefficients[terms, "x"],
    Sigma = covariance[terms, terms, drop = FALSE]
  )
  colnames(draws) <- terms
  write.csv(draws, file.path(output_dir, paste0(category, "_coefficient_draws.csv")),
            row.names = FALSE, quote = TRUE)
  cat("Generated", samples, "coefficient draws for", category, "\n")
}
capture.output(sessionInfo(), file = file.path(output_dir, "R_sampling_session_info.txt"))
