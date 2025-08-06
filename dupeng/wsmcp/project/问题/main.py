import sys
import pandas as pd
# import pymysql
# import psycopg2
import requests
from datetime import datetime, timedelta

# 配置飞书推送
FEISHU_APP_ID = "cli_a8f2030f2637500e"
FEISHU_APP_SECRET = "xTwAEX67lkp3gZr6B3XWxe1dyUjxm2hL"
FEISHU_OPEN_ID = "ou_78eb3028dd89795db00bcd0fd49a65e8"
FEISHU_SEND_OPEN_ID = "ou_78eb3028dd89795db00bcd0fd49a65e8"

# StarRocks连接配置
STARROCKS_CONFIG = {
    'host': '10.5.113.36',
    'port': 9030,
    'user': 'sdmuser',
    'password': 'sdmuser@54321',
    'database': 'dws_sdm',
    'charset': 'utf8'
}

# 查询 sdm
def query_starrocks(sql):
    conn = pymysql.connect(**STARROCKS_CONFIG)
    df = pd.read_sql(sql, conn)
    conn.close()
    return df

# 查询 dcm
def query_gp(sql):
    conn = psycopg2.connect(dbname="dws", user="gpadmin", password="gpadmin",
                            port="5432", host="10.5.112.222", client_encoding="UTF-8")
    df = pd.read_sql(sql, con=conn)
    conn.close()
    return df



# 需要比对的字段
COMPARE_FIELDS = [
    ("confirm_shr", "confirm_shr"),
    # ("trade_fee", "trade_fee"),
    # ("fa_nav", "fa_nav"),
]

# 多组group by维度配置（包含fa_nav）
GROUPBY_CONFIGS = [
    ['confirm_date'],
    ['confirm_date', 'fund_code'],
]

# 绝对值输出
def abs_diff(a, b):
    try:
        if a is None or b is None:
            return 'None'
        return round(abs(float(a) - float(b)), 8)
    except Exception:
        return 'error'

# 目标表名
TARGET_TABLE = 'tmp_db.sdmuser_trade_groupby_diff_wsm_20250820'
SDM_TABLE_NAME = 'dws_sdm.inc_hd_trade_user_acct_fund_channel_bsns_1d'
DCM_TABLE_NAME = 'dwd.trade_ta_day'

def insert_diff_to_starrocks(conn, table_name, diff_rows):
    if not diff_rows:
        return
    insert_sql = f"""
    INSERT INTO {table_name} (
        sdm_src_system, sdm_table_name, sdm_pk_column, sdm_groupby_fields, sdm_column, sdm_value,
        dcm_src_system, dcm_table_name, dcm_pk_column, dcm_column, dcm_value,
        error_date, confirm_date, period_code, create_time
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    with conn.cursor() as cur:
        cur.executemany(insert_sql, diff_rows)
    conn.commit()

# 动态make_key（全局唯一定义）
def make_key(row, fields):
    #row = {'name': '王五', 'age': 31, 'confirm_shr': 6, 'confirm_date': '2025-01-03'}
    # ['confirm_date', 'fund_code', 'business_code', 'agency_code', 'ta_id', 'fa_nav']
    return '_'.join([str(row.get(f, '') if row.get(f, '') is not None else '') for f in fields])

select1 =[
    'SUM(confirm_shr) AS confirm_shr',
    'SUM(confirm_amt_asset) AS confirm_amt_asset',
]

select2 = [
    'SUM(confirm_volume) AS confirm_shr',
    'SUM(confirm_amt_asset) AS confirm_amt_asset',
]

# 绝对值输出
def abs_diff(a, b):
    try:
        if a is None or b is None:
            return 'None'
        return round(abs(float(a) - float(b)), 8)
    except Exception:
        return 'error'

# 自动生成用例及通过/未通过状态
def format_case_results(field_diff_map):
    lines = []
    case_id = 1
    total = passed = failed = skipped = 0
    # 新增：先统计所有未通过的维度+字段组合 ❓：这里统计有问题吧？
    failed_set = set()
    for groupbyItem in GROUPBY_CONFIGS:
        groupbyItem_str = ','.join(groupbyItem)
        if groupbyItem_str not in field_diff_map:
            continue
        for f1, f2 in COMPARE_FIELDS:
            if f1 == 'fa_nav' and 'fa_nav' not in groupbyItem:
                continue
            if field_diff_map[groupbyItem_str].get(f1, 0) > 0:
                failed_set.add((tuple(groupbyItem), f1))
    print('日志-128：failed_set', failed_set)       
    return
    # 新增：将细维度的未通过向上同步到所有包含它的粗维度
    all_failed = set()
    for groupbyItem, f1 in failed_set:
        for upper_fields in GROUPBY_CONFIGS:
            if set(groupbyItem).issubset(set(upper_fields)):
                all_failed.add((tuple(upper_fields), f1))
    # 重新生成用例统计
    for groupbyItem in GROUPBY_CONFIGS:
        groupbyItem_str = ','.join(groupbyItem)
        for f1, f2 in COMPARE_FIELDS:
            if f1 == 'fa_nav' and 'fa_nav' not in groupbyItem:
                skipped += 1
                continue
            total += 1
            passed_flag = (tuple(groupbyItem), f1) not in all_failed
            if passed_flag:
                passed += 1
            else:
                failed += 1
            status = '✅通过' if passed_flag else '❌未通过'
            lines.append(f"- 用例{case_id}：sdm中{groupbyItem_str}维度的SUM({f1})与dcm一致：{status}")
            case_id += 1
    summary = f"\n**测试统计：**\n总用例数：{total}，通过：{passed}，失败：{failed}，跳过：{skipped}"
    return '\n'.join(lines) + summary, total, passed, failed, skipped

# 主逻辑
def main():
    datetime_now = datetime.now() # 当前日期
    today = datetime_now.date() # 2025-07-24
    t1_date = (today - timedelta(days=1)).strftime('%Y-%m-%d') # 昨天 2025-07-23
    start_date = t1_date
    end_date = t1_date
    period_code = t1_date.replace('-', '') # 2025-07-23 改为 20250723
    today_str = datetime_now.strftime('%Y-%m-%d') # 2025-07-24
    create_time_str = datetime_now.strftime('%Y-%m-%d %H:%M:%S') # 2025-07-24 10:00:00
    current_time = datetime_now.strftime("%Y-%m-%d %H:%M:%S") # 2025-07-24 10:00:00

    all_diff_rows = []
    diff_count_by_group = {}  # 新增：分维度统计
    # 新增：每个维度+字段的差异计数
    field_diff_map = {}  # {groupbyItem_str: {field: 差异条数}}
    # 删除异常向下同步相关变量和逻辑
    for groupbyItem in GROUPBY_CONFIGS:        
        # SQL: sdm 
        # 纬度 + fields字段 拼接成字符串
        select_fields = ', '.join(groupbyItem + select1) # join 将 字符串 跟 数组转字符串 用逗号连接
        # select_fields = groupbyItem_str + ', ' + ', '.join(select1) # join 将 字符串 跟 数组转字符串 用逗号连接
        
        groupbyItem_str = ','.join(groupbyItem)
        # sql_ocrm = f'''
        #     SELECT {select_fields}
        #     FROM dws_sdm.inc_hd_trade_user_acct_fund_channel_bsns_1d
        #     WHERE confirm_date BETWEEN '{start_date}' AND '{end_date}'
        #       AND NOT (
        #           business_code IN ('044', '045', '035') 
        #           AND ta_id NOT IN ('ZD', 'SH', 'SZ')  
        #           AND confirm_date = application_date
        #       )
        #       AND business_code <> '031'
        #       AND ta_id <> 'S8'
        #       AND is_otc = 1
        #     GROUP BY {groupbyItem_str}
        # '''


        # SQL: dcm select/group by，fa_nav→fund_nav
        dcm_groupbyItem = []
        dcm_groupbyItem_select = []
        # 字段转换，其中一个系统（dcm）里，fa_nav 这个字段其实叫 fund_nav。
        # 拆分某个纬度下所有字段，符合fa_nav 的将字段由 fa_nav 改为 fund_nav
        for f in groupbyItem: 
            if f == 'fa_nav':
                dcm_groupbyItem.append('fund_nav')
                dcm_groupbyItem_select.append('fund_nav as fa_nav')
            else:
                dcm_groupbyItem.append(f)
                dcm_groupbyItem_select.append(f)

        select_fields2 = ', '.join(dcm_groupbyItem_select + select2)
        dcm_groupbyItem_str = ', '.join(dcm_groupbyItem)
        # sql_gp = f'''
        #     SELECT {select_fields2}
        #     FROM dwd.trade_ta_day
        #     WHERE confirm_date BETWEEN '{start_date}' AND '{end_date}'
        #       AND NOT (
        #           business_code IN ('044', '045', '035') 
        #           AND ta_id NOT IN ('ZD', 'SH', 'SZ')  
        #           AND confirm_date = application_date
        #       )
        #       AND business_code <> '031'
        #       AND LENGTH(acct_id) <> 10
        #     GROUP BY {dcm_groupbyItem_str}
        # '''

        # 查询
        # df_ocrm = query_starrocks(sql_ocrm)
        # df_gp = query_gp(sql_gp)




        df_ocrm = pd.DataFrame({
            'name': ['张san', '李si'],  # 姓名列
            # 'age': [18, 20],
            'confirm_shr': [11111, 22222],
            'fund_code': ['001', '002'],       # 年龄列
            'confirm_date': ['表1-20250111', '表1-20250112'] # 确认日期列
        })
        df_gp = pd.DataFrame({
            'name': ['张三', '李四'],  # 姓名列
            # 'age': [18, 30],         # 年龄列
            'confirm_shr': [33333, 44444],
            'fund_code': ['004', '005'],       # 年龄列
            'confirm_date': ['表2-20250222', '表2-20250224'] # 确认日期列
        })


        # 过滤 fa_nav 字段，因为fa_nav 字段在dcm中叫 fund_nav
        new_compare_fields = []
        for f1, f2 in COMPARE_FIELDS:
            if f1 == 'fa_nav' and 'fa_nav' not in groupbyItem:
                continue
            new_compare_fields.append((f1, f2))
        # 每个纬度都初始化一遍，key是纬度.join(), value = 0
        field_diff_map[groupbyItem_str] = {}
        for f1, f2 in new_compare_fields:
            field_diff_map[groupbyItem_str][f1] = 0

        

        # 纬度中的每一个对象为groupby_fields
        # groupbyItem = ['name', 'age']，那么 make_key(r, groupbyItem)
        #  make_key{ key: 每个纬度row['key'] + '_', value: row}
        ocrm_dict = {make_key(r, groupbyItem): r for r in df_ocrm.to_dict('records')}
        gp_dict = {make_key(r, groupbyItem): r for r in df_gp.to_dict('records')}

        print('日志-266：ocrm_dict', df_ocrm.to_dict('records'))
        # 获取所有集合， 如果 ocrm_dict 的 key 有 {'A', 'B', 'C'} 
        # gp_dict 的 key 有 {'B', 'C', 'D'} 
        # 那 all_keys 就是 {'A', 'B', 'C', 'D'}
        all_keys = set(ocrm_dict.keys()) | set(gp_dict.keys())
        print('日志-271：all_keys',all_keys)

        group_diff_count = 0
        # 7个纬度，表中多列
        for k in all_keys:
            print('日志-273：k',k)
            # 获取到两个字典的key， 然后遍历key，在根据key获取value值，获取不到 None
            o = ocrm_dict.get(k) # 获取不到 gp_dict 为 None
            v = gp_dict.get(k) # 获取不到 ocrm_dict 为 None
            
            # 7个纬度，表中多列不定，公共字段多行 进行3纬度对比
            for gp_field, sdm_field in new_compare_fields:
                # 获取到的字典对象 Item，判断公共的参数中，在不在这个 item中，不在为 none
                o_val = o.get(sdm_field) if o else None
                v_val = v.get(gp_field) if v else None
                # None视为0
                o_val = 0 if o_val is None else o_val
                v_val = 0 if v_val is None else v_val
                try:
                    diff = abs_diff(o_val, v_val) # 后表
                    flag = isinstance(diff, float) and diff > 1e-6 #如果 diff 是 float 类型，并且 diff 大于 1e-6（即 0.000001），那么 flag 为 True，否则为 False。
                    print('日志-292：flag',flag, diff)
                except Exception as e:
                    print(f"比对异常: key={k}, 字段={gp_field}, gp_val={v_val}, sdm_val={o_val}, 错误: {e}")
                    flag = True
                if flag:
                    error_date = (v.get('confirm_date') if v else (o.get('confirm_date') if o else None))
                    all_diff_rows.append([
                        'sdm', SDM_TABLE_NAME, k, groupbyItem_str, gp_field, o_val,
                        'dcm', DCM_TABLE_NAME, k, gp_field, v_val,
                        error_date, today_str, period_code, create_time_str
                    ])
                    group_diff_count += 1
                    field_diff_map[groupbyItem_str][gp_field] += 1
        print('日志-305：all_diff_rows',all_diff_rows)
        print(f"本维度差异条数: {group_diff_count}")
        diff_count_by_group[groupbyItem_str] = group_diff_count
        
        # ========== 5. 写入StarRocks业务临时表 ==========
        if all_diff_rows:
            print(f"即将写入临时表的差异条数: {len(all_diff_rows)}")
            print("差异示例:", all_diff_rows[:3])
        # conn = pymysql.connect(**STARROCKS_CONFIG)
        # insert_diff_to_starrocks(conn, TARGET_TABLE, all_diff_rows)
        # conn.close()
        # 飞书卡片信息
        # 分维度统计异常条数
        content_lines = []
        for group, count in diff_count_by_group.items():
            if count > 0:
                content_lines.append(f"维度 <b>{group}</b>：<font color='red'><b>{count}</b></font> 条异常")

        case_list_str = format_case_results(field_diff_map)
        return
        # group by字段(动态生成维度信息)
        # group_by_fields = ['confirm_date', 'fund_code', 'agency_code', 'business_code', 'ta_id','fa_nav']
        # group_by_str = ', '.join(group_by_fields)
      

# 自动生成测试用例


if __name__ == "__main__":
    main()
    print("\n自动生成的测试用例：")