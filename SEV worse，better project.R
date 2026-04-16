library(dplyr)
library(tidyr)
library(purrr)
start.year = 1990
setwd("D:/桌面/COPD date2023/SEV")
files = fs::dir_ls("27", recurse = TRUE, glob = "*.xlsx") 

data_SEV_204 = map_dfr(set_names(files), read_xlsx) %>%
  filter(metric == 'Rate') %>%
  filter(location %in% unique(W$location))%>%
  mutate(age = map_chr(age, ~ strsplit(.x, split = ' ')[[1]][1])) %>% #去掉year
  mutate(age = map_chr(age, ~ ifelse(.x == '<5', '0-4', .x))) %>% 
  dplyr::select(-metric,-measure) %>% 
  dplyr::rename(rate = val,
                rate_upper = upper,
                rate_lower = lower) %>% 
  #select(-rate_upper,-rate_lower)%>%
  mutate(rate = rate/100,
         rate_upper = rate_upper/100,
         rate_lower = rate_lower/100)%>%
  distinct() %>%  #去除重复值
  filter(year >= start.year)%>%
  filter(!age %in% c('All','Age-standardized','0-4','5-9','10-14'),
         !sex %in% 'Both' )
length(unique(data_SEV_204$location))
set.seed(0)

# -----------------------------
# Step 1: 预处理
# -----------------------------
df <- data_SEV_204 %>%
  arrange(year) %>%
  group_by(location, sex, rei, age) %>%
  mutate(rate = pmin(pmax(rate, 1e-9), 1 - 1e-9),  # 裁剪 rate 避免 0/1
         log_rate = log(rate),
         d = log_rate - lag(log_rate)) %>%
  ungroup()
# -----------------------------
delta_samples <- df %>%
  filter(year <= 2023) %>%
  group_by(location, sex, rei, age) %>%
  summarise(
    delta = mean(d, na.rm = TRUE),  # 用历史 log(rate) 变化率均值
    .groups = "drop"
  )

# -----------------------------
# Step 2.1: Reference 情景用均值
# -----------------------------
ref_deltas <- delta_samples %>%
  group_by(location, sex, rei, age) %>%
  summarise(delta_ref = mean(delta, na.rm = TRUE), .groups = "drop")

# -----------------------------
# Step 2.2: 全局分位数 (p15 / p85)
# -----------------------------
percentiles <- delta_samples %>%
  group_by(sex, rei, age) %>%
  summarise(
    p15 = quantile(delta, 0.15, na.rm = TRUE),
    p85 = quantile(delta, 0.85, na.rm = TRUE),
    .groups = "drop"
  )

# -----------------------------
# Step 3: 生成 future_years_group
# -----------------------------
future_years_group <- df %>%
  filter(year == 2023) %>%
  distinct(location, sex, rei, age) %>%
  tidyr::crossing(year = 2024:2050)


# -----------------------------
# Step 4: Reference 情景 → 向量化模拟 + 不确定性
# -----------------------------
n_sims <- 500
logit_rates <- df %>% mutate(logit_rate = qlogis(rate))

logit_rate_2023 <- logit_rates %>%
  filter(year == 2023) %>%
  select(location, sex, rei, age, logit_rate_2023 = logit_rate)

future_ref_UI <- future_years_group %>%
  left_join(logit_rate_2023, by = c("location","sex","rei","age")) %>%
  left_join(ref_deltas, by = c("location","sex","rei","age")) %>%
  # 计算未来 logit_rate 的均值矩阵
  mutate(logit_mean = logit_rate_2023 + delta_ref * (year - 2023)) %>%
  select(location, sex, rei, age, year, logit_mean)

# 创建模拟矩阵: 每行是一个 location/sex/rei/age/year，列是 500 次模拟
sim_matrix <- matrix(rnorm(n = nrow(future_ref_UI) * n_sims, 
                           mean = future_ref_UI$logit_mean, 
                           sd = 0.05), 
                     nrow = nrow(future_ref_UI), 
                     ncol = n_sims)

# 转换回概率
sim_matrix <- plogis(sim_matrix)

# 计算中位数和 95% UI
future_ref_UI <- future_ref_UI %>%
  mutate(
    rate_med   = apply(sim_matrix, 1, median),
    rate_lower = apply(sim_matrix, 1, quantile, probs = 0.025),
    rate_upper = apply(sim_matrix, 1, quantile, probs = 0.975),
    scenario   = "reference"
  ) %>%
  select(location, sex, rei, age, year, rate_med, rate_lower, rate_upper, scenario)
# -----------------------------
# Step 5: Better / Worse 情景
# -----------------------------
scenario_deltas <- ref_deltas %>%
  left_join(percentiles, by = c("sex", "rei", "age")) %>%
  rowwise() %>%
  mutate(
    delta_better_raw = ifelse(delta_ref >= 0, p15, p85),
    delta_worse_raw  = ifelse(delta_ref >= 0, p85, p15),
    
    # 修正逻辑：确保 better < reference < worse
    delta_better = ifelse(delta_better_raw >= delta_ref,
                          delta_ref - abs(delta_ref)*0.05,
                          delta_better_raw),
    delta_worse  = ifelse(delta_worse_raw <= delta_ref,
                          delta_ref + abs(delta_ref)*0.05,
                          delta_worse_raw)
  ) %>%
  ungroup()

# -----------------------------
# Step 6: 拼接历史 + 三情景
# -----------------------------
future_scenarios <- future_years_group %>%
  left_join(logit_rate_2023, by = c("location", "sex", "rei", "age")) %>%
  left_join(scenario_deltas, by = c("location", "sex", "rei", "age")) %>%
  mutate(
    logit_rate_worse  = logit_rate_2023 + delta_worse  * (year - 2023),
    logit_rate_better = logit_rate_2023 + delta_better * (year - 2023),
    rate_worse  = plogis(logit_rate_worse),
    rate_better = plogis(logit_rate_better)
  ) %>%
  select(location, sex, rei, age, year, rate_worse, rate_better) %>%
  pivot_longer(
    cols = starts_with("rate_"),
    names_to = "scenario",
    names_prefix = "rate_",
    values_to = "rate"
  ) %>%
  mutate(rate_lower = NA_real_, rate_upper = NA_real_)
rm(df_SEV_scenarios)
# 历史 + 三情景拼接
df_SEV_scenarios <- df %>%
  filter(year >= 1990, year <= 2023) %>%
  select(location, sex, rei, age, year, rate) %>%
  mutate(scenario = "historical", rate_lower = NA_real_, rate_upper = NA_real_) %>%
  bind_rows(
    future_ref_UI %>%
      rename(rate = rate_med) %>%
      select(location, sex, rei, age, year, rate, rate_lower, rate_upper, scenario),
    future_scenarios %>%
      select(location, sex, rei, age, year, rate, rate_lower, rate_upper, scenario)
  ) %>%
  arrange(location, sex, rei, age, year, scenario)
write.xlsx(df_SEV_scenarios, 'D:/桌面/2023结果/预测/W/SEV.xlsx')

rm(delta_samples,df,future_ref_UI,future_scenarios,future_years_group,logit_rate_2023,logit_rates,percentiles,ref_deltas,scenario_deltas,sim_matrix)
