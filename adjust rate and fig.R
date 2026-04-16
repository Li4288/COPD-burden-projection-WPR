###death number####
data_DEATH=death_rate_pop%>%
  group_by(year,scenario)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_DEATH, 'D:/桌面/2023结果/预测/W/Death/西太平洋地区的死亡人口和rate.xlsx')
####绘制全球线图####

a <- ggplot() +
  # 历史 reference (黑线)
  geom_line(
    data = subset(data_DEATH, scenario == "reference" & year <= 2024),
    aes(x = year, y = number),
    color = "black", size = 0.6
  ) +
  
  # 未来 reference (蓝线+带)
  geom_line(
    data = subset(data_DEATH, scenario == "reference" & year > 2023),
    aes(x = year, y = number, color = "reference"),
    size = 0.6
  ) +
  geom_ribbon(
    data = subset(data_DEATH, scenario == "reference" & year >= 2024),
    aes(x = year, ymin = number_lower, ymax = number_upper),
    fill = "blue",        # 与 reference 线颜色一致
    alpha = 0.1,
    show.legend = FALSE   # 不生成单独图例
  ) +
  
  # better (绿色线)
  geom_line(
    data = subset(data_DEATH, scenario == "better"),
    aes(x = year, y = number, color = "better"),
    size = 0.6
  ) +
  
  # worse (红色线)
  geom_line(
    data = subset(data_DEATH, scenario == "worse"),
    aes(x = year, y = number, color = "worse"),
    size = 0.6
  ) +
  
  # 竖虚线 2023
  geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.5) +
  
  # 手动设置颜色 + 顺序
  scale_color_manual(
    values = c("worse" = "red", "reference" = "blue", "better" = "forestgreen"),
    labels = c("worse" = "Worse", "reference" = "Reference", "better" = "Better"),
    breaks = c("worse", "reference", "better")
  ) +
  
  labs(
    title = "Death",
    x = "Year", 
    y = "Count (x100,000)",
    color = "",
    tag = "A"
  ) +
  theme_classic() +
  theme(
    legend.position = "none",
   plot.title = element_text(size =  18),  # 设置标题字体大小
  axis.title.x = element_text(size =  18),  # 设置x轴标签字体大小
  axis.title.y = element_text(size =  18),  # 设置y轴标签字体大小
  axis.text.x = element_text(size =  18),   # 设置x轴刻度字体大小
  axis.text.y = element_text(size =  18),   # 设置y轴刻度字体大小
  legend.title = element_text(size =  18),  # 设置图例标题字体大小
  legend.text = element_text(size =  18),    # 设置图例文本字体大小
   )+
  scale_x_continuous(breaks = seq(1990, 2050, by = 10))

a

ggsave(('D:/桌面/2023结果/预测/W/Death/global number.png'), plot = a, dpi = 500, width =4, height = 3, units = 'in')
write.xlsx(data_DEATH, 'D:/桌面/2023结果/预测/W/Death/西太平洋地区的死亡人口和rate.xlsx')
####绘制不同国家的图####
data_DEATH=death_rate_pop%>%
  group_by(location,year,scenario)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%    
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_DEATH, 'D:/桌面/2023结果/预测/W/Death/不同国家的死亡人口和rate.xlsx')
# data_DEATH 包含 'location' 列（国家名称）
country_groups <- split(data_DEATH, data_DEATH$location)

# 循环绘制并保存每个国家的图形
for (i in 1:length(country_groups)) {
  country_name <- names(country_groups)[i]
  df <- country_groups[[i]]
  
  p <- ggplot() +
    # 历史 reference (黑线)
    geom_line(
      data = subset(df, scenario == "reference" & year <= 2024),
      aes(x = year, y = number),
      color = "black", size = 0.2
    ) +
    
    # 未来 reference (蓝线 + ribbon)
    geom_line(
      data = subset(df, scenario == "reference" & year > 2023),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    geom_ribbon(
      data = subset(df, scenario == "reference" & year > 2023),
      aes(x = year, ymin = number_lower, ymax = number_upper),
      fill = "blue",
      alpha = 0.05,
      show.legend = FALSE
    ) +
    
    # 未来 better (绿色线)
    geom_line(
      data = subset(df, scenario == "better"),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    
    # 未来 worse (红色线)
    geom_line(
      data = subset(df, scenario == "worse"),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    
    # 虚线分隔历史和未来
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.2) +
    
    # 手动设置颜色
    scale_color_manual(
      values = c("reference" = "blue", "better" = "forestgreen", "worse" = "red")
    ) +
    
    labs(
      title = paste("Death for", country_name),
      x = "Year",
      y = "Count (x100000)",
      color = "Scenario"
    ) +
    theme_classic() +
    theme(
      legend.position = "top",
      legend.direction = "horizontal",
      legend.title = element_blank(),
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      #legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )+
    scale_x_continuous(breaks = seq(1990, 2050, by = 10))
  
  # 保存图形
  safe_country_name <- gsub("[/\\?%*:|\"<>]", "_", country_name)
  ggsave(
    paste0('D:/桌面/2023结果/预测/W/Death/location/', safe_country_name, '.png'),
    plot = p, dpi = 500, width = 4, height = 3, units = 'in'
  )
}

####绘制不同性别####
death_rate_pop_reference = death_rate_pop%>%
  filter(scenario == 'reference') %>%
  select(-scenario)
data_DEATH=death_rate_pop_reference%>%
  group_by(year,sex,age)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)

write.xlsx(data_DEATH, 'D:/桌面/2023结果/预测/W/Death/不同年龄的死亡人口和rate.xlsx')
# data_DEATH 包含 'sex' 列（xb名称）
sex_groups <- split(data_DEATH, data_DEATH$sex)

# 循环绘制并保存每个国家的图形
for (i in 1:length(sex_groups)) {
  # 获取当前国家名称
  sex_name <- names(sex_groups)[i]
  
  # 生成图形
  p <- ggplot(sex_groups[[i]], aes(x = year, y = number)) +
    # 绘制1990-2021年的黑色线
    #geom_point(data = subset(sex_groups[[i]], year >= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制2022-2050年的红色线
    geom_line(data = subset(sex_groups[[i]], year >= 2024), method = "loess", color = "blue", se = FALSE, size = 0.3) +
    geom_line(data = subset(sex_groups[[i]], year <= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制带状图表示rate的上下置信区间
    geom_ribbon(data = subset(sex_groups[[i]], year >= 2024),
                aes(ymin = number_lower, ymax = number_upper),
                fill = "blue", alpha = 0.1) +
    # 添加year = 2022的虚线
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.3) +
    # 添加图例和标签
    labs(
      title = paste("Death for", sex_name),  # 添加国家名称到标题
      x = "Year", 
      y = "Count(x100000)"
    ) +
    theme_classic() +
    scale_x_continuous(
      breaks = seq(1990, 2050, by = 10)  # 每隔5年显示一个标签
    )+
    theme(
      legend.position = "none",
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )
  
  # 确保国家名称不包含非法字符（如斜杠）
  safe_sex_name <- gsub("[/\\?%*:|\"<>]", "_", sex_name)
  
  # 保存图形，文件名为国家名称
  ggsave(paste0('D:/桌面/2023结果/预测/W/Death/SEX/', safe_sex_name, '.png'), plot = p, dpi = 1000, width = 4, height = 3, units = 'in')
}
####绘制不同age####
data_DEATH=death_rate_pop_reference%>%
  group_by(year,age,sex)%>%
  filter(!age %in% c('0-4','5-9','10-14'))%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_DEATH, 'D:/桌面/2023结果/预测/W/Death/不同年龄的死亡人口和rate.xlsx')
# data_Incidence 包含 'sex' 列（xb名称）
age_groups <- split(data_DEATH, data_DEATH$age)

for (i in 1:length(age_groups)) {
  # 获取当前国家名称
  age_name <- names(age_groups)[i]
  
  # 生成图形
  p <- ggplot(age_groups[[i]], aes(x = year, y = number)) +
    #geom_point(data = subset(age_groups[[i]], year >= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制1990-2021年的黑色线
    geom_line(data = subset(age_groups[[i]], year <= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制2022-2050年的红色线
    geom_line(data = subset(age_groups[[i]], year >= 2024), method = "loess", color = "blue", se = FALSE, size = 0.3) +
    # 绘制带状图表示rate的上下置信区间
    geom_ribbon(data = subset(age_groups[[i]], year >= 2024),
                aes(ymin = number_lower, ymax = number_upper),
                fill = "blue", alpha = 0.1) +
    # 添加year = 2022的虚线
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.3) +
    # 添加图例和标签
    labs(
      title = paste("Death for", age_name),  # 添加名称到标题
      x = "Year", 
      y = "Count(x100000)"
    ) +
    theme_classic() +
    scale_x_continuous(
      breaks = seq(1990, 2050, by = 10)  # 每隔5年显示一个标签
    )+
    theme(
      legend.position = "none",
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )
  
  # 确保国家名称不包含非法字符（如斜杠）
  safe_age_name <- gsub("[/\\?%*:|\"<>]", "_", age_name)
  
  # 保存图形，文件名为国家名称
  ggsave(paste0('D:/桌面/2023结果/预测/W/Death/age/', safe_age_name, '.png'), plot = p, dpi = 1000, width = 4, height = 3, units = 'in')
}
####绘制不同age####

data_DEATH=death_rate_pop_reference%>%
  group_by(year,location,sex)%>%
  filter(!age %in% c('0-4','5-9','10-14'))%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_DEATH, 'D:/桌面/2023结果/预测/W/Death/不同国家和性别的死亡人口和rate.xlsx')
# data_DEATH 包含 'sex' 列（xb名称）

# 按国家分组
country_groups <- split(data_DEATH, data_DEATH$location)

for (i in 1:length(country_groups)) {
  country_name <- names(country_groups)[i]
  data_country <- country_groups[[i]]
  
  p <- ggplot() +
    # 历史期（<=2023）
    geom_line(
      data = subset(data_country, year <= 2024),
      aes(x = year, y = number, color = sex, group =sex),
      size = 0.6
    ) +
    geom_point(
      data = subset(data_country, year <= 2024),
      aes(x = year, y = number, color = sex, group = sex),
      size = 0.6
    ) +
    # 预测期（>=2024）
    geom_line(
      data = subset(data_country, year >= 2024),
      aes(x = year, y = number, color =sex, group = sex),
      size = 0.6
    ) +
    geom_point(
      data = subset(data_country, year >= 2024),
      aes(x = year, y = number, color = sex, group = sex),
      size = 0.6
    ) +
    # 预测区间带
    geom_ribbon(
      data = subset(data_country, year >= 2024),
      aes(x = year, ymin = number_lower, ymax = number_upper, fill = sex, group = sex),
      alpha = 0.1
    ) +
    # 垂直虚线分界
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.5) +
    # 标签和主题
    labs(
      title = paste("Death in", country_name),
      x = "Year",
      y = "Count (x10000)",
      color = "sex group",
      fill  = "sex group"
    ) +
    theme_classic() +
    theme(
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )+
    scale_x_continuous(breaks = seq(1990, 2050, by = 10))
  
  # 确保文件名合法
  safe_country_name <- gsub("[/\\?%*:|\"<>]", "_", country_name)
  
  # 保存图片
  ggsave(
    filename = paste0('D:/桌面/2023结果/预测/W/Death/country/sex/', safe_country_name, '.png'),
    plot = p,
    dpi = 500,
    width = 6,
    height = 4,
    units = 'in'
  )
}

####death  rate####
# 1. 计算加权发病率 (death_adjust)，按 scenario 保留
death_adjust <- death_all %>%
  left_join(data_population, by = c("location", "sex", "year", "age")) %>%
  left_join(adjust, by = c("age")) %>%
  mutate(adjust_rate = `adjust rate`/100) %>%
  dplyr::select(-`adjust rate`, -`adjust rate1`, -`adjust rate2`, -`adjust rate3`) %>%
  mutate(
    weighted_rate = rate * adjust_rate,
    weighted_rate_lower = rate_lower * adjust_rate,
    weighted_rate_upper = rate_upper * adjust_rate
  )

# 2. 计算性别分组的 ASMR，按 scenario 分组
gender_year_asmr <- death_adjust %>%
  group_by(location, year, sex, scenario) %>%
  summarise(
    asmr_gender = sum(weighted_rate, na.rm = TRUE),
    asmr_lower = sum(weighted_rate_lower, na.rm = TRUE),
    asmr_upper = sum(weighted_rate_upper, na.rm = TRUE),
    .groups = "drop"
  )

# 3. 计算性别人口
population_by_gender_country_year <- death_adjust %>%
  group_by(location, year, sex) %>%
  summarise(
    sex_population = sum(population, na.rm = TRUE),
    .groups = "drop"
  )

# 4. 合并性别ASMR与人口
gender_asmr_with_pop <- gender_year_asmr %>%
  left_join(population_by_gender_country_year, by = c("location", "year", "sex"))

# 5. 计算国家级ASMR - 按 scenario 分组
country_year_asmr_DEATH <- gender_asmr_with_pop %>%
  group_by(location, year, scenario) %>%
  summarise(
    overall_asmr = weighted.mean(asmr_gender, w = sex_population, na.rm = TRUE),
    overall_asmr_lower = weighted.mean(asmr_lower, w = sex_population, na.rm = TRUE),
    overall_asmr_upper = weighted.mean(asmr_upper, w = sex_population, na.rm = TRUE),
    .groups = "drop"
  ) %>%
  # 添加总人口信息
  left_join(
    death_adjust %>%
      group_by(location, year) %>%
      summarise(country_population = sum(population, na.rm = TRUE), .groups = "drop"),
    by = c("location", "year")
  )

# 6. 计算全球ASMR - 按 scenario 分组，用国家人口加权
global_asmr_DEATH <- country_year_asmr_DEATH %>%
  group_by(year, scenario) %>%
  summarise(
    global_asmr = weighted.mean(overall_asmr, w = country_population, na.rm = TRUE),
    global_asmr_lower = weighted.mean(overall_asmr_lower, w = country_population, na.rm = TRUE),
    global_asmr_upper = weighted.mean(overall_asmr_upper, w = country_population, na.rm = TRUE),
    .groups = "drop"
  )

a_1=ggplot() +
  # 历史 reference (黑线)
  geom_line(
    data = subset(global_asmr_DEATH, scenario == "reference" & year <= 2024),
    aes(x = year, y = global_asmr),
    color = "black", size = 0.25
  ) +
  
  # 未来 reference (蓝线+带)
  geom_line(
    data = subset(global_asmr_DEATH, scenario == "reference" & year > 2023),
    aes(x = year, y = global_asmr, color = "reference"),
    size = 0.25
  ) +
  geom_ribbon(
    data = subset(global_asmr_DEATH, scenario == "reference" & year > 2023),
    aes(x = year, ymin = global_asmr_lower, ymax = global_asmr_upper),
    fill = "blue",        # 与 reference 线颜色一致
    alpha = 0.1,
    show.legend = FALSE   # 不生成单独图例
  ) +
  
  # better (绿色线)
  geom_line(
    data = subset(global_asmr_DEATH, scenario == "better"),
    aes(x = year, y = global_asmr, color = "better"),
    size = 0.25
  ) +
  
  # worse (红色线)
  geom_line(
    data = subset(global_asmr_DEATH, scenario == "worse"),
    aes(x = year, y = global_asmr, color = "worse"),
    size = 0.25
  ) +
  
  # 竖虚线 2023
  geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.25) +
  
  # 手动设置颜色 + 顺序
  scale_color_manual(
    values = c("worse" = "red", "reference" = "blue", "better" = "forestgreen"),
    labels = c("worse" = "Worse", "reference" = "Reference", "better" = "Better"),
    breaks = c("worse", "reference", "better")
  ) +
  
  labs(
    title = "Death",
    x = "Year", 
    y = "Adjust rate(per 100,000)",
    color = "",
    tag = "A"
  ) +
  theme_classic() +
  theme(
    legend.position = "none",
    plot.title = element_text(size = 12),  # 设置标题字体大小
    axis.title.x = element_text(size = 12),  # 设置x轴标签字体大小
    axis.title.y = element_text(size = 12),  # 设置y轴标签字体大小
    axis.text.x = element_text(size = 12),   # 设置x轴刻度字体大小
    axis.text.y = element_text(size = 12),   # 设置y轴刻度字体大小
    legend.title = element_text(size = 12),  # 设置图例标题字体大小
    legend.text = element_text(size = 12),    # 设置图例文本字体大小
  )+
  scale_x_continuous(breaks = seq(1990, 2050, by = 10))
write.xlsx(country_year_asmr_DEATH, 'D:/桌面/2023结果/预测/W/Death/27个国家的死亡调整率.xlsx')
write.xlsx(global_asmr_DEATH, 'D:/桌面/2023结果/预测/W/Death/西太平洋地区的死亡调整率.xlsx')
ggsave(('D:/桌面/2023结果/预测/W/Death/global adjust rate.png'), plot = a_1, dpi = 1000, width =4, height = 3, units = 'in')

###INCIDENCE####
data_Incidence=Incidence_rate_pop_204%>%
  group_by(year,scenario)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_Incidence, 'D:/桌面/2023结果/预测/W/Incidence/西太平洋地区的Incidence人口和rate.xlsx')


# 绘制线图
b <- ggplot() +
  # 历史 reference (黑线)
  geom_line(
    data = subset(data_Incidence, scenario == "reference" & year <= 2024),
    aes(x = year, y = number),
    color = "black", size = 0.6
  ) +
  
  # 未来 reference (蓝线+带)
  geom_line(
    data = subset(data_Incidence, scenario == "reference" & year > 2023),
    aes(x = year, y = number, color = "reference"),
    size = 0.6
  ) +
  geom_ribbon(
    data = subset(data_Incidence, scenario == "reference" & year >= 2024),
    aes(x = year, ymin = number_lower, ymax = number_upper),
    fill = "blue",        # 与 reference 线颜色一致
    alpha = 0.1,
    show.legend = FALSE   # 不生成单独图例
  ) +
  
  # better (绿色线)
  geom_line(
    data = subset(data_Incidence, scenario == "better"),
    aes(x = year, y = number, color = "better"),
    size = 0.6
  ) +
  
  # worse (红色线)
  geom_line(
    data = subset(data_Incidence, scenario == "worse"),
    aes(x = year, y = number, color = "worse"),
    size = 0.6
  ) +
  
  # 竖虚线 2023
  geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.5) +
  
  # 手动设置颜色 + 顺序
  scale_color_manual(
    values = c("worse" = "red", "reference" = "blue", "better" = "forestgreen"),
    labels = c("worse" = "Worse", "reference" = "Reference", "better" = "Better"),
    breaks = c("worse", "reference", "better")
  ) +
  
  labs(
    title = "Incidence",
    x = "Year", 
    y = "Count (x100,000)",
    color = "Scenario",
    tag = "D"
  ) +
  theme_classic() +
  theme(
    legend.position = "none",
    plot.title = element_text(size =  18),  # 设置标题字体大小
    axis.title.x = element_text(size =  18),  # 设置x轴标签字体大小
    axis.title.y = element_text(size =  18),  # 设置y轴标签字体大小
    axis.text.x = element_text(size =  18),   # 设置x轴刻度字体大小
    axis.text.y = element_text(size =  18),   # 设置y轴刻度字体大小
    legend.title = element_text(size =  18),  # 设置图例标题字体大小
    legend.text = element_text(size =  18),    # 设置图例文本字体大小
  )+
  scale_x_continuous(breaks = seq(1990, 2050, by = 10))
b

ggsave(('D:/桌面/2023结果/预测/W/Incidence/global number.png'), plot = b, dpi = 500, width =4, height = 3, units = 'in')

####绘制不同国家的图####
data_Incidence=Incidence_rate_pop_204%>%
  group_by(location,year,scenario)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)

write.xlsx(data_Incidence, 'D:/桌面/2023结果/预测/W/Incidence/不同国家的Incidence人口和rate.xlsx')
# data_Incidence 包含 'location' 列（国家名称）
country_groups <- split(data_Incidence, data_Incidence$location)

# 循环绘制并保存每个国家的图形
for (i in 1:length(country_groups)) {
  country_name <- names(country_groups)[i]
  df <- country_groups[[i]]
  
  p <- ggplot() +
    # 历史 reference (黑线)
    geom_line(
      data = subset(df, scenario == "reference" & year <= 2024),
      aes(x = year, y = number),
      color = "black", size = 0.2
    ) +
    
    # 未来 reference (蓝线 + ribbon)
    geom_line(
      data = subset(df, scenario == "reference" & year > 2023),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    geom_ribbon(
      data = subset(df, scenario == "reference" & year > 2023),
      aes(x = year, ymin = number_lower, ymax = number_upper),
      fill = "blue",
      alpha = 0.05,
      show.legend = FALSE
    ) +
    
    # 未来 better (绿色线)
    geom_line(
      data = subset(df, scenario == "better"),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    
    # 未来 worse (红色线)
    geom_line(
      data = subset(df, scenario == "worse"),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    
    # 虚线分隔历史和未来
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.2) +
    
    # 手动设置颜色
    scale_color_manual(
      values = c("reference" = "blue", "better" = "forestgreen", "worse" = "red")
    ) +
    
    labs(
      title = paste("Incidence for", country_name),
      x = "Year",
      y = "Count (x100000)",
      color = "Scenario"
    ) +
    theme_classic() +
    theme(
      legend.position = "top",
      legend.direction = "horizontal",
      legend.title = element_blank(),
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      #legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )+
    scale_x_continuous(breaks = seq(1990, 2050, by = 10))
  
  # 保存图形
  safe_country_name <- gsub("[/\\?%*:|\"<>]", "_", country_name)
  ggsave(
    paste0('D:/桌面/2023结果/预测/W/Incidence/location/', safe_country_name, '.png'),
    plot = p, dpi = 500, width = 4, height = 3, units = 'in'
  )
}



####绘制不同性别####
Incidence_rate_pop_reference = Incidence_rate_pop_204%>%
  filter(scenario == 'reference') %>%
  select(-scenario)
data_Incidence=Incidence_rate_pop_reference%>%
  group_by(year,sex)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)


write.xlsx(data_Incidence, 'D:/桌面/2023结果/预测/W/Incidence/不同年龄和性别的Incidence人口和rate.xlsx')
# data_Incidence 包含 'sex' 列（xb名称）
sex_groups <- split(data_Incidence, data_Incidence$sex)

# 循环绘制并保存每个国家的图形
for (i in 1:length(sex_groups)) {
  # 获取当前国家名称
  sex_name <- names(sex_groups)[i]
  
  # 生成图形
  p <- ggplot(sex_groups[[i]], aes(x = year, y = number)) +
    # 绘制1990-2021年的黑色线
    #geom_point(data = subset(sex_groups[[i]], year >= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制2022-2050年的红色线
    geom_line(data = subset(sex_groups[[i]], year >= 2024), method = "loess", color = "blue", se = FALSE, size = 0.3) +
    geom_line(data = subset(sex_groups[[i]], year <= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制带状图表示rate的上下置信区间
    geom_ribbon(data = subset(sex_groups[[i]], year >= 2024),
                aes(ymin = number_lower, ymax = number_upper),
                fill = "blue", alpha = 0.1) +
    # 添加year = 2022的虚线
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.3) +
    # 添加图例和标签
    labs(
      title = paste("Incidence for", sex_name),  # 添加国家名称到标题
      x = "Year", 
      y = "Count(x100000)"
    ) +
    theme_classic() +
    scale_x_continuous(
      breaks = seq(1990, 2050, by = 10)  # 每隔5年显示一个标签
    )+
    theme(
      legend.position = "none",
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )
  
  # 确保国家名称不包含非法字符（如斜杠）
  safe_sex_name <- gsub("[/\\?%*:|\"<>]", "_", sex_name)
  
  # 保存图形，文件名为国家名称
  ggsave(paste0('D:/桌面/2023结果/预测/W/Incidence/sex/', safe_sex_name, '.png'), plot = p, dpi = 1000, width = 4, height = 3, units = 'in')
}


####绘制不同age####

data_Incidence=Incidence_rate_pop_reference%>%
  group_by(year,age,sex)%>%
  filter(!age %in% c('0-4','5-9','10-14'))%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_Incidence, 'D:/桌面/2023结果/预测/W/Incidence/不同年龄的Incidence人口和rate.xlsx')
# data_Incidence 包含 'sex' 列（xb名称）
age_groups <- split(data_Incidence, data_Incidence$age)

for (i in 1:length(age_groups)) {
  # 获取当前国家名称
  age_name <- names(age_groups)[i]
  
  # 生成图形
  p <- ggplot(age_groups[[i]], aes(x = year, y = number)) +
    geom_point(data = subset(age_groups[[i]], year >= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制1990-2021年的黑色线
    geom_line(data = subset(age_groups[[i]], year <= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制2022-2050年的红色线
    geom_line(data = subset(age_groups[[i]], year >= 2024), method = "loess", color = "red", se = FALSE, size = 0.3) +
    # 绘制带状图表示rate的上下置信区间
    geom_ribbon(data = subset(age_groups[[i]], year >= 2024),
                aes(ymin = number_lower, ymax = number_upper),
                fill = "red", alpha = 0.1) +
    # 添加year = 2022的虚线
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.3) +
    # 添加图例和标签
    labs(
      title = paste("Incidence for", age_name),  # 添加名称到标题
      x = "Year", 
      y = "Count(x100000)"
    ) +
    theme_classic() +
    scale_x_continuous(
      breaks = seq(1990, 2050, by = 10)  # 每隔5年显示一个标签
    )
  
  # 确保国家名称不包含非法字符（如斜杠）
  safe_age_name <- gsub("[/\\?%*:|\"<>]", "_", age_name)
  
  # 保存图形，文件名为国家名称
  ggsave(paste0('D:/桌面/2023结果/预测/W/Incidence/age/', safe_age_name, '.png'), plot = p, dpi = 1000, width = 4, height = 3, units = 'in')
}
####绘制不同location、age or sex####

data_Incidence=Incidence_rate_pop_reference%>%
  group_by(year,location,age)%>%
  filter(!age %in% c('0-4','5-9','10-14'))%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_Incidence, 'D:/桌面/2023结果/预测/W/Incidence/不同国家和年龄的Incidence人口和rate.xlsx')
# data_Incidence 包含 'sex' 列（xb名称）
# 按国家分组
country_groups <- split(data_Incidence, data_Incidence$location)

for (i in 1:length(country_groups)) {
  country_name <- names(country_groups)[i]
  data_country <- country_groups[[i]]
  
  p <- ggplot() +
    # 历史期（<=2023）
    geom_line(
      data = subset(data_country, year <= 2024),
      aes(x = year, y = number, color = age, group = age),
      size = 0.6
    ) +
    geom_point(
      data = subset(data_country, year <= 2024),
      aes(x = year, y = number, color = age, group = age),
      size = 0.6
    ) +
    # 预测期（>=2024）
    geom_line(
      data = subset(data_country, year >= 2024),
      aes(x = year, y = number, color = age, group = age),
      size = 0.6
    ) +
    geom_point(
      data = subset(data_country, year >= 2024),
      aes(x = year, y = number, color = age, group = age),
      size = 0.6
    ) +
    # 预测区间带
    geom_ribbon(
      data = subset(data_country, year >= 2024),
      aes(x = year, ymin = number_lower, ymax = number_upper, fill = age, group = age),
      alpha = 0.15
    ) +
    # 垂直虚线分界
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.5) +
    # 标签和主题
    labs(
      title = paste("Incidence trends in", country_name),
      x = "Year",
      y = "Count (x10000)",
      color = "age group",
      fill  = "age group"
    ) +
    theme_classic() +
    scale_x_continuous(breaks = seq(1990, 2050, by = 10))
  
  # 确保文件名合法
  safe_country_name <- gsub("[/\\?%*:|\"<>]", "_", country_name)
  
  # 保存图片
  ggsave(
    filename = paste0('D:/桌面/2023结果/预测/W/Incidence/country/age/', safe_country_name, '.png'),
    plot = p,
    dpi =500,
    width = 6,
    height = 4,
    units = 'in'
  )
}

#### 1. 计算加权发病率 (Incidence_adjust)，按 scenario 保留####
Incidence_adjust <- Incidence_all %>%
  left_join(data_population, by = c("location", "sex", "year", "age")) %>%
  left_join(adjust, by = c("age")) %>%
  mutate(adjust_rate = `adjust rate`/100) %>%
  dplyr::select(-`adjust rate`, -`adjust rate1`, -`adjust rate2`, -`adjust rate3`) %>%
  mutate(
    weighted_rate = rate * adjust_rate,
    weighted_rate_lower = rate_lower * adjust_rate,
    weighted_rate_upper = rate_upper * adjust_rate
  )

# 2. 计算性别分组的 ASMR，按 scenario 分组
gender_year_asmr <- Incidence_adjust %>%
  group_by(location, year, sex, scenario) %>%
  summarise(
    asmr_gender = sum(weighted_rate, na.rm = TRUE),
    asmr_lower = sum(weighted_rate_lower, na.rm = TRUE),
    asmr_upper = sum(weighted_rate_upper, na.rm = TRUE),
    .groups = "drop"
  )

# 3. 计算性别人口
population_by_gender_country_year <- Incidence_adjust %>%
  group_by(location, year, sex) %>%
  summarise(
    sex_population = sum(population, na.rm = TRUE),
    .groups = "drop"
  )

# 4. 合并性别ASMR与人口
gender_asmr_with_pop <- gender_year_asmr %>%
  left_join(population_by_gender_country_year, by = c("location", "year", "sex"))

# 5. 计算国家级ASMR - 按 scenario 分组
country_year_asmr_Incidence <- gender_asmr_with_pop %>%
  group_by(location, year, scenario) %>%
  summarise(
    overall_asmr = weighted.mean(asmr_gender, w = sex_population, na.rm = TRUE),
    overall_asmr_lower = weighted.mean(asmr_lower, w = sex_population, na.rm = TRUE),
    overall_asmr_upper = weighted.mean(asmr_upper, w = sex_population, na.rm = TRUE),
    .groups = "drop"
  ) %>%
  # 添加总人口信息
  left_join(
    Incidence_adjust %>%
      group_by(location, year) %>%
      summarise(country_population = sum(population, na.rm = TRUE), .groups = "drop"),
    by = c("location", "year")
  )

# 6. 计算全球ASMR - 按 scenario 分组，用国家人口加权
global_asmr_Incidence <- country_year_asmr_Incidence %>%
  group_by(year, scenario) %>%
  summarise(
    global_asmr = weighted.mean(overall_asmr, w = country_population, na.rm = TRUE),
    global_asmr_lower = weighted.mean(overall_asmr_lower, w = country_population, na.rm = TRUE),
    global_asmr_upper = weighted.mean(overall_asmr_upper, w = country_population, na.rm = TRUE),
    .groups = "drop"
  )

B_1=ggplot() +
  # 历史 reference (黑线)
  geom_line(
    data = subset(global_asmr_Incidence, scenario == "reference" & year <= 2024),
    aes(x = year, y = global_asmr),
    color = "black", size = 0.25
  ) +
  
  # 未来 reference (蓝线+带)
  geom_line(
    data = subset(global_asmr_Incidence, scenario == "reference" & year > 2023),
    aes(x = year, y = global_asmr, color = "reference"),
    size = 0.25
  ) +
  geom_ribbon(
    data = subset(global_asmr_Incidence, scenario == "reference" & year > 2023),
    aes(x = year, ymin = global_asmr_lower, ymax = global_asmr_upper),
    fill = "blue",        # 与 reference 线颜色一致
    alpha = 0.1,
    show.legend = FALSE   # 不生成单独图例
  ) +
  
  # better (绿色线)
  geom_line(
    data = subset(global_asmr_Incidence, scenario == "better"),
    aes(x = year, y = global_asmr, color = "better"),
    size = 0.25
  ) +
  
  # worse (红色线)
  geom_line(
    data = subset(global_asmr_Incidence, scenario == "worse"),
    aes(x = year, y = global_asmr, color = "worse"),
    size = 0.25
  ) +
  
  # 竖虚线 2023
  geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.25) +
  
  # 手动设置颜色 + 顺序
  scale_color_manual(
    values = c("worse" = "red", "reference" = "blue", "better" = "forestgreen"),
    labels = c("worse" = "Worse", "reference" = "Reference", "better" = "Better"),
    breaks = c("worse", "reference", "better")
  ) +
  
  labs(
    title = "Incidence",
    x = "Year", 
    y = "Adjust rate(per 100,000)",
    color = "Scenario",
    tag = "D"
  ) +
  theme_classic() +
  theme(
    legend.position = "none",
    plot.title = element_text(size = 12),  # 设置标题字体大小
    axis.title.x = element_text(size = 12),  # 设置x轴标签字体大小
    axis.title.y = element_text(size = 12),  # 设置y轴标签字体大小
    axis.text.x = element_text(size = 12),   # 设置x轴刻度字体大小
    axis.text.y = element_text(size = 12),   # 设置y轴刻度字体大小
    legend.title = element_text(size = 12),  # 设置图例标题字体大小
    legend.text = element_text(size = 12),    # 设置图例文本字体大小
  )+
  scale_x_continuous(breaks = seq(1990, 2050, by = 10))

B_1
write.xlsx(country_year_asmr_Incidence, 'D:/桌面/2023结果/预测/W/Incidence/27个国家的Incidence调整率.xlsx')
write.xlsx(global_asmr_Incidence, 'D:/桌面/2023结果/预测/W/Incidence/西太平洋地区的Incidence调整率.xlsx')
ggsave(('D:/桌面/2023结果/预测/W/Incidence/global adjust rate.png'), plot = D_1, dpi = 1000, width =4, height = 3, units = 'in')

###dalys####
data_DALYs=DALYs_rate_pop%>%
  group_by(year,scenario)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_DALYs, 'D:/桌面/2023结果/预测/W/DALYs/西太平洋地区的DALY人口.xlsx')


# 绘制线图
c <- ggplot() +
  # 历史 reference (黑线)
  geom_line(
    data = subset(data_DALYs, scenario == "reference" & year <= 2024),
    aes(x = year, y = number),
    color = "black", size = 0.6
  ) +
  
  # 未来 reference (蓝线+带)
  geom_line(
    data = subset(data_DALYs, scenario == "reference" & year >2023),
    aes(x = year, y = number, color = "reference"),
    size = 0.6
  ) +
  geom_ribbon(
    data = subset(data_DALYs, scenario == "reference" & year >=2024 ),
    aes(x = year, ymin = number_lower, ymax = number_upper),
    fill = "blue",        # 与 reference 线颜色一致
    alpha = 0.1,
    show.legend = FALSE   # 不生成单独图例
  ) +
  
  # better (绿色线)
  geom_line(
    data = subset(data_DALYs, scenario == "better"),
    aes(x = year, y = number, color = "better"),
    size = 0.6
  ) +
  
  # worse (红色线)
  geom_line(
    data = subset(data_DALYs, scenario == "worse"),
    aes(x = year, y = number, color = "worse"),
    size = 0.6
  ) +
  
  # 竖虚线 2023
  geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.5) +
  
  # 手动设置颜色 + 顺序
  scale_color_manual(
    values = c("worse" = "red", "reference" = "blue", "better" = "forestgreen"),
    labels = c("worse" = "Worse", "reference" = "Reference", "better" = "Better"),
    breaks = c("worse", "reference", "better")
  ) +
  
  labs(
    title = "DALYs",
    x = "Year", 
    y = "Count (x100,000)",
    color = "Scenario",
    tag = "B"
  ) +
  theme_classic() +
  theme(
    legend.position = "none",
    plot.title = element_text(size =  18),  # 设置标题字体大小
    axis.title.x = element_text(size =  18),  # 设置x轴标签字体大小
    axis.title.y = element_text(size =  18),  # 设置y轴标签字体大小
    axis.text.x = element_text(size = 18),   # 设置x轴刻度字体大小
    axis.text.y = element_text(size =  18),   # 设置y轴刻度字体大小
    legend.title = element_text(size =  18),  # 设置图例标题字体大小
    legend.text = element_text(size =  18),    # 设置图例文本字体大小
  )+
  scale_x_continuous(breaks = seq(1990, 2050, by = 10))

c
ggsave(('D:/桌面/2023结果/预测/W/DALYs/global number.png'), plot = b, dpi = 500, width =4, height = 3, units = 'in')

####绘制不同国家的图####
data_DALYs=DALYs_rate_pop%>%
  group_by(location,year,scenario)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%    
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_DALYs, 'D:/桌面/2023结果/预测/W/DALYs/不同国家的DALY人口.xlsx')
# data_Incidence 包含 'location' 列（国家名称）
country_groups <- split(data_DALYs, data_DALYs$location)

# 循环绘制并保存每个国家的图形
for (i in 1:length(country_groups)) {
  country_name <- names(country_groups)[i]
  df <- country_groups[[i]]
  
  p <- ggplot() +
    # 历史 reference (黑线)
    geom_line(
      data = subset(df, scenario == "reference" & year <= 2024),
      aes(x = year, y = number),
      color = "black", size = 0.2
    ) +
    
    # 未来 reference (蓝线 + ribbon)
    geom_line(
      data = subset(df, scenario == "reference" & year > 2023),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    geom_ribbon(
      data = subset(df, scenario == "reference" & year > 2023),
      aes(x = year, ymin = number_lower, ymax = number_upper),
      fill = "blue",
      alpha = 0.05,
      show.legend = FALSE
    ) +
    
    # 未来 better (绿色线)
    geom_line(
      data = subset(df, scenario == "better"),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    
    # 未来 worse (红色线)
    geom_line(
      data = subset(df, scenario == "worse"),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    
    # 虚线分隔历史和未来
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.2) +
    
    # 手动设置颜色
    scale_color_manual(
      values = c("reference" = "blue", "better" = "forestgreen", "worse" = "red")
    ) +
    
    labs(
      title = paste("DALYs for", country_name),
      x = "Year",
      y = "Count (x100000)",
      color = "Scenario"
    ) +
    theme_classic() +
    theme(
      legend.position = "top",
      legend.direction = "horizontal",
      legend.title = element_blank(),
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      #legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )+
    scale_x_continuous(breaks = seq(1990, 2050, by = 10))
  
  # 保存图形
  safe_country_name <- gsub("[/\\?%*:|\"<>]", "_", country_name)
  ggsave(
    paste0('D:/桌面/2023结果/预测/W/DALYs/location/', safe_country_name, '.png'),
    plot = p, dpi = 500, width = 4, height = 3, units = 'in'
  )
}



####绘制不同性别####
DALYs_rate_pop_reference = DALYs_rate_pop%>%
  filter(scenario == 'reference') %>%
  select(-scenario)
data_DALYs=DALYs_rate_pop_reference%>%
  group_by(year,sex)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)

write.xlsx(data_DALYs, 'D:/桌面/2023结果/预测/W/DALYs/不同性别的DALY人口.xlsx')
# data_Incidence 包含 'sex' 列（xb名称）
sex_groups <- split(data_DALYs, data_DALYs$sex)

# 循环绘制并保存每个国家的图形
for (i in 1:length(sex_groups)) {
  # 获取当前国家名称
  sex_name <- names(sex_groups)[i]
  
  # 生成图形
  p <- ggplot(sex_groups[[i]], aes(x = year, y = number)) +
    # 绘制1990-2021年的黑色线
    #geom_point(data = subset(sex_groups[[i]], year >= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制2022-2050年的红色线
    geom_line(data = subset(sex_groups[[i]], year >= 2024), method = "loess", color = "blue", se = FALSE, size = 0.3) +
    geom_line(data = subset(sex_groups[[i]], year <= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制带状图表示rate的上下置信区间
    geom_ribbon(data = subset(sex_groups[[i]], year >= 2024),
                aes(ymin = number_lower, ymax = number_upper),
                fill = "blue", alpha = 0.1) +
    # 添加year = 2022的虚线
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.3) +
    # 添加图例和标签
    labs(
      title = paste("DALYs for", sex_name),  # 添加国家名称到标题
      x = "Year", 
      y = "Count(x100000)"
    ) +
    theme_classic() +
    scale_x_continuous(
      breaks = seq(1990, 2050, by = 10)  # 每隔5年显示一个标签
    )+
    theme(
      legend.position = "none",
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )
  
  # 确保国家名称不包含非法字符（如斜杠）
  safe_sex_name <- gsub("[/\\?%*:|\"<>]", "_", sex_name)
  
  # 保存图形，文件名为国家名称
  ggsave(paste0('D:/桌面/2023结果/预测/W/DALYs/sex/', safe_sex_name, '.png'), plot = p, dpi = 1000, width = 4, height = 3, units = 'in')
}


####绘制不同age####

data_DALYs=DALYs_rate_pop_reference%>%
  group_by(year,age,sex)%>%
  filter(!age %in% c('0-4','5-9','10-14'))%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_DALYs, 'D:/桌面/2023结果/预测/W/DALYs/不同性别和年龄的DALY人口.xlsx')
# data_DALYs包含 'sex' 列（xb名称）
age_groups <- split(data_DALYs, data_DALYs$age)

# 循环绘制并保存每个国家的图形
for (i in 1:length(age_groups)) {
  # 获取当前国家名称
  age_name <- names(age_groups)[i]
  
  # 生成图形
  p <- ggplot(age_groups[[i]], aes(x = year, y = number)) +
    geom_point(data = subset(age_groups[[i]], year >= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制1990-2021年的黑色线
    geom_line(data = subset(age_groups[[i]], year <= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制2022-2050年的红色线
    geom_line(data = subset(age_groups[[i]], year >= 2024), method = "loess", color = "red", se = FALSE, size = 0.3) +
    # 绘制带状图表示rate的上下置信区间
    geom_ribbon(data = subset(age_groups[[i]], year >= 2024),
                aes(ymin = number_lower, ymax = number_upper),
                fill = "red", alpha = 0.1) +
    # 添加year = 2022的虚线
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.3) +
    # 添加图例和标签
    labs(
      title = paste("DALYs for", age_name),  # 添加名称到标题
      x = "Year", 
      y = "Count(x100000)"
    ) +
    theme_classic() +
    scale_x_continuous(
      breaks = seq(1990, 2050, by = 10)  # 每隔5年显示一个标签
    )
  
  # 确保国家名称不包含非法字符（如斜杠）
  safe_age_name <- gsub("[/\\?%*:|\"<>]", "_", age_name)
  
  # 保存图形，文件名为国家名称
  ggsave(paste0('D:/桌面/2023结果/预测/W/DALYs/age/', safe_age_name, '.png'), plot = p, dpi = 1000, width = 4, height = 3, units = 'in')
}
####绘制不同location、age or sex####

data_DALYs=DALYs_rate_pop_reference%>%
  group_by(year,sex,location)%>%
  filter(!age %in% c('0-4','5-9','10-14'))%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_DALYs, 'D:/桌面/2023结果/预测/W/DALYs/不同国家、年龄和性别的DALYs人口和rate.xlsx')
# data_Incidence 包含 'sex' 列（xb名称）
# 按国家分组
country_groups <- split(data_DALYs, data_DALYs$location)

for (i in 1:length(country_groups)) {
  country_name <- names(country_groups)[i]
  data_country <- country_groups[[i]]
  
  p <- ggplot() +
    # 历史期（<=2023）
    geom_line(
      data = subset(data_country, year <= 2024),
      aes(x = year, y = number, color = sex, group = sex),
      size = 0.6
    ) +
    geom_point(
      data = subset(data_country, year <= 2024),
      aes(x = year, y = number, color = sex, group = sex),
      size = 0.6
    ) +
    # 预测期（>=2024）
    geom_line(
      data = subset(data_country, year >= 2024),
      aes(x = year, y = number, color = sex, group = sex),
      size = 0.6
    ) +
    geom_point(
      data = subset(data_country, year >= 2024),
      aes(x = year, y = number, color = sex, group = sex),
      size = 0.6
    ) +
    # 预测区间带
    geom_ribbon(
      data = subset(data_country, year >= 2024),
      aes(x = year, ymin = number_lower, ymax = number_upper, fill = sex, group = sex),
      alpha = 0.15
    ) +
    # 垂直虚线分界
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.5) +
    # 标签和主题
    labs(
      title = paste("DALYs trends in", country_name),
      x = "Year",
      y = "Count (x10000)",
      color = "age group",
      fill  = "age group"
    ) +
    theme_classic() +
    scale_x_continuous(breaks = seq(1990, 2050, by = 10))
  
  # 确保文件名合法
  safe_country_name <- gsub("[/\\?%*:|\"<>]", "_", country_name)
  
  # 保存图片
  ggsave(
    filename = paste0('D:/桌面/2023结果/预测/W/DALYs/country/sex/', safe_country_name, '.png'),
    plot = p,
    dpi = 1000,
    width = 6,
    height = 4,
    units = 'in'
  )
}

#### 1. 计算加权发病率 (Incidence_adjust)，按 scenario 保留####
DALYs_adjust <- DALYs_all %>%
  left_join(data_population, by = c("location", "sex", "year", "age")) %>%
  left_join(adjust, by = c("age")) %>%
  mutate(adjust_rate = `adjust rate`/100) %>%
  dplyr::select(-`adjust rate`, -`adjust rate1`, -`adjust rate2`, -`adjust rate3`) %>%
  mutate(
    weighted_rate = rate * adjust_rate,
    weighted_rate_lower = rate_lower * adjust_rate,
    weighted_rate_upper = rate_upper * adjust_rate
  )

# 2. 计算性别分组的 ASMR，按 scenario 分组
gender_year_asmr <- DALYs_adjust %>%
  group_by(location, year, sex, scenario) %>%
  summarise(
    asmr_gender = sum(weighted_rate, na.rm = TRUE),
    asmr_lower = sum(weighted_rate_lower, na.rm = TRUE),
    asmr_upper = sum(weighted_rate_upper, na.rm = TRUE),
    .groups = "drop"
  )

# 3. 计算性别人口
population_by_gender_country_year <- DALYs_adjust %>%
  group_by(location, year, sex) %>%
  summarise(
    sex_population = sum(population, na.rm = TRUE),
    .groups = "drop"
  )

# 4. 合并性别ASMR与人口
gender_asmr_with_pop <- gender_year_asmr %>%
  left_join(population_by_gender_country_year, by = c("location", "year", "sex"))

# 5. 计算国家级ASMR - 按 scenario 分组
country_year_asmr_DALYs <- gender_asmr_with_pop %>%
  group_by(location, year, scenario) %>%
  summarise(
    overall_asmr = weighted.mean(asmr_gender, w = sex_population, na.rm = TRUE),
    overall_asmr_lower = weighted.mean(asmr_lower, w = sex_population, na.rm = TRUE),
    overall_asmr_upper = weighted.mean(asmr_upper, w = sex_population, na.rm = TRUE),
    .groups = "drop"
  ) %>%
  # 添加总人口信息
  left_join(
    DALYs_adjust %>%
      group_by(location, year) %>%
      summarise(country_population = sum(population, na.rm = TRUE), .groups = "drop"),
    by = c("location", "year")
  )

# 6. 计算全球ASMR - 按 scenario 分组，用国家人口加权
global_asmr_DALYs <- country_year_asmr_DALYs %>%
  group_by(year, scenario) %>%
  summarise(
    global_asmr = weighted.mean(overall_asmr, w = country_population, na.rm = TRUE),
    global_asmr_lower = weighted.mean(overall_asmr_lower, w = country_population, na.rm = TRUE),
    global_asmr_upper = weighted.mean(overall_asmr_upper, w = country_population, na.rm = TRUE),
    .groups = "drop"
  )

C_1=ggplot() +
  # 历史 reference (黑线)
  geom_line(
    data = subset(global_asmr_DALYs, scenario == "reference" & year <= 2024),
    aes(x = year, y = global_asmr),
    color = "black", size = 0.25
  ) +
  
  # 未来 reference (蓝线+带)
  geom_line(
    data = subset(global_asmr_DALYs, scenario == "reference" & year > 2023),
    aes(x = year, y = global_asmr, color = "reference"),
    size = 0.25
  ) +
  geom_ribbon(
    data = subset(global_asmr_DALYs, scenario == "reference" & year > 2023),
    aes(x = year, ymin = global_asmr_lower, ymax = global_asmr_upper),
    fill = "blue",        # 与 reference 线颜色一致
    alpha = 0.1,
    show.legend = FALSE   # 不生成单独图例
  ) +
  
  # better (绿色线)
  geom_line(
    data = subset(global_asmr_DALYs, scenario == "better"),
    aes(x = year, y = global_asmr, color = "better"),
    size = 0.25
  ) +
  
  # worse (红色线)
  geom_line(
    data = subset(global_asmr_DALYs, scenario == "worse"),
    aes(x = year, y = global_asmr, color = "worse"),
    size = 0.25
  ) +
  
  # 竖虚线 2023
  geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.25) +
  
  # 手动设置颜色 + 顺序
  scale_color_manual(
    values = c("worse" = "red", "reference" = "blue", "better" = "forestgreen"),
    labels = c("worse" = "Worse", "reference" = "Reference", "better" = "Better"),
    breaks = c("worse", "reference", "better")
  ) +
  
  labs(
    title = "DALYs",
    x = "Year", 
    y = "Adjust rate(per 100,000)",
    color = "Scenario",
    tag = "B"
  ) +
  theme_classic() +
  theme(
    legend.position = "none",
    plot.title = element_text(size = 12),  # 设置标题字体大小
    axis.title.x = element_text(size = 12),  # 设置x轴标签字体大小
    axis.title.y = element_text(size = 12),  # 设置y轴标签字体大小
    axis.text.x = element_text(size = 12),   # 设置x轴刻度字体大小
    axis.text.y = element_text(size = 12),   # 设置y轴刻度字体大小
    legend.title = element_text(size = 12),  # 设置图例标题字体大小
    legend.text = element_text(size = 12),    # 设置图例文本字体大小
  )+
  scale_x_continuous(breaks = seq(1990, 2050, by = 10))
C_1
ggsave(('D:/桌面/DMP2结果/预测/204/DALYs/adjust_rate.png'), plot = B_1, dpi = 1000, width =4, height = 3, units = 'in')

write.xlsx(country_year_asmr_DALYs, 'D:/桌面/2023结果/预测/W/DALYs/不同国家的DALYs调整率.xlsx')
write.xlsx(global_asmr_DALYs, 'D:/桌面/2023结果/预测/W/DALYs/全球的DALYs调整率.xlsx')
###p####
data_PREVALENCE=Prevalence_rate_pop%>%
  group_by(year,scenario)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_PREVALENCE, 'D:/桌面/2023结果/预测/W/Prevalence/西太平洋地区的Prevalence人口.xlsx')



# 绘制线图
d=ggplot() +
  # 历史 reference (黑线)
  geom_line(
    data = subset(data_PREVALENCE, scenario == "reference" & year <= 2024),
    aes(x = year, y = number),
    color = "black", size =0.6
  ) +
  
  # 未来 reference (蓝线+带)
  geom_line(
    data = subset(data_PREVALENCE, scenario == "reference" & year > 2023),
    aes(x = year, y = number, color = "reference"),
    size = 0.6
  ) +
  geom_ribbon(
    data = subset(data_PREVALENCE, scenario == "reference" & year > 2023),
    aes(x = year, ymin = number_lower, ymax = number_upper),
    fill = "blue",        # 与 reference 线颜色一致
    alpha = 0.1,
    show.legend = FALSE   # 不生成单独图例
  ) +
  
  # better (绿色线)
  geom_line(
    data = subset(data_PREVALENCE, scenario == "better"),
    aes(x = year, y = number, color = "better"),
    size = 0.6
  ) +
  
  # worse (红色线)
  geom_line(
    data = subset(data_PREVALENCE, scenario == "worse"),
    aes(x = year, y = number, color = "worse"),
    size = 0.6
  ) +
  
  # 竖虚线 2023
  geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.5) +
  
  # 手动设置颜色 + 顺序
  scale_color_manual(
    values = c("worse" = "red", "reference" = "blue", "better" = "forestgreen"),
    labels = c("worse" = "Worse", "reference" = "Reference", "better" = "Better"),
    breaks = c("worse", "reference", "better")
  ) +
  
  labs(
    title = "Prevalence",
    x = "Year", 
    y = "Count (x100,000)",
    color = "Scenario",
    tag = "C"
  ) +
  theme_classic() +
  theme(
    legend.position = "none",
    plot.title = element_text(size = 18),  # 设置标题字体大小
    axis.title.x = element_text(size =  18),  # 设置x轴标签字体大小
    axis.title.y = element_text(size =  18),  # 设置y轴标签字体大小
    axis.text.x = element_text(size =  18),   # 设置x轴刻度字体大小
    axis.text.y = element_text(size =  18),   # 设置y轴刻度字体大小
    legend.title = element_text(size =  18),  # 设置图例标题字体大小
    legend.text = element_text(size =  18),    # 设置图例文本字体大小
  )+
  scale_x_continuous(breaks = seq(1990, 2050, by = 10))
d
ggsave(('D:/桌面/2023结果/预测/W/Prevalence/global number.png'), plot = d, dpi = 500, width =4, height = 3, units = 'in')

####绘制不同国家的图####
data_PREVALENCE=Prevalence_rate_pop%>%
  group_by(location,year,scenario)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%    
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_PREVALENCE, 'D:/桌面/2023结果/预测/W/Prevalence/不同国家的Prevalence人口.xlsx')
# data_PREVALENCE 包含 'location' 列（国家名称）
country_groups <- split(data_PREVALENCE, data_PREVALENCE$location)

# 循环绘制并保存每个国家的图形
for (i in 1:length(country_groups)) {
  country_name <- names(country_groups)[i]
  df <- country_groups[[i]]
  
  p <- ggplot() +
    # 历史 reference (黑线)
    geom_line(
      data = subset(df, scenario == "reference" & year <= 2024),
      aes(x = year, y = number),
      color = "black", size = 0.2
    ) +
    
    # 未来 reference (蓝线 + ribbon)
    geom_line(
      data = subset(df, scenario == "reference" & year > 2023),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    geom_ribbon(
      data = subset(df, scenario == "reference" & year > 2023),
      aes(x = year, ymin = number_lower, ymax = number_upper),
      fill = "blue",
      alpha = 0.05,
      show.legend = FALSE
    ) +
    
    # 未来 better (绿色线)
    geom_line(
      data = subset(df, scenario == "better"),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    
    # 未来 worse (红色线)
    geom_line(
      data = subset(df, scenario == "worse"),
      aes(x = year, y = number, color = scenario),
      size = 0.2
    ) +
    
    # 虚线分隔历史和未来
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.2) +
    
    # 手动设置颜色
    scale_color_manual(
      values = c("reference" = "blue", "better" = "forestgreen", "worse" = "red")
    ) +
    
    labs(
      title = paste("Prevalence for", country_name),
      x = "Year",
      y = "Count (x100000)",
      color = "Scenario"
    ) +
    theme_classic() +
    theme(
      legend.position = "top",
      legend.direction = "horizontal",
      legend.title = element_blank(),
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      #legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )+
    scale_x_continuous(breaks = seq(1990, 2050, by = 10))
  
  # 保存图形
  safe_country_name <- gsub("[/\\?%*:|\"<>]", "_", country_name)
  ggsave(
    paste0('D:/桌面/2023结果/预测/W/Prevalence/location/', safe_country_name, '.png'),
    plot = p, dpi = 500, width = 4, height = 3, units = 'in'
  )
}


####绘制不同性别####
Prevalence_rate_pop_reference = Prevalence_rate_pop%>%
  filter(scenario == 'reference') %>%
  select(-scenario)
data_PREVALENCE=Prevalence_rate_pop_reference%>%
  group_by(year,sex)%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)


write.xlsx(data_PREVALENCE, 'D:/桌面/2023结果/预测/W/Prevalence/不同性别的Prevalence人口.xlsx')
# data_PREVALENCE 包含 'sex' 列（xb名称）
sex_groups <- split(data_PREVALENCE, data_PREVALENCE$sex)

# 循环绘制并保存每个国家的图形
for (i in 1:length(sex_groups)) {
  # 获取当前国家名称
  sex_name <- names(sex_groups)[i]
  
  # 生成图形
  p <- ggplot(sex_groups[[i]], aes(x = year, y = number)) +
    # 绘制1990-2021年的黑色线
    #geom_point(data = subset(sex_groups[[i]], year >= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制2022-2050年的红色线
    geom_line(data = subset(sex_groups[[i]], year >= 2024), method = "loess", color = "blue", se = FALSE, size = 0.3) +
    geom_line(data = subset(sex_groups[[i]], year <= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制带状图表示rate的上下置信区间
    geom_ribbon(data = subset(sex_groups[[i]], year >= 2024),
                aes(ymin = number_lower, ymax = number_upper),
                fill = "blue", alpha = 0.1) +
    # 添加year = 2022的虚线
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.3) +
    # 添加图例和标签
    labs(
      title = paste("Prevalence for", sex_name),  # 添加国家名称到标题
      x = "Year", 
      y = "Count(x100000)"
    ) +
    theme_classic() +
    scale_x_continuous(
      breaks = seq(1990, 2050, by = 10)  # 每隔5年显示一个标签
    )+
    theme(
      legend.position = "none",
      plot.title = element_text(size = 6),  # 设置标题字体大小
      axis.title.x = element_text(size = 6),  # 设置x轴标签字体大小
      axis.title.y = element_text(size = 6),  # 设置y轴标签字体大小
      axis.text.x = element_text(size = 6),   # 设置x轴刻度字体大小
      axis.text.y = element_text(size = 6),   # 设置y轴刻度字体大小
      legend.title = element_text(size = 6),  # 设置图例标题字体大小
      legend.text = element_text(size = 6),    # 设置图例文本字体大小
    )
  
  # 确保国家名称不包含非法字符（如斜杠）
  safe_sex_name <- gsub("[/\\?%*:|\"<>]", "_", sex_name)
  
  # 保存图形，文件名为国家名称
  ggsave(paste0('D:/桌面/2023结果/预测/W/Prevalence/sex/', safe_sex_name, '.png'), plot = p, dpi = 1000, width = 4, height = 3, units = 'in')
}



####绘制不同age####

data_PREVALENCE=Prevalence_rate_pop_reference%>%
  group_by(year,age,sex)%>%
  filter(!age %in% c('0-4','5-9','10-14'))%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_PREVALENCE, 'D:/桌面/2023结果/预测/W/Prevalence/不同年龄的Prevalence人口.xlsx')
# data_PREVALENCE包含 'sex' 列（xb名称）
age_groups <- split(data_PREVALENCE, data_PREVALENCE$age)

# 循环绘制并保存每个国家的图形
for (i in 1:length(age_groups)) {
  # 获取当前国家名称
  age_name <- names(age_groups)[i]
  
  # 生成图形
  p <- ggplot(age_groups[[i]], aes(x = year, y = number)) +
    geom_point(data = subset(age_groups[[i]], year >= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制1990-2021年的黑色线
    geom_line(data = subset(age_groups[[i]], year <= 2024), method = "loess", color = "black", se = FALSE, size = 0.3) +
    # 绘制2022-2050年的红色线
    geom_line(data = subset(age_groups[[i]], year >= 2024), method = "loess", color = "red", se = FALSE, size = 0.3) +
    # 绘制带状图表示rate的上下置信区间
    geom_ribbon(data = subset(age_groups[[i]], year >= 2024),
                aes(ymin = number_lower, ymax = number_upper),
                fill = "red", alpha = 0.1) +
    # 添加year = 2022的虚线
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.3) +
    # 添加图例和标签
    labs(
      title = paste("Prevalence for", age_name),  # 添加名称到标题
      x = "Year", 
      y = "Count(x100000)"
    ) +
    theme_classic() +
    scale_x_continuous(
      breaks = seq(1990, 2050, by = 10)  # 每隔5年显示一个标签
    )
  
  # 确保国家名称不包含非法字符（如斜杠）
  safe_age_name <- gsub("[/\\?%*:|\"<>]", "_", age_name)
  
  # 保存图形，文件名为国家名称
  ggsave(paste0('D:/桌面/2023结果/预测/W/Prevalence/age/', safe_age_name, '.png'), plot = p, dpi = 1000, width = 4, height = 3, units = 'in')
}
####绘制不同location、age or sex####

data_PREVALENCE=Prevalence_rate_pop_reference%>%
  group_by(year,location,sex)%>%
  filter(!age %in% c('0-4','5-9','10-14'))%>%
  summarise(number = sum(number),
            number_upper = sum(number_upper),
            number_lower = sum(number_lower),
            population = sum(population))%>%
  mutate(rate = number/population,
         rate_lower =number_lower/population,
         rate_upper = number_upper/population)%>%
  #filter(year %in% c('2050','2023'))%>%
  distinct()%>%
  mutate(number = number/100000,
         number_upper = number_upper/100000,
         number_lower = number_lower/100000)
write.xlsx(data_PREVALENCE, 'D:/桌面/2023结果/预测/W/Prevalence/不同国家和性别的Prevalence人口和rate.xlsx')
# data_Incidence 包含 'sex' 列（xb名称）
# 按国家分组
country_groups <- split(data_PREVALENCE, data_PREVALENCE$location)

for (i in 1:length(country_groups)) {
  country_name <- names(country_groups)[i]
  data_country <- country_groups[[i]]
  p <- ggplot() +
    # 历史期（<=2023）
    geom_line(
      data = subset(data_country, year <= 2024),
      aes(x = year, y = number, color = sex, group = sex),
      size = 0.6
    ) +
    geom_point(
      data = subset(data_country, year <= 2024),
      aes(x = year, y = number, color = sex, group =sex),
      size = 0.6
    ) +
    # 预测期（>=2024）
    geom_line(
      data = subset(data_country, year >= 2024),
      aes(x = year, y = number, color =sex, group = sex),
      size = 0.6
    ) +
    geom_point(
      data = subset(data_country, year >= 2024),
      aes(x = year, y = number, color =sex, group = sex),
      size = 0.6
    ) +
    # 预测区间带
    geom_ribbon(
      data = subset(data_country, year >= 2024),
      aes(x = year, ymin = number_lower, ymax = number_upper, fill = sex, group = sex),
      alpha = 0.15
    ) +
    # 垂直虚线分界
    geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.5) +
    # 标签和主题
    labs(
      title = paste("Prevalence trends in", country_name),
      x = "Year",
      y = "Count (x10000)",
      color = "sex group",
      fill  = "sex group"
    ) +
    theme_classic() +
    scale_x_continuous(breaks = seq(1990, 2050, by = 10))
  
  # 确保文件名合法
  safe_country_name <- gsub("[/\\?%*:|\"<>]", "_", country_name)
  
  # 保存图片
  ggsave(
    filename = paste0('D:/桌面/2023结果/预测/W/Prevalence/country/sex/', safe_country_name, '.png'),
    plot = p,
    dpi = 1000,
    width = 6,
    height = 4,
    units = 'in'
  )
}
#### 1. 计算加权发病率 (Incidence_adjust)，按 scenario 保留####
Prevalence_adjust <- Prevalence_all %>%
  left_join(data_population, by = c("location", "sex", "year", "age")) %>%
  left_join(adjust, by = c("age")) %>%
  mutate(adjust_rate = `adjust rate`/100) %>%
  dplyr::select(-`adjust rate`, -`adjust rate1`, -`adjust rate2`, -`adjust rate3`) %>%
  mutate(
    weighted_rate = rate * adjust_rate,
    weighted_rate_lower = rate_lower * adjust_rate,
    weighted_rate_upper = rate_upper * adjust_rate
  )

# 2. 计算性别分组的 ASMR，按 scenario 分组
gender_year_asmr <-Prevalence_adjust %>%
  group_by(location, year, sex, scenario) %>%
  summarise(
    asmr_gender = sum(weighted_rate, na.rm = TRUE),
    asmr_lower = sum(weighted_rate_lower, na.rm = TRUE),
    asmr_upper = sum(weighted_rate_upper, na.rm = TRUE),
    .groups = "drop"
  )

# 3. 计算性别人口
population_by_gender_country_year <- Prevalence_adjust %>%
  group_by(location, year, sex) %>%
  summarise(
    sex_population = sum(population, na.rm = TRUE),
    .groups = "drop"
  )

# 4. 合并性别ASMR与人口
gender_asmr_with_pop <- gender_year_asmr %>%
  left_join(population_by_gender_country_year, by = c("location", "year", "sex"))

# 5. 计算国家级ASMR - 按 scenario 分组
country_year_asmr_Prevalence <- gender_asmr_with_pop %>%
  group_by(location, year, scenario) %>%
  summarise(
    overall_asmr = weighted.mean(asmr_gender, w = sex_population, na.rm = TRUE),
    overall_asmr_lower = weighted.mean(asmr_lower, w = sex_population, na.rm = TRUE),
    overall_asmr_upper = weighted.mean(asmr_upper, w = sex_population, na.rm = TRUE),
    .groups = "drop"
  ) %>%
  # 添加总人口信息
  left_join(
    Prevalence_adjust %>%
      group_by(location, year) %>%
      summarise(country_population = sum(population, na.rm = TRUE), .groups = "drop"),
    by = c("location", "year")
  )

# 6. 计算全球ASMR - 按 scenario 分组，用国家人口加权
global_asmr_Prevalence <- country_year_asmr_Prevalence %>%
  group_by(year, scenario) %>%
  summarise(
    global_asmr = weighted.mean(overall_asmr, w = country_population, na.rm = TRUE),
    global_asmr_lower = weighted.mean(overall_asmr_lower, w = country_population, na.rm = TRUE),
    global_asmr_upper = weighted.mean(overall_asmr_upper, w = country_population, na.rm = TRUE),
    .groups = "drop"
  )

D_1=ggplot() +
  # 历史 reference (黑线)
  geom_line(
    data = subset(global_asmr_Prevalence, scenario == "reference" & year <= 2024),
    aes(x = year, y = global_asmr),
    color = "black", size = 0.25
  ) +
  
  # 未来 reference (蓝线+带)
  geom_line(
    data = subset(global_asmr_Prevalence, scenario == "reference" & year > 2023),
    aes(x = year, y = global_asmr, color = "reference"),
    size = 0.25
  ) +
  geom_ribbon(
    data = subset(global_asmr_Prevalence, scenario == "reference" & year > 2023),
    aes(x = year, ymin = global_asmr_lower, ymax = global_asmr_upper),
    fill = "blue",        # 与 reference 线颜色一致
    alpha = 0.1,
    show.legend = FALSE   # 不生成单独图例
  ) +
  
  # better (绿色线)
  geom_line(
    data = subset(global_asmr_Prevalence, scenario == "better"),
    aes(x = year, y = global_asmr, color = "better"),
    size = 0.25
  ) +
  
  # worse (红色线)
  geom_line(
    data = subset(global_asmr_Prevalence, scenario == "worse"),
    aes(x = year, y = global_asmr, color = "worse"),
    size = 0.25
  ) +
  
  # 竖虚线 2023
  geom_vline(xintercept = 2024, linetype = "dashed", color = "black", size = 0.25) +
  
  # 手动设置颜色 + 顺序
  scale_color_manual(
    values = c("worse" = "red", "reference" = "blue", "better" = "forestgreen"),
    labels = c("worse" = "Worse", "reference" = "Reference", "better" = "Better"),
    breaks = c("worse", "reference", "better")
  ) +
  
  labs(
    title = "Prevalence",
    x = "Year", 
    y = "Adjust rate(per 100,000)",
    color = "Scenario",
    tag = "C"
  ) +
  theme_classic() +
  theme(
    legend.position = "none",
    plot.title = element_text(size = 12),  # 设置标题字体大小
    axis.title.x = element_text(size = 12),  # 设置x轴标签字体大小
    axis.title.y = element_text(size = 12),  # 设置y轴标签字体大小
    axis.text.x = element_text(size = 12),   # 设置x轴刻度字体大小
    axis.text.y = element_text(size = 12),   # 设置y轴刻度字体大小
    legend.title = element_text(size = 12),  # 设置图例标题字体大小
    legend.text = element_text(size = 12),    # 设置图例文本字体大小
  )+
  scale_x_continuous(breaks = seq(1990, 2050, by = 10))
D_1
ggsave(('D:/桌面/2023结果/预测/W/Prevalence/adjust_rate.png'), plot = C_1, dpi = 1000, width =4, height = 3, units = 'in')

write.xlsx(country_year_asmr_Prevalence, 'D:/桌面/2023结果/预测/W/Prevalence/27个国家的Prevalence调整率.xlsx')
write.xlsx(global_asmr_Prevalence, 'D:/桌面/2023结果/预测/W/Prevalence/西太平洋地区的Prevalence调整率.xlsx')

####tu####
library(ggpubr)
legend <- get_legend(
  a + theme(
    legend.position = "top",
    legend.direction = "horizontal",
    legend.justification = "center",
    legend.title = element_blank(),
    legend.text = element_text(size = 18)  # ← 字体大小
  )
)
cowplot::plot_grid(legend)

# 3️⃣ 拼合四个子图（两行两列）
plots <- plot_grid(
  a, c,
  d, b,
  nrow = 2, align = "hv"
)

# 4️⃣ 拼合图例 + 主体（用 cowplot 控制空白高度）
final_plot <- plot_grid(
  legend,
  plots,
  ncol = 1,
  rel_heights = c(0.06, 1), # ✅ 图例高度
  align = "v"
)
final_plot

ggsave(('D:/桌面/2023结果/预测/W/global number1.png'), plot =final_plot, dpi = 1000, width =12, height = 10, units = 'in')
C=cowplot::plot_grid(a_1, C_1 , B_1,D_1, nrow = 2)
C
plots <- plot_grid(
  a_1, C_1,
  D_1, B_1,
  nrow = 2, align = "hv"
)

# 4️⃣ 拼合图例 + 主体（用 cowplot 控制空白高度）
final_plot1 <- plot_grid(
  legend,
  plots,
  ncol = 1,
  rel_heights = c(0.06, 1), # ✅ 图例高度
  align = "v"
)
final_plot1
ggsave(('D:/桌面/2023结果/预测/W/global adjust.png'), plot = final_plot1, dpi = 500, width =12, height = 10, units = 'in')
invisible(legend)