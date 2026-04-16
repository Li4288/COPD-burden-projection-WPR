# 按顺序加载包
{
  library(MASS)
  library(nlme)
  library(segmented)
  library(demography)
  
  library(tidyverse)
  options(dplyr.summarise.inform = FALSE) # 不显示summarise提醒
  library(fs) # 用于读取文件路径
  library(readxl) # 读excel文件
  library(openxlsx) # 写excel文件
  library(broom) # 整理模型结果
  library(grid) # 颜色渐变
  library(forestploter) # 画森林图
  
  
  library(ggmap) # 画地图
  library(cowplot) # 一页多图
  library(ggplot2)
  library(Metrics) # 度量 rmse
  options(warn = -1) # 不显示警告
  library(zoo)
  library(tseries)
  library(forecast)
  
  library(mgcv)             # 加载包
  library(sf)
}
####SEV处理与预测####
###读取SEV数据###
start.year = 1990
setwd("D:/桌面/COPD date2023/SEV")#GBD 2023 data
files = fs::dir_ls("27", recurse = TRUE, glob = "*.xlsx") 

data_SEV_204 = map_dfr(set_names(files), read_xlsx) %>%
  filter(metric == 'Rate') %>%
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
unique(data_SEV_204$rei)
length(unique(data_SEV_204$year))
length(unique(data_SEV_reference$age))
SEV <- SEV %>%
  mutate(scenario = if_else(year >= 1990 & year <= 2023, "historical", scenario))
data_SEV_reference = SEV%>%
  filter(scenario %in% c('historical','reference')) %>%
  select(-scenario)%>%
  distinct()
data_SEV_better = SEV%>%
  filter(scenario %in% c('historical','better')) %>%
  select(-scenario,-rate_lower,-rate_upper)%>%
  distinct()

data_SEV_worse = SEV%>%
  filter(scenario %in% c('historical','worse')) %>%
  select(-scenario,-rate_lower,-rate_upper)%>%
  distinct()

####reference的jointPAF####
file_path_2 <- "D:/桌面/COPD date2023/RR.xlsx" #GBD 2023 data
rr = read_excel(file_path_2)%>%
  dplyr::select(rei,RR)

# 获取最大RR
rr_max <- rr %>%
  group_by(rei) %>%
  summarise(RR_max = max(RR))

# 计算PAF
data_PAF_reference<- data_SEV_reference%>%
  left_join(rr_max, by = "rei") %>%
  mutate(PAF = 1 - 1 / (rate * (RR_max - 1) + 1))

###联合PAF的计算###
PAF_data_reference <- data_PAF_reference%>%
  dplyr::select(- rate,- RR_max)
# 将 PAF 数据转换为命名向量
PAF_star_reference <- PAF_data_reference %>% 
  dplyr::select(rei, PAF) %>% 
  distinct() %>% 
  pull(PAF, name = rei)
# 定义计算联合 PAF 的函数
compute_joint_PAF <- function(paf_star) {
  product_adjusted_PAF <- prod(1 - paf_star)
  joint_PAF <- 1 - product_adjusted_PAF
  return(joint_PAF)
}
# 按 location, age, 和 year 分组计算联合 PAF
df_jointPAF_reference <- PAF_data_reference %>%
  group_by(location, age, year, sex) %>%
  summarise(joint_PAF = compute_joint_PAF(PAF), .groups = 'drop')


unique(df_jointPAF_reference$age)
length(unique(df_jointPAF_reference$age))
length(unique(df_jointPAF_reference$year))

####better的jointPAF####
file_path_2 <- "D:/桌面/COPD date2023/RR.xlsx" #GBD 2023 data
rr = read_excel(file_path_2)%>%
  dplyr::select(rei,RR)

# 获取最大RR
rr_max <- rr %>%
  group_by(rei) %>%
  summarise(RR_max = max(RR))

# 计算PAF
data_PAF_better<- data_SEV_better%>%
  left_join(rr_max, by = "rei") %>%
  mutate(PAF = 1 - 1 / (rate * (RR_max - 1) + 1))

###联合PAF的计算###
PAF_data_better <- data_PAF_better%>%
  dplyr::select(- rate,- RR_max)
# 将 PAF 数据转换为命名向量
PAF_star <- PAF_data_better %>% 
  dplyr::select(rei, PAF) %>% 
  distinct() %>% 
  pull(PAF, name = rei)

# 按 location, age, 和 year 分组计算联合 PAF
df_jointPAF_better <- PAF_data_better %>%
  group_by(location, age, year, sex) %>%
  summarise(joint_PAF = compute_joint_PAF(PAF), .groups = 'drop')

unique(df_jointPAF_better$age)
length(unique(df_jointPAF_better$location))
length(unique(df_jointPAF_better$year))




####worse的jointPAF####
file_path_2 <- "D:/桌面/COPD date2023/RR.xlsx" #GBD 2023 data
rr = read_excel(file_path_2)%>%
  dplyr::select(rei,RR)

# 获取最大RR
rr_max <- rr %>%
  group_by(rei) %>%
  summarise(RR_max = max(RR))

# 计算PAF
data_PAF_worse<- data_SEV_worse%>%
  left_join(rr_max, by = "rei") %>%
  mutate(PAF = 1 - 1 / (rate * (RR_max - 1) + 1))

###联合PAF的计算###
PAF_data_worse <- data_PAF_worse%>%
  dplyr::select(- rate,- RR_max)
# 将 PAF 数据转换为命名向量
PAF_star <- PAF_data_worse %>% 
  dplyr::select(rei, PAF) %>% 
  distinct() %>% 
  pull(PAF, name = rei)
# 按 location, age, 和 year 分组计算联合 PAF
df_jointPAF_worse  <- PAF_data_worse %>%
  group_by(location, age, year, sex) %>%
  summarise(joint_PAF = compute_joint_PAF(PAF), .groups = 'drop')

unique(df_jointPAF_worse$age)
length(unique(df_jointPAF_worse$location))
length(unique(df_jointPAF_worse$year))


####风险因素标量Scasy计算####
df_S_PAF_reference = df_jointPAF_reference%>%
  mutate(S=1/(1-joint_PAF))%>%
  dplyr::select(-joint_PAF)

df_S_PAF_better = df_jointPAF_better%>%
  mutate(S=1/(1-joint_PAF))%>%
  dplyr::select(-joint_PAF)

df_S_PAF_worse = df_jointPAF_worse%>%
  mutate(S=1/(1-joint_PAF))%>%
  dplyr::select(-joint_PAF)


####reference的SDI合并Scasy####
file_path1<- "D:/桌面/2023COPD2/SDI/204SDI.xlsx" #GBD 2023 data
data_SDI = read_excel(file_path1)%>%
  filter(location %in% unique(W$location))%>%  # 筛选数据
  filter(year <= 2023) %>%    # 只保留历史
  select(location, year, SDI) %>%
  mutate(
    scenario = "historical",
    SDI_lo = NA_real_,
    SDI_hi = NA_real_
  )

data_SDI_27 = bind_rows(data_SDI, SDI) %>%
  arrange(location, year, scenario)

data_SDI_reference = data_SDI_27%>%
  filter(scenario %in% c('historical','reference'))%>%
  select(-scenario,-SDI_lo,-SDI_hi)

length(unique(data_SDI_reference$location))
length(unique(data_SDI_reference$year))
length(unique(data_SDI_reference$age))

####合并SDI和Scasy数据###
df_S_SDI_reference = df_S_PAF_reference%>% 
  left_join(data_SDI_reference, by = c('location', 'year'))

####better的SDI合并Scasy####

data_SDI_better = data_SDI_27%>%
  filter(scenario %in% c('historical','better'))%>%
  select(-scenario,-SDI_lo,-SDI_hi)

length(unique(data_SDI_reference$location))
length(unique(data_SDI_reference$year))
length(unique(data_SDI_reference$age))

####合并SDI和Scasy数据###
df_S_SDI_better = df_S_PAF_better%>% 
  left_join(data_SDI_better, by = c('location', 'year'))
####worse的SDI合并Scasy####

data_SDI_worse = data_SDI_27%>%
  filter(scenario %in% c('historical','worse'))%>%
  select(-scenario,-SDI_lo,-SDI_hi)

####合并SDI和Scasy数据###
df_S_SDI_worse = df_S_PAF_worse%>% 
  left_join(data_SDI_worse, by = c('location', 'year'))

####204国家四项指标的1990-2021的风险消除结果m的计算####

####死亡率####
setwd("D:/桌面/COPD date2023/GBD")#GBD 2023 data
files = fs::dir_ls("27", recurse = TRUE, glob = "*.xlsx") 
df_death_204= map_dfr(set_names(files), read_xlsx)%>%
  filter(location %in% unique(W$location))%>%  # 筛选数据
  filter(metric == 'Rate') %>% 
  filter(measure == "Deaths") %>% 
  mutate(age = map_chr(age, ~ strsplit(.x, split = ' ')[[1]][1])) %>% #去掉year
  dplyr::select(-metric) %>% 
  filter(year >= 1990)%>%
  filter(!age %in% c('All','Age-standardized','0-4','5-9','10-14'),
         !sex %in% 'Both')%>%
  dplyr::rename(rate = val,
                rate_upper = upper,
                rate_lower = lower) %>% 
  dplyr::select(-measure,-cause)
length(unique(df_death_204$location)) 

####合并death数据###
df_S_SDI_death_reference = df_S_SDI_reference%>% 
  left_join(df_death_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_death_reference$location))
unique(df_S_SDI_death_reference$age)

#m计算和训练，测试集的划分
df_S_SDI_M_death_reference=df_S_SDI_death_reference%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_death=df_S_SDI_M_death_reference%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_death=df_S_SDI_M_death_reference%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_death
test_data <- test_death%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_test1 <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_test1 <<- rbind(predictions_test1, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })







predictions1 = predictions_test1%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
death_rate_reference=test_death%>%
  left_join(predictions1, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_death_204)
####死亡率worse####
####合并death数据###
df_S_SDI_death_worse = df_S_SDI_worse%>% 
  left_join(df_death_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_death_reference$location))
unique(df_S_SDI_death_reference$age)

#m计算和训练，测试集的划分
df_S_SDI_M_death_worse=df_S_SDI_death_worse%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_death=df_S_SDI_M_death_worse%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_death=df_S_SDI_M_death_worse%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_death
test_data <- test_death%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_test_worse <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_test_worse <<- rbind(predictions_test_worse, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })
predictions_worse = predictions_test_worse%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
death_rate_worse=test_death%>%
  left_join(predictions_worse, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_death_204)





####死亡率better####
####合并death数据###
df_S_SDI_death_better = df_S_SDI_better%>% 
  left_join(df_death_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_death_better$location))
unique(df_S_SDI_death_better$age)

#m计算和训练，测试集的划分
df_S_SDI_M_death_better=df_S_SDI_death_better%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_death=df_S_SDI_M_death_better%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_death=df_S_SDI_M_death_better%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_death
test_data <- test_death%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_test_better <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_test_better <<- rbind(predictions_test_better, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })

predictions_better = predictions_test_better%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
death_rate_better=test_death%>%
  left_join(predictions_better, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_death_204)
####合并三种前景####
death_rate_reference <- death_rate_reference %>% mutate(scenario = "reference")
death_rate_better <-death_rate_better %>% mutate(scenario = "better")
death_rate_worse <- death_rate_worse %>% mutate(scenario = "worse")

death_all <- bind_rows(death_rate_reference, death_rate_better, death_rate_worse) %>%
  filter(!(year <= 2023 & scenario %in% c("better", "worse")))%>%
  arrange(location, sex, age, year, scenario)




####患病率####
setwd("D:/桌面/COPD date2023/GBD")
files = fs::dir_ls("27", recurse = TRUE, glob = "*.xlsx") 
df_Incidence_204= map_dfr(set_names(files), read_xlsx)%>%
  filter(metric == 'Rate') %>% 
  filter(measure == "Incidence") %>%
  filter(location %in% unique(W$location))%>%  # 筛选数据
  mutate(age = map_chr(age, ~ strsplit(.x, split = ' ')[[1]][1])) %>% #去掉year
  select(-metric) %>% 
  filter(year >= 1990)%>%
  filter(!age %in% c('Age-standardized','<5','5-9','10-14','All'))%>%
  dplyr::rename(rate = val,
                rate_upper = upper,
                rate_lower = lower) %>% 
  select(-measure,-cause)

length(unique(df_Incidence_204$location)) 
unique(df_Incidence_204$age)


####合并Incidence数据###
df_S_SDI_Incidence_reference = df_S_SDI_reference%>% 
  left_join(df_Incidence_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_Incidence_reference$location))
unique(df_S_SDI_death_reference$age)


#m计算和训练，测试集的划分
df_S_SDI_M_Incidence_reference=df_S_SDI_Incidence_reference%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_Incidence=df_S_SDI_M_Incidence_reference%>%
  filter(year <= 2023)%>%
  select(-S,-rate)                         #训练集

test_Incidence=df_S_SDI_M_Incidence_reference%>%
  filter(year>=2024)%>%
  select(-rate,-m)                         #测试集


####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_Incidence
test_data <- test_Incidence%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_test2 <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    # 计算标准误差：用上下限反推出每部分的SE
    se_main  <- (upper_95_main - lower_95_main) / (2 * 1.96)
    se_resid <- (upper_95_resid - lower_95_resid) / (2 * 1.96)
    
    # 总标准误差 = 方差相加再开方
    se_total <- sqrt(se_main^2 + se_resid^2)
    
    # 最终95%置信区间
    corrected_lower_95_UI <- corrected_logm - 1.96 * se_total
    corrected_upper_95_UI <- corrected_logm + 1.96 * se_total
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_test2 <<- rbind(predictions_test2, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })

predictions_incidence_reference = predictions_test2%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的Incidence数据###
Incidence_rate_reference=test_Incidence%>%
  left_join(predictions_incidence_reference, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_Incidence_204)

####患病率worse####
####合并Incidence数据###
df_S_SDI_Incidence_worse = df_S_SDI_worse%>% 
  left_join(df_Incidence_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_Incidence_reference$location))
unique(df_S_SDI_Incidence_reference$age)

#m计算和训练，测试集的划分
df_S_SDI_M_Incidence_worse=df_S_SDI_Incidence_worse%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_Incidence=df_S_SDI_M_Incidence_worse%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_Incidence=df_S_SDI_M_Incidence_worse%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_Incidence
test_data <- test_Incidence%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_Incidence_worse <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_Incidence_worse <<- rbind(predictions_Incidence_worse, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })
predictions_incidence_worse = predictions_Incidence_worse%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
Incidence_rate_worse=test_Incidence%>%
  left_join(predictions_incidence_worse, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_Incidence_204)





####患病率better####
####合并Incidence数据###
df_S_SDI_Incidence_better = df_S_SDI_better%>% 
  left_join(df_Incidence_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_Incidence_better$location))
unique(df_S_SDI_Incidence_better$age)

#m计算和训练，测试集的划分
df_S_SDI_M_Incidence_better=df_S_SDI_Incidence_better%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_Incidence=df_S_SDI_M_Incidence_better%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_Incidence=df_S_SDI_M_Incidence_better%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_Incidence
test_data <- test_Incidence%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_Incidence_better <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_Incidence_better <<- rbind(predictions_Incidence_better, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })

predictions_better = predictions_Incidence_better%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
Incidence_rate_better=test_Incidence%>%
  left_join(predictions_better, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_Incidence_204)
####合并三种前景####
Incidence_rate_reference <- Incidence_rate_reference %>% mutate(scenario = "reference")
Incidence_rate_better <-Incidence_rate_better %>% mutate(scenario = "better")
Incidence_rate_worse <- Incidence_rate_worse %>% mutate(scenario = "worse")

Incidence_all <- bind_rows(Incidence_rate_reference, Incidence_rate_better, Incidence_rate_worse) %>%
  filter(!(year <= 2023 & scenario %in% c("better", "worse")))%>%
  arrange(location, sex, age, year, scenario)

####DALYs####
setwd("D:/桌面/COPD date2023/GBD")
files = fs::dir_ls("27", recurse = TRUE, glob = "*.xlsx") 
df_DALYs_204= map_dfr(set_names(files), read_xlsx)%>%
  filter(metric == 'Rate') %>% 
  filter(measure == "DALYs (Disability-Adjusted Life Years)") %>%
  filter(location %in% unique(W$location))%>%  # 筛选数据
  mutate(age = map_chr(age, ~ strsplit(.x, split = ' ')[[1]][1])) %>% #去掉year
  select(-metric) %>% 
  filter(year >= 1990)%>%
  filter(!age %in% c('Age-standardized','<5','5-9','10-14','All'))%>%
  dplyr::rename(rate = val,
                rate_upper = upper,
                rate_lower = lower) %>% 
  select(-measure,-cause)

length(unique(df_DALYs_204$location)) 
unique(df_DALYs_204$age)


####合并DALYs数据###
df_S_SDI_DALYs_reference = df_S_SDI_reference%>% 
  left_join(df_DALYs_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_DALYs_reference$location))
unique(df_S_SDI_DALYs_reference$age)


#m计算和训练，测试集的划分
df_S_SDI_M_DALYs_reference=df_S_SDI_DALYs_reference%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_DALYs=df_S_SDI_M_DALYs_reference%>%
  filter(year <= 2023)%>%
  select(-S,-rate)                         #训练集

test_DALYs=df_S_SDI_M_DALYs_reference%>%
  filter(year>=2024)%>%
  select(-rate,-m)                         #测试集


####预测2022-2050DALYs的m###
# 读取数据 
train_data <- train_DALYs
test_data <- test_DALYs%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_test3 <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_test3 <<- rbind(predictions_test3, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })







predictions_DALYs_reference = predictions_test3%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的Incidence数据###
DALYs_rate_reference=test_DALYs%>%
  left_join(predictions_DALYs_reference, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_DALYs_204)

####DALYs的worse####
####合并DALYs数据###
df_S_SDI_DALYs_worse = df_S_SDI_worse%>% 
  left_join(df_DALYs_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_DALYs_reference$location))
unique(df_S_SDI_DALYs_reference$age)

#m计算和训练，测试集的划分
df_S_SDI_M_DALYs_worse=df_S_SDI_DALYs_worse%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_DALYs=df_S_SDI_M_DALYs_worse%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_DALYs=df_S_SDI_M_DALYs_worse%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_DALYs
test_data <- test_DALYs%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_DALYs_worse <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_DALYs_worse <<- rbind(predictions_DALYs_worse, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })
predictions_DALYs_worse = predictions_DALYs_worse%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
DALYs_rate_worse=test_DALYs%>%
  left_join(predictions_DALYs_worse, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_DALYs_204)





####DALYs better####
####合并Incidence数据###
df_S_SDI_DALYs_better = df_S_SDI_better%>% 
  left_join(df_DALYs_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_DALYs_better$location))
unique(df_S_SDI_DALYs_better$age)

#m计算和训练，测试集的划分
df_S_SDI_M_DALYs_better=df_S_SDI_DALYs_better%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_DALYs=df_S_SDI_M_DALYs_better%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_DALYs=df_S_SDI_M_DALYs_better%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_DALYs
test_data <- test_DALYs%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_DALYs_better <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_DALYs_better <<- rbind(predictions_DALYs_better, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })

predictions_DALYs_better = predictions_DALYs_better%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
DALYs_rate_better=test_DALYs%>%
  left_join(predictions_DALYs_better, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_DALYs_204)
####合并三种前景####
DALYs_rate_reference <- DALYs_rate_reference %>% mutate(scenario = "reference")
DALYs_rate_better <-DALYs_rate_better %>% mutate(scenario = "better")
DALYs_rate_worse <- DALYs_rate_worse %>% mutate(scenario = "worse")

DALYs_all <- bind_rows(DALYs_rate_reference, DALYs_rate_better, DALYs_rate_worse) %>%
  filter(!(year <= 2023 & scenario %in% c("better", "worse")))%>%
  arrange(location, sex, age, year, scenario)

####Prevalence####
setwd("D:/桌面/COPD date2023/GBD")
files = fs::dir_ls("27", recurse = TRUE, glob = "*.xlsx") 
df_Prevalence_204= map_dfr(set_names(files), read_xlsx)%>%
  filter(metric == 'Rate') %>% 
  filter(measure == "Prevalence") %>%
  filter(location %in% unique(W$location))%>%  # 筛选数据
  mutate(age = map_chr(age, ~ strsplit(.x, split = ' ')[[1]][1])) %>% #去掉year
  select(-metric) %>% 
  filter(year >= 1990)%>%
  filter(!age %in% c('Age-standardized','<5','5-9','10-14','All'))%>%
  dplyr::rename(rate = val,
                rate_upper = upper,
                rate_lower = lower) %>% 
  select(-measure,-cause)

length(unique(df_Prevalence_204$location)) 
unique(df_Prevalence_204$age)


####合并Prevalence数据###
df_S_SDI_Prevalence_reference = df_S_SDI_reference%>% 
  left_join(df_Prevalence_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_Prevalence_reference$location))
unique(df_S_SDI_Prevalence_reference$age)


#m计算和训练，测试集的划分
df_S_SDI_M_Prevalence_reference=df_S_SDI_Prevalence_reference%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_Prevalence=df_S_SDI_M_Prevalence_reference%>%
  filter(year <= 2023)%>%
  select(-S,-rate)                         #训练集

test_Prevalence=df_S_SDI_M_Prevalence_reference%>%
  filter(year>=2024)%>%
  select(-rate,-m)                         #测试集


####预测2022-2050DALYs的m###
# 读取数据 
train_data <- train_Prevalence
test_data <- test_Prevalence%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_test4 <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_test4 <<- rbind(predictions_test4, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })


predictions_Prevalence_reference = predictions_test4%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的Prevalence数据###
Prevalence_rate_reference=test_Prevalence%>%
  left_join(predictions_Prevalence_reference, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_Prevalence_204)

####Prevalence的worse####
####合并Prevalence数据###
df_S_SDI_Prevalence_worse = df_S_SDI_worse%>% 
  left_join(df_Prevalence_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_Prevalence_reference$location))
unique(df_S_SDI_Prevalence_reference$age)

#m计算和训练，测试集的划分
df_S_SDI_M_Prevalence_worse=df_S_SDI_Prevalence_worse%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_Prevalence=df_S_SDI_M_Prevalence_worse%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_Prevalence=df_S_SDI_M_Prevalence_worse%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_Prevalence
test_data <- test_Prevalence%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_Prevalence_worse <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_Prevalence_worse <<- rbind(predictions_Prevalence_worse, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })
predictions_Prevalence_worse = predictions_Prevalence_worse%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
Prevalence_rate_worse=test_Prevalence%>%
  left_join(predictions_Prevalence_worse, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_Prevalence_204)





####Prevalence better####
####合并Prevalence数据###
df_S_SDI_Prevalence_better = df_S_SDI_better%>% 
  left_join(df_Prevalence_204, by = c('location', 'year','sex','age'))%>%
  distinct()
length(unique(df_S_SDI_Prevalence_better$location))
unique(df_S_SDI_Prevalence_better$age)

#m计算和训练，测试集的划分
df_S_SDI_M_Prevalence_better=df_S_SDI_Prevalence_better%>%
  mutate(m=rate *(1/S))%>%
  mutate(ln_S=log(S))

train_Prevalence=df_S_SDI_M_Prevalence_better%>%
  filter(year <= 2023)%>%
  dplyr::select(-S,-rate)                         #训练集

test_Prevalence=df_S_SDI_M_Prevalence_better%>%
  filter(year>=2024)%>%
  dplyr::select(-rate,-m)                         #测试集



####预测2022-2050死亡的m###
# 读取数据 
train_data <- train_Prevalence
test_data <- test_Prevalence%>%
  dplyr::select(-S)


# 将数据按location, sex, age分组
train_data_grouped <- train_data %>%
  group_by(location, sex, age)

test_data_grouped <- test_data %>%
  group_by(location, sex, age)

# 创建一个空列表来存储模型和预测结果
models_main  <- list()  # 存放主模型
models_resid <- list()  # 存放残差模型
predictions_Prevalence_better <- data.frame(
  location        = character(),
  sex             = character(),
  age             = character(),
  year            = integer(),
  predicted_log_m = numeric(),
  lower_95_UI     = numeric(),
  upper_95_UI     = numeric(),
  stringsAsFactors = FALSE
)

# 对每个分组依次拟合并做预测
train_data_grouped %>%
  group_split() %>%
  walk(~ {
    group_data <- .x
    
    # 提取分组信息
    loc <- group_data %>% pull(location) %>% unique() %>% .[1]
    sx  <- group_data %>% pull(sex)     %>% unique() %>% .[1]
    ag  <- group_data %>% pull(age)     %>% unique() %>% .[1]
    
    cat("Processing group:", loc, sx, ag, "\n")
    
    # 构造训练集与对应的测试集
    train <- group_data
    test  <- test_data_grouped %>%
      filter(location == loc, sex == sx, age == ag)
    
    cat("  Test data rows:", nrow(test), "\n")
    
    # 如果测试集为空或训练集中含 NA，则跳过
    if (nrow(test) == 0) {
      cat("  → Skipped: no test data available.\n")
      return(NULL)
    }
    if (any(is.na(train$m) | is.na(train$ln_S) | is.na(train$SDI))) {
      cat("  → Skipped: missing values in training data.\n")
      return(NULL)
    }
    
    ## 1) 主模型拟合（ARIMAX），因变量 = log(m)，外生变量 = ln_S 与 SDI
    y_train_main <- log(train$m)
    xreg_train_main <- cbind(train$ln_S, train$SDI)
    
    fit_main <- try(
      auto.arima(
        y      = y_train_main,
        xreg   = xreg_train_main,
        seasonal = FALSE,
        ic     = "aic"
      ),
      silent = TRUE
    )
    if (inherits(fit_main, "try-error")) {
      cat("  → Error: auto.arima failed for main model. Skipping group.\n")
      return(NULL)
    }
    cat("  → Main model fitted for group:", loc, sx, ag, "  order =", arimaorder(fit_main), "\n")
    
    ## 2) 计算训练阶段的残差序列
    resid_main <- residuals(fit_main)
    # resid_main 长度 = nrow(train)，表示每个年份上的误差：log(m) - ŷ
    
    ## 3) 用残差序列拟合残差模型（ARIMA on resid_main）
    fit_resid <- try(
      Arima(
        y     = resid_main,
        order = c(0, 1, 0)  # ARIMA(0,1,0)
      ),
      silent = TRUE
    )
    if (inherits(fit_resid, "try-error")) {
      cat("  → Warning: auto.arima failed for residuals. Will not correct residuals.\n")
      fit_resid <- NULL
    } else {
      cat("  → Residual model fitted for group:", loc, sx, ag, 
          "  order =", arimaorder(fit_resid), "\n")
      models_resid[[ paste(loc, sx, ag, sep = "_") ]] <- fit_resid
    }
    
    # 记录主模型
    models_main[[ paste(loc, sx, ag, sep = "_") ]] <- fit_main
    
    ## 4) 在测试集上进行两步预测
    # 4.1) 第一步：主模型预测
    xreg_test_main <- cbind(test$ln_S, test$SDI)
    if (any(is.na(xreg_test_main))) {
      cat("  → Skipped: NA in test xreg for main model.\n")
      return(NULL)
    }
    main_forecast <- forecast(fit_main, xreg = xreg_test_main, h = nrow(test))
    # main_forecast$mean 是对 log(m) 的基础预测
    lower_95_main <- as.numeric(main_forecast$lower[, 2])  # 95%置信区间下限
    upper_95_main <- as.numeric(main_forecast$upper[, 2])  # 95%置信区间上限
    
    # 4.2) 第二步：残差模型预测 （如果 fit_resid 存在）
    if (!is.null(fit_resid)) {
      resid_forecast <- forecast(fit_resid, h = nrow(test))$mean
      # resid_forecast 是对残差 ε_t 的预测
      lower_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$lower[, 2])  # 95%置信区间下限
      upper_95_resid <- as.numeric(forecast(fit_resid, h = nrow(test))$upper[, 2])  # 95%置信区间上限
    } else {
      # 如果残差模型失败，则视为无残差修正，直接设为 0
      resid_forecast <- rep(0, nrow(test))
      lower_95_resid <- rep(0, nrow(test))
      upper_95_resid <- rep(0, nrow(test))
    }
    
    # 4.3) 合并两部分：最终对 log(m) 的预测 = main + resid
    corrected_logm <- as.numeric(main_forecast$mean) + as.numeric(resid_forecast)
    corrected_lower_95_UI <- lower_95_main + lower_95_resid
    corrected_upper_95_UI <- upper_95_main + upper_95_resid
    
    ## 5) 存储预测结果
    new_predictions <- data.frame(
      location        = test$location,
      sex             = test$sex,
      age             = test$age,
      year            = test$year,
      predicted_log_m = corrected_logm,
      lower_95_UI     = corrected_lower_95_UI,
      upper_95_UI     = corrected_upper_95_UI,
      stringsAsFactors = FALSE
    )
    predictions_Prevalence_better <<- rbind(predictions_Prevalence_better, new_predictions)
    cat("  → Updated predictions for group:", loc, sx, ag, "\n")
  })

predictions_Prevalence_better = predictions_Prevalence_better%>%
  mutate(m =exp(predicted_log_m),
         m_upper = exp(upper_95_UI),
         m_lower = exp(lower_95_UI))%>%
  distinct()
####合并1990-2050分组的死亡率数据###
Prevalence_rate_better=test_Prevalence%>%
  left_join(predictions_Prevalence_better, by = c("location","sex","age","year"))%>%
  dplyr::select(-predicted_log_m,-SDI,-lower_95_UI,-upper_95_UI)%>%
  mutate(rate = map2_dbl(m, S, ~ .x * .y),
         rate_upper = map2_dbl(m_upper,S, ~ .x * .y),
         rate_lower = map2_dbl(m_lower,S, ~ .x * .y) )%>%
  dplyr::select(-S,-m,-m_upper,-m_lower,-ln_S)%>%
  bind_rows(df_Prevalence_204)
####合并三种前景####
Prevalence_rate_reference <- Prevalence_rate_reference %>% mutate(scenario = "reference")
Prevalence_rate_better <-Prevalence_rate_better %>% mutate(scenario = "better")
Prevalence_rate_worse <- Prevalence_rate_worse %>% mutate(scenario = "worse")

Prevalence_all <- bind_rows(Prevalence_rate_reference,Prevalence_rate_better, Prevalence_rate_worse) %>%
  filter(!(year <= 2023 & scenario %in% c("better", "worse")))%>%
  arrange(location, sex, age, year, scenario)


####人口数据####
setwd("D:/桌面/COPD date2023")
data_male = read_xlsx('POP/Medium variant_MALE.xlsx', sheet = 'Sheet1') %>% #UN POPULATION data
  mutate('95+' = map2_dbl(`95-99`, `100+`, ~ sum(c(.x, .y))), # 合并95-99 100+的数据
         sex = 'Male') %>% 
  dplyr::select(-'95-99', -'100+') %>% 
  pivot_longer('0-4':'95+',
               names_to = 'age',
               values_to = 'population') %>%
  filter(year >= 1990) %>%
  filter(year <= 2050)%>%
  mutate(population = population/100)  # 人口单位由1k变为100k 


data_female = read_xlsx('pop/Medium variant_FEMALE.xlsx', sheet = 'Sheet1') %>% 
  mutate('95+' = map2_dbl(`95-99`, `100+`, ~ sum(c(.x, .y))),
         sex = 'Female') %>% 
  dplyr::select(-'95-99', -'100+') %>% 
  pivot_longer('0-4':'95+',
               names_to = 'age',
               values_to = 'population') %>% 
  filter(year >= 1990) %>%
  filter(year <= 2050) %>%
  mutate(population = population/100) # 人口单位由1k变为100k


data_population = bind_rows(data_male, data_female)%>%
  mutate(location = ifelse(location == "Côte d'Ivoire", "C么te d'Ivoire", location),
         location = ifelse(location == "State of Palestine", "Palestine", location))%>%
  filter(location %in% unique(W$location))  # 筛选数据
length(unique(data_population$location))


df_location= data_population%>%
  filter(location %in% unique(df_death_204$location))  # 筛选数据
length(unique(df_location$location))                 #人口和死亡率的国家名未匹配上
rm(df_location)
####合并人口和死亡率数据reference####
# 给 data_population_1 加上 scenario
data_population_hist <- data_population %>%
  filter(age %in% c("0-4", "5-9", "10-14"), year <= 2023) %>%
  mutate(
    scenario = "reference",
    rate = 0,
    rate_upper = 0,
    rate_lower = 0
  )

data_population_future <- data_population %>%
  filter(age %in% c("0-4", "5-9", "10-14"), year > 2023) %>%
  crossing(scenario = c("reference","better","worse")) %>%
  mutate(
    rate = 0,
    rate_upper = 0,
    rate_lower = 0
  )

data_population_1 <- bind_rows(data_population_hist, data_population_future)

death_rate_pop <- death_all %>%   # 三种前景合并后的数据框，含 scenario 列
  left_join(data_population, by = c("location","sex","year","age")) %>%
  bind_rows(data_population_1)%>%
  mutate(
    number       = population * rate,
    number_upper = population * rate_upper,
    number_lower = population * rate_lower
) %>%
  group_by(location, year, age, sex, scenario) %>%   #scenario
  summarise(
    number       = sum(number, na.rm = TRUE),
    number_upper = sum(number_upper, na.rm = TRUE),
    number_lower = sum(number_lower, na.rm = TRUE),
    population   = sum(population, na.rm = TRUE),
    .groups = "drop"
  ) 
write.xlsx(death_rate_204, 'D:/桌面/data1/预测/DEATH/204不同国家、性别、年龄的死亡率.xlsx')

####合并人口和患病率数据计算number和rate####
Incidence_rate_pop_204=Incidence_all%>%
  left_join(data_population, by = c("location","sex","year","age"))%>%
  bind_rows(data_population_1)%>%
  mutate(
    number       = population * rate,
    number_upper = population * rate_upper,
    number_lower = population * rate_lower
  ) %>%
  group_by(location, year, age, sex, scenario) %>%   #scenario
  summarise(
    number       = sum(number, na.rm = TRUE),
    number_upper = sum(number_upper, na.rm = TRUE),
    number_lower = sum(number_lower, na.rm = TRUE),
    population   = sum(population, na.rm = TRUE),
    .groups = "drop"
  ) 
write.xlsx(Incidence_rate_204, 'D:/桌面/data1/预测/Incidence/204不同国家、性别、年龄的Incidence率.xlsx')
write.xlsx(Incidence_rate_pop_204, 'Incidence/204不同国家患病率和死亡人口90-50.xlsx')
####合并人口和DALYs数据计算number和rate####
DALYs_rate_pop <- DALYs_all %>%   # 三种前景合并后的数据框，含 scenario 列
  left_join(data_population, by = c("location","sex","year","age")) %>%
  bind_rows(data_population_1)%>%
  mutate(
    number       = population * rate,
    number_upper = population * rate_upper,
    number_lower = population * rate_lower
  ) %>%
  group_by(location, year, age, sex, scenario) %>%   #scenario
  summarise(
    number       = sum(number, na.rm = TRUE),
    number_upper = sum(number_upper, na.rm = TRUE),
    number_lower = sum(number_lower, na.rm = TRUE),
    population   = sum(population, na.rm = TRUE),
    .groups = "drop"
  ) 
write.xlsx(DALYs_rate_204, 'D:/桌面/data1/预测/DALYs/204不同国家、性别、年龄的DALYs率.xlsx')
write.xlsx(DALYs_rate_pop_204, 'D:/桌面/data1/预测/DALYs/204不同国家、年龄的DALYs人口.xlsx')
####合并人口和Prevalence数据计算number和rate####
Prevalence_rate_pop <- Prevalence_all %>%   # 三种前景合并后的数据框，含 scenario 列
  left_join(data_population, by = c("location","sex","year","age")) %>%
  bind_rows(data_population_1)%>%
  mutate(
    number       = population * rate,
    number_upper = population * rate_upper,
    number_lower = population * rate_lower
  ) %>%
  group_by(location, year, age, sex, scenario) %>%   #scenario
  summarise(
    number       = sum(number, na.rm = TRUE),
    number_upper = sum(number_upper, na.rm = TRUE),
    number_lower = sum(number_lower, na.rm = TRUE),
    population   = sum(population, na.rm = TRUE),
    .groups = "drop"
  )

write.xlsx(Prevalence_rate_pop_204, 'D:/桌面/2023结果/预测/204/Prevalence/204个地区的发病人口.xlsx')
