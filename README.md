# 淘宝用户行为数据分析 —— 从 SQL 到产品洞察

## 一、项目背景

本分析基于阿里云天池公开数据集“淘宝用户行为数据”，包含 2014 年 11 月 18 日至 12 月 18 日期间约 **523 万条**用户行为记录（浏览、收藏、加购、购买）。目标是：
- 理解用户行为分布与转化漏斗
- 识别高转化时段与热门品类
- 提出可落地的产品优化建议

## 二、数据概览

| 指标 | 数值 |
|------|------|
| 总行为记录数 | 5,234,212 条 |
| 独立用户数 | 98,743 人 |
| 时间范围 | 2014-11-18 至 2014-12-18 |
| 数据列 | user_id, item_id, behavior_type, item_category, time |

## 三、用户行为分布

![行为分布饼图](./behavior_pie.png)

从上图可以看出：
- **浏览（pv）占比 94.2%**，是绝对主导行为。
- **购买（buy）仅占 1.0%**，说明从兴趣到购买的转化效率极低。
- 收藏和加购分别占 2.8% 和 2.0%，用户深度互动意愿弱。

**产品启示**：当前产品更像一个“浏览工具”，而非“购物决策工具”。需要优化加购和收藏引导，例如在商品详情页增加“加入购物车得优惠券”的提示。

## 四、每小时浏览→购买转化率

![小时转化率](./hourly_conversion.png)

- **凌晨 0 点转化率异常高（27.8%）**，初步判断是因为“跨日购买”行为导致（用户在前一天加购，0 点后支付）。
- 排除 0 点后，**晚上 21-23 点转化率最高（约 11%）**，而凌晨 4-6 点最低（<10%）。
- 其他时段转化率维持在 10% 左右，波动不大。

**产品建议**：
- 将限时秒杀、优惠券推送、Push 通知集中在 **21:00-23:00**。
- 对 0 点的高转化现象可进一步分析，是否适合做“跨日购”活动（如前一日加购，次日 0-1 点付款额外打折）。

## 五、购买量 TOP 10 商品类目

![热门类目](./top_categories.png)

- **类目 ID 6344** 购买次数最高（6344 次），远超第二名（1863 次），头部集中效应明显。
- TOP 3 类目（6344、1863、5232）占总 TOP10 购买量的 58%。

**产品建议**：
- 首页推荐算法应给予高转化类目更高的曝光权重。
- 针对头部类目可设立独立楼层或专题活动，进一步放大 GMV。

## 六、核心 SQL 分析代码片段

以下 SQL 用于计算每小时转化率（已排除 0 点异常）：

```sql
WITH hourly_actions AS (
    SELECT 
        SUBSTR(time, 12, 2) AS hour,
        behavior_type,
        COUNT(DISTINCT user_id) AS unique_users
    FROM read_csv_auto('user_action.csv')
    WHERE behavior_type IN (1, 4) AND SUBSTR(time, 12, 2) != '00'
    GROUP BY hour, behavior_type
)
SELECT 
    a1.hour,
    a1.unique_users AS browse_users,
    COALESCE(a4.unique_users, 0) AS buy_users,
    ROUND(COALESCE(a4.unique_users, 0) * 100.0 / NULLIF(a1.unique_users, 0), 2) AS conversion_rate
FROM hourly_actions a1
LEFT JOIN hourly_actions a4 ON a1.hour = a4.hour AND a4.behavior_type = 4
WHERE a1.behavior_type = 1
ORDER BY CAST(a1.hour AS INT);