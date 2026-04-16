forecast_sdi_three_scenarios_C <- function(
    data,
    value_col = "SDI",
    forecast_years = 2024:2050,
    sample_n = 1000
) {
  library(dplyr)
  library(purrr)
  library(tidyr)
  
  # logit/expit
  logit <- function(p) log(p / (1 - p))
  expit <- function(x) 1 / (1 + exp(-x))
  
  # rename input
  data <- data %>% rename(SDI = !!sym(value_col))
  locations <- unique(data$location)
  omega_grid <- seq(0, 10, by = 0.25)
  
  all_ref <- list()
  all_deltas <- list()
  
  for (loc in locations) {
    df_loc <- data %>% filter(location == loc) %>% arrange(year)
    years_full <- df_loc$year
    sdi_full <- df_loc$SDI
    sdi_logit <- logit(sdi_full)
    last_logit <- tail(sdi_logit, 1)
    
    # ---------- Step 1: 计算 ω 的 RMSE ----------
    train <- df_loc %>% filter(year <= 2013)
    valid <- df_loc %>% filter(year == 2023) %>% pull(SDI)
    valid_logit <- logit(valid)
    
    omega_stats <- map_dfr(omega_grid, function(omega) {
      diffs <- diff(logit(train$SDI))
      weights <- (train$year[-1] - min(train$year) + 1)^omega
      delta_hat <- sum(diffs * weights) / sum(weights)
      pred_2023 <- tail(logit(train$SDI), 1) + delta_hat * (2023 - 2013)
      rmse <- sqrt((pred_2023 - valid_logit)^2)
      tibble(omega = omega, rmse = rmse, delta = delta_hat)
    })
    
    # ω 的选择概率
    omega_stats <- omega_stats %>%
      mutate(prob = 1 / (rmse + 1e-6)) %>%
      mutate(prob = prob / sum(prob))
    
    # ---------- Step 2: Bootstrap Reference ----------
    omega_samples <- sample(omega_stats$omega,
                            size = sample_n,
                            replace = TRUE,
                            prob = omega_stats$prob)
    
    delta_samples <- map_dbl(omega_samples, function(omega) {
      diffs <- diff(sdi_logit)
      weights <- (years_full[-1] - min(years_full) + 1)^omega
      sum(diffs * weights) / sum(weights)
    })
    
    future_matrix <- sapply(forecast_years - 2023, function(yr_diff) {
      expit(last_logit + delta_samples * yr_diff)
    })
    
    future_df <- as.data.frame(future_matrix)
    colnames(future_df) <- forecast_years
    future_df$sample_id <- 1:sample_n
    future_long <- future_df %>%
      pivot_longer(cols = -sample_id,
                   names_to = "year",
                   values_to = "SDI") %>%
      mutate(location = loc,
             year = as.integer(year))
    all_ref[[loc]] <- future_long
    
    # ---------- Step 3: 保存 delta 样本 ----------
    all_deltas[[loc]] <- tibble(location = loc, delta = delta_samples)
  }
  
  ref_samples <- bind_rows(all_ref)
  delta_all <- bind_rows(all_deltas)
  
  # Reference 汇总 (中位数 + UI)
  ref_summary <- ref_samples %>%
    group_by(location, year) %>%
    summarise(
      SDI_med = median(SDI),
      SDI_lo = quantile(SDI, 0.025),
      SDI_hi = quantile(SDI, 0.975),
      .groups = "drop"
    ) %>%
    mutate(scenario = "reference") %>%
    rename(SDI = SDI_med)
  
  # ---------- Step 4: 计算全局 scaling ratio ----------
  global_delta <- delta_all %>% pull(delta)
  g_med <- quantile(global_delta, 0.50, na.rm = TRUE)
  g_p15 <- quantile(global_delta, 0.15, na.rm = TRUE)
  g_p85 <- quantile(global_delta, 0.85, na.rm = TRUE)
  
  scale_worse  <- g_p15 / g_med
  scale_better <- g_p85 / g_med
  
  # ---------- Step 5: 基于各国 reference delta 构造 worse/better ----------
  scen_list <- list()
  for (loc in locations) {
    delta_country <- delta_all %>% filter(location == loc) %>% pull(delta)
    delta_ref <- median(delta_country, na.rm = TRUE)
    
    delta_worse  <- delta_ref * scale_worse
    delta_better <- delta_ref * scale_better
    
    last_2023 <- data %>% filter(location == loc, year == 2023) %>% pull(SDI)
    logit_ref <- logit(last_2023)
    
    scen_df <- tibble(
      location = loc,
      year = forecast_years
    ) %>%
      mutate(
        logit_worse = logit_ref + delta_worse * (year - 2023),
        logit_better = logit_ref + delta_better * (year - 2023),
        worse = expit(logit_worse),
        better = expit(logit_better)
      ) %>%
      dplyr::select(location, year, worse, better) %>%
      pivot_longer(cols = c(worse, better),
                   names_to = "scenario",
                   values_to = "SDI") %>%
      mutate(SDI_lo = NA_real_, SDI_hi = NA_real_)
    
    scen_list[[loc]] <- scen_df
  }
  
  scen_df <- bind_rows(scen_list)
  
  # ---------- Step 6: 合并三情景 ----------
  final <- bind_rows(
    ref_summary %>%
      dplyr::select(location, year, SDI, SDI_lo, SDI_hi, scenario),
    scen_df
  ) %>%
    arrange(location, year, scenario)
  
  return(list(
    samples = ref_samples,
    deltas = delta_all,
    scenarios = final
  ))
}



result <- forecast_sdi_three_scenarios_C (data_SDI, value_col = "SDI")
# 三情景预测
scenarios <- result$scenarios
head(scenarios)
# 历史数据 (1990–2023)，格式化成和 scenarios 一致
history_df <- data_SDI %>%
  filter(year <= 2023) %>%    # 只保留历史
  dplyr::select(location, year, SDI) %>%
  mutate(
    scenario = "historical",
    SDI_lo = NA_real_,
    SDI_hi = NA_real_
  )

# 预测结果 (2024–2050) 来自函数
result <- forecast_sdi_three_scenarios_C (df, value_col = "SDI")
scenarios <- result$scenarios

# 合并
all_sdi <- bind_rows(history_df, scenarios) %>%
  arrange(location, year, scenario)


# 假设你的历史数据叫 data，包含 location, year, SDI
# result$scenarios 是预测三种前景
scenarios <- result$scenarios
history <- df %>% filter(year <= 2023)

