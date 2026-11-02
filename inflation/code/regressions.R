library(fixest)
library(readr)

script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
script_path <- normalizePath(sub("^--file=", "", script_arg), mustWork = TRUE)
root <- dirname(dirname(script_path))
data <- read_csv(file.path(root, "input", "2026_cpi_climate.csv"), show_col_types = FALSE)
stopifnot(all(data$aggregation_weight == "population"))
stopifnot(!anyDuplicated(data[c("wbcode", "date")]))
output <- file.path(root, "results", "2026_europe")
dir.create(output, recursive = TRUE, showWarnings = FALSE)
NL <- 11

for (category in c("CPI0100", "CPIPROCX", "CPIUNPROC")) {
  formula <- as.formula(paste0(
    "dl", category,
    " ~ l(Tmean_d,0:NL) + l(Tmean_m_i_Tmean_d,0:NL) | wbcode[year] + date + wbcodemon"
  ))
  model <- feols(formula, data, panel.id = ~wbcode + date)
  prefix <- file.path(output, paste0(category, "_population_Tmean_lintren_lag"))
  write.csv(model$coefficients, paste0(prefix, "_coef_lagN11.csv"))
  write.csv(vcov(model), paste0(prefix, "_cov_lagN11.csv"))
  capture.output(summary(model), file = paste0(prefix, "_summary.txt"))
}
capture.output(sessionInfo(), file = file.path(output, "R_session_info.txt"))