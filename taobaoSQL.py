"""
淘宝用户行为数据分析 - 完整 SQL 分析脚本
数据文件: user_action.csv (约 480MB, 500万+ 行)
分析工具: Python + DuckDB (无需安装数据库，直接查 CSV)
输出: 控制台打印分析结果 + 导出关键结果到 CSV 文件
"""

import duckdb
import pandas as pd
from datetime import datetime

# ======================== 配置 ========================
# 请根据实际情况修改文件路径
FILE_PATH = 'user_action.csv'   # 相对路径，文件放在项目根目录下
# 如果运行报错找不到文件，改成绝对路径，例如：
# FILE_PATH = r'D:\Program Files\PycharmProjects\taobaoSQL\pythonProject2\user_action.csv'

# ======================== 连接数据库 ========================
conn = duckdb.connect()

print("=" * 60)
print("淘宝用户行为数据分析报告")
print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 60)

# ======================== 1. 数据概览 ========================
print("\n[1] 数据概览")

# 总记录数
total_rows = conn.execute(f"SELECT COUNT(*) FROM read_csv_auto('{FILE_PATH}')").fetchone()[0]
print(f"  总行为记录数: {total_rows:,}")

# 独立用户数
unique_users = conn.execute(f"SELECT COUNT(DISTINCT user_id) FROM read_csv_auto('{FILE_PATH}')").fetchone()[0]
print(f"  独立用户数: {unique_users:,}")

# 时间范围
time_range = conn.execute(f"SELECT MIN(time), MAX(time) FROM read_csv_auto('{FILE_PATH}')").fetchone()
print(f"  时间范围: {time_range[0]} 至 {time_range[1]}")

# 列名
columns = conn.execute(f"SELECT * FROM read_csv_auto('{FILE_PATH}') LIMIT 0").fetchdf().columns.tolist()
print(f"  数据列: {', '.join(columns)}")

# ======================== 2. 行为类型分布 ========================
print("\n[2] 用户行为类型分布")
behavior_stats = conn.execute(f"""
    SELECT 
        behavior_type,
        COUNT(*) AS cnt,
        ROUND(COUNT(*) * 100.0 / {total_rows}, 2) AS pct
    FROM read_csv_auto('{FILE_PATH}')
    GROUP BY behavior_type
    ORDER BY behavior_type
""").fetchdf()
print(behavior_stats.to_string(index=False))

# ======================== 3. 转化漏斗（独立用户数） ========================
print("\n[3] 各行为触及的独立用户数（转化漏斗）")
funnel = conn.execute(f"""
    SELECT 
        behavior_type,
        COUNT(DISTINCT user_id) AS unique_users
    FROM read_csv_auto('{FILE_PATH}')
    GROUP BY behavior_type
    ORDER BY behavior_type
""").fetchdf()
print(funnel.to_string(index=False))

# 计算步骤转化率
if len(funnel) >= 4:
    pv_users = funnel[funnel['behavior_type']==1]['unique_users'].values[0]
    fav_users = funnel[funnel['behavior_type']==2]['unique_users'].values[0]
    cart_users = funnel[funnel['behavior_type']==3]['unique_users'].values[0]
    buy_users = funnel[funnel['behavior_type']==4]['unique_users'].values[0]
    print(f"\n  转化率详情:")
    print(f"  浏览 → 收藏: {fav_users/pv_users*100:.2f}%")
    print(f"  收藏 → 加购: {cart_users/fav_users*100:.2f}%")
    print(f"  加购 → 购买: {buy_users/cart_users*100:.2f}%")
    print(f"  总转化（浏览→购买）: {buy_users/pv_users*100:.2f}%")

# ======================== 4. 每小时转化率（识别黄金时段） ========================
print("\n[4] 每小时浏览→购买转化率（黄金时段分析）")
hourly_conversion = conn.execute(f"""
    WITH hourly_actions AS (
        SELECT 
            SUBSTR(time, 12, 2) AS hour,
            behavior_type,
            COUNT(DISTINCT user_id) AS unique_users
        FROM read_csv_auto('{FILE_PATH}')
        WHERE behavior_type IN (1, 4)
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
    ORDER BY CAST(a1.hour AS INT)
""").fetchdf()
print(hourly_conversion.to_string(index=False))

# ======================== 5. 热门购买类目 TOP 10 ========================
print("\n[5] 购买量 TOP 10 商品类目")
top_categories = conn.execute(f"""
    SELECT 
        item_category,
        COUNT(*) AS buy_cnt
    FROM read_csv_auto('{FILE_PATH}')
    WHERE behavior_type = 4
    GROUP BY item_category
    ORDER BY buy_cnt DESC
    LIMIT 10
""").fetchdf()
print(top_categories.to_string(index=False))

# ======================== 6. 高价值用户 TOP 10（按购买次数） ========================
print("\n[6] 购买次数 TOP 10 用户")
top_buyers = conn.execute(f"""
    SELECT 
        user_id,
        COUNT(*) AS buy_cnt
    FROM read_csv_auto('{FILE_PATH}')
    WHERE behavior_type = 4
    GROUP BY user_id
    ORDER BY buy_cnt DESC
    LIMIT 10
""").fetchdf()
print(top_buyers.to_string(index=False))

# ======================== 7. 每日活跃与购买趋势（前 10 天） ========================
print("\n[7] 前10天每日活跃用户(DAU)与购买量")
daily_trend = conn.execute(f"""
    SELECT 
        SUBSTR(time, 1, 10) AS dt,
        COUNT(DISTINCT user_id) AS dau,
        SUM(CASE WHEN behavior_type = 4 THEN 1 ELSE 0 END) AS daily_purchases
    FROM read_csv_auto('{FILE_PATH}')
    GROUP BY dt
    ORDER BY dt
    LIMIT 10
""").fetchdf()
print(daily_trend.to_string(index=False))

# ======================== 8. 购物车放弃分析 ========================
print("\n[8] 加购但未购买的用户及商品数量")
abandon_stats = conn.execute(f"""
    WITH cart_users AS (
        SELECT DISTINCT user_id, item_id
        FROM read_csv_auto('{FILE_PATH}')
        WHERE behavior_type = 3
    ),
    buy_users AS (
        SELECT DISTINCT user_id, item_id
        FROM read_csv_auto('{FILE_PATH}')
        WHERE behavior_type = 4
    )
    SELECT 
        COUNT(DISTINCT c.user_id) AS cart_only_users,
        COUNT(DISTINCT c.item_id) AS cart_only_items
    FROM cart_users c
    LEFT JOIN buy_users b ON c.user_id = b.user_id AND c.item_id = b.item_id
    WHERE b.user_id IS NULL
""").fetchdf()
print(abandon_stats.to_string(index=False))

# ======================== 导出关键结果为 CSV ========================
print("\n[9] 导出分析结果到 CSV 文件")
behavior_stats.to_csv('behavior_stats.csv', index=False)
hourly_conversion.to_csv('hourly_conversion.csv', index=False)
top_categories.to_csv('top_categories.csv', index=False)
top_buyers.to_csv('top_buyers.csv', index=False)
daily_trend.to_csv('daily_trend.csv', index=False)
print("  已导出: behavior_stats.csv, hourly_conversion.csv, top_categories.csv, top_buyers.csv, daily_trend.csv")

# 关闭连接
conn.close()
print("\n分析完成！")