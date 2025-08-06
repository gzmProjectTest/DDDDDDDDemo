import sys
import pandas as pd
import pymysql
import psycopg2
import requests
from datetime import datetime, timedelta
import time

from testReport.pythonCode.testResult import TestReportFunction
# 创建测试报告对象的实例对象，为testReport，可以获取TestReportFunction上的属性跟方法
testReport = TestReportFunction(
  templates = 2,
  report_dir = './reports', # 导出html文件目录
  filename = 'report.html', # 导出html文件名
  title = '测试报告', # 报告标题
  tester = '王诗敏', # 测试人员
  desc = "项目测试生成的报告", # 报告描述
  testReportData = [] # 测试数据
)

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

# 飞书告警相关
def get_tenant_access_token(app_id, app_secret):
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal/"
    payload = {
        "app_id": app_id,
        "app_secret": app_secret
    }
    resp = requests.post(url, json=payload)
    return resp.json()["tenant_access_token"]

# 飞书卡片
def send_card_message(token, open_id, send_open_id, alert_headers, content_detail):
    url = "https://open.feishu.cn/open-apis/message/v4/send/"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = {
        "open_id": open_id,
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "elements": [
                {
                    "tag": "markdown",
                    "text_size": "heading",
                    "text_align": "left",
                    "icon": {
                        "tag": "standard_icon",
                        "token": "chat-forbidden_outlined",
                        "color": "orange",
                        "img_key": "img_v2_38811724"
                    },
                    "content": (
                        f"<at id={send_open_id}></at> <br />"
                        f"<font color='grey'>{content_detail['GJTitle']}</font> <br />"
                        f"{content_detail['GJContent']}<br />"
                        f"<font color='grey'>{content_detail['CWTitle']}</font> <br />"
                        f"{content_detail['CWContent']} <br />"
                        "<font color='grey'>告警等级</font> <br />"
                        f"<text_tag color='red'> {content_detail['GJLevel']} </text_tag> <br />"
                        "<font color='grey'>告警时间</font> <br />"
                        f"{content_detail['GJTime']} <br />"
                    )
                }
            ],
            "header": {
                "title": {"tag": "plain_text", "content": alert_headers},
                "text_tag_list": [
                    {"tag": "text_tag", "text": {"tag": "plain_text", "content": "标签1"}, "color": "neutral"}
                ],
                "template": "red",
                "ud_icon": {"token": "chat-forbidden_outlined", "style": {"color": "red"}}
            }
        }
    }
    resp = requests.post(url, headers=headers, json=data)
    print('飞书API返回:', resp.status_code, resp.text)
    return resp.json()

# 需要比对的字段
COMPARE_FIELDS = [
    ("confirm_shr", "confirm_shr"),
    ("confirm_amt_asset", "confirm_amt_asset"),
    ("application_shr", "application_shr"),
    ("application_amt", "application_amt"),
    ("application_amt_cny", "application_amt_cny"),
    ("trade_fee_all", "trade_fee_all"),
    ("trade_fee_all_cny", "trade_fee_all_cny"),
    ("trade_fee", "trade_fee"),
    ("trade_fee_cny", "trade_fee_cny"),
    ("trade_fee_agency", "trade_fee_agency"),
    ("trade_fee_agency_cny", "trade_fee_agency_cny"),
    ("trade_fee_mng", "trade_fee_mng"),
    ("trade_fee_mng_cny", "trade_fee_mng_cny"),
    ("backend_purchase_fee", "backend_purchase_fee"),
    ("backend_purchase_fee_cny", "backend_purchase_fee_cny"),
    ("change_fund_recuperate_fee", "change_fund_recuperate_fee"),
    ("change_fund_recuperate_fee_cny", "change_fund_recuperate_fee_cny"),
    ("change_fund_fee", "change_fund_fee"),
    ("change_fund_fee_cny", "change_fund_fee_cny"),
    ("performance_reward", "performance_reward"),
    ("performance_reward_cny", "performance_reward_cny"),
    ("performance_reward_mng", "performance_reward_mng"),
    ("performance_reward_mng_cny", "performance_reward_mng_cny"),
    ("performance_reward_agency", "performance_reward_agency"),
    ("performance_reward_agency_cny", "performance_reward_agency_cny"),
    ("breach_fee", "breach_fee"),
    ("breach_fee_cny", "breach_fee_cny"),
    ("fa_nav", "fa_nav"),
]

# 多组group by维度配置（包含fa_nav）
GROUPBY_CONFIGS = [
    ['confirm_date'],
    ['confirm_date', 'fund_code'],
    ['confirm_date', 'fund_code', 'business_code'],
    ['confirm_date', 'fund_code', 'agency_code'],
    ['confirm_date', 'fund_code', 'business_code', 'agency_code'],
    ['confirm_date', 'fund_code', 'business_code', 'agency_code', 'ta_id'],
    ['confirm_date', 'fund_code', 'business_code', 'agency_code', 'ta_id', 'fa_nav'],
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
    return '_'.join([str(row.get(f, '') if row.get(f, '') is not None else '') for f in fields])

# 新增代码--设置用例结果
def set_case_result(total, passed, failed, skipped):
  # 测试用例数据
  testReportData = [
    {
      "begin_time": "",
      "results": [], # 可以是表，也可以是数据库
      "fields": {
        "all": total, # 总数
        "success": passed, # 成功
        "fail": failed, # 失败
        "skip": skipped, # 跳过
        "error": 0,
      }
    },
  ]
  return testReportData

# 主逻辑
def main():
    today = datetime.now().date()
    t1_date = (today - timedelta(days=1)).strftime('%Y-%m-%d')
    start_date = t1_date
    end_date = t1_date
    period_code = t1_date.replace('-', '')
    today_str = datetime.now().strftime('%Y-%m-%d')
    create_time_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    now = datetime.now()
    current_time = now.strftime("%Y-%m-%d %H:%M:%S")

    all_diff_rows = []
    diff_count_by_group = {}  # 新增：分维度统计
    # 新增：每个维度+字段的差异计数
    field_diff_count = {}  # {groupby_str: {field: 差异条数}}
    for groupby_fields in GROUPBY_CONFIGS:
        groupby_str = ','.join(groupby_fields)
        group_diff_count = 0
        field_diff_count[groupby_str] = {}
        # sdm动态select和group by
        select_fields = ', '.join(groupby_fields + [
            'SUM(confirm_shr) AS confirm_shr',
            'SUM(confirm_amt_asset) AS confirm_amt_asset',
            'sum(application_shr) as application_shr',
            'sum(application_amt ) as application_amt',
            'sum(application_amt_cny) as application_amt_cny',
            'SUM(trade_fee_all) AS trade_fee_all',
            'SUM(trade_fee_all_cny) AS trade_fee_all_cny',
            'SUM(trade_fee) AS trade_fee',
            'SUM(trade_fee_cny) AS trade_fee_cny',
            'SUM(trade_fee_agency) AS trade_fee_agency',
            'SUM(trade_fee_agency_cny) AS trade_fee_agency_cny',
            'SUM(trade_fee_mng) AS trade_fee_mng',
            'SUM(trade_fee_mng_cny) AS trade_fee_mng_cny',
            'sum(backend_purchase_fee) as backend_purchase_fee',
            'sum(backend_purchase_fee_cny) as backend_purchase_fee_cny',
            'sum(change_fund_recuperate_fee) as change_fund_recuperate_fee',
            'sum(change_fund_recuperate_fee_cny) as change_fund_recuperate_fee_cny',
            'sum(change_fund_fee) as change_fund_fee',
            'sum(change_fund_fee_cny) as change_fund_fee_cny',
            'sum(performance_reward) as performance_reward',
            'sum(performance_reward_cny) as performance_reward_cny',
            'sum(performance_reward_mng) as performance_reward_mng',
            'sum(performance_reward_mng_cny) as performance_reward_mng_cny',
            'sum(performance_reward_agency) as performance_reward_agency',
            'sum(performance_reward_agency_cny) as performance_reward_agency_cny',
            'sum(breach_fee) as breach_fee',
            'sum(breach_fee_cny) as breach_fee_cny'
        ])
        groupby_clause = ', '.join(groupby_fields)
        # sdm SQL
        sql_ocrm = f'''
            SELECT {select_fields}
            FROM dws_sdm.inc_hd_trade_user_acct_fund_channel_bsns_1d
            WHERE confirm_date BETWEEN '{start_date}' AND '{end_date}'
              AND NOT (
                  business_code IN ('044', '045', '035') 
                  AND ta_id NOT IN ('ZD', 'SH', 'SZ')  
                  AND confirm_date = application_date
              )
              AND business_code <> '031'
              AND ta_id <> 'S8'
              AND is_otc = 1
            GROUP BY {groupby_clause}
        '''
        # dcm select/group by，fa_nav→fund_nav
        dcm_fields = []
        dcm_select_fields = []
        for f in groupby_fields:
            if f == 'fa_nav':
                dcm_fields.append('fund_nav')
                dcm_select_fields.append('fund_nav as fa_nav')
            else:
                dcm_fields.append(f)
                dcm_select_fields.append(f)
        dcm_select_fields += [
            'SUM(confirm_volume) AS confirm_shr',
            'SUM(confirm_amount_asset) AS confirm_amt_asset',
            'sum(application_volume)     as application_shr',
            'sum(application_amount)    as application_amt',
            'sum(application_amount_cny) as application_amt_cny',
            'SUM(trade_fee_sum) AS trade_fee_all',
            'SUM(trade_fee_sum_cny) AS trade_fee_all_cny',
            'SUM(trade_fee) AS trade_fee',
            'SUM(trade_fee_cny) AS trade_fee_cny',
            'SUM(agency_fee) AS trade_fee_agency',
            'SUM(agency_fee_cny) AS trade_fee_agency_cny',
            'SUM(devolve_fee) AS trade_fee_mng',
            'SUM(devolve_fee_cny) AS trade_fee_mng_cny',
            'sum(acharge_fee) as backend_purchase_fee',
            'sum(acharge_fee_cny) as backend_purchase_fee_cny',
            'sum(convert_diff_fee) as change_fund_recuperate_fee',
            'sum(convert_diff_fee_cny) as change_fund_recuperate_fee_cny',
            'sum(change_fee) as change_fund_fee',
            'sum(change_fee_cny) as change_fund_fee_cny',
            'sum(bonus_amount) as performance_reward',
            'sum(bonus_amount_cny) as performance_reward_cny',
            'sum(bonus_man) as performance_reward_mng',
            'sum(bonus_man_cny) as performance_reward_mng_cny',
            'sum(bonus_agency) as performance_reward_agency',
            'sum(bonus_agency_cny) as performance_reward_agency_cny',
            'sum(breach_fee) as breach_fee',
            'sum(breach_fee_cny) as breach_fee_cny'
        ]
        dcm_groupby_clause = ', '.join(dcm_fields)
        sql_gp = f'''
            SELECT {', '.join(dcm_select_fields)}
            FROM dwd.trade_ta_day
            WHERE confirm_date BETWEEN '{start_date}' AND '{end_date}'
              AND NOT (
                  business_code IN ('044', '045', '035') 
                  AND ta_id NOT IN ('ZD', 'SH', 'SZ')  
                  AND confirm_date = application_date
              )
              AND business_code <> '031'
              AND LENGTH(acct_id) <> 10
            GROUP BY {dcm_groupby_clause}
        '''
        # 查询
        df_ocrm = query_starrocks(sql_ocrm)
        df_gp = query_gp(sql_gp)
        # 字段名自动修正
        def fix_field_name(field, columns):
            field = field.lower()
            for col in columns:
                if col.lower() == field:
                    return col
            return field  # fallback
        gp_columns = list(df_gp.columns)
        ocrm_columns = list(df_ocrm.columns)
        # 比对
        print(f"本次比对维度: {groupby_fields}")
        print(f"SDM数据量: {len(df_ocrm)}, DCM数据量: {len(df_gp)}")
        ocrm_dict = {make_key(r, groupby_fields): r for r in df_ocrm.to_dict('records')}
        gp_dict = {make_key(r, groupby_fields): r for r in df_gp.to_dict('records')}
        # 只在 group by 包含 fa_nav 时才比对 fa_nav 字段
        compare_fields = []
        for f1, f2 in COMPARE_FIELDS:
            if f1 == 'fa_nav' and 'fa_nav' not in groupby_fields:
                continue
            compare_fields.append((f1, f2))
        # 初始化每个字段的差异计数
        for f1, f2 in compare_fields:
            field_diff_count[groupby_str][f1] = 0
        for k in gp_dict:
            if k in ocrm_dict:
                v = gp_dict[k]
                o = ocrm_dict[k]
                for gp_field, sdm_field in compare_fields:
                    gp_field_real = fix_field_name(gp_field, gp_columns)
                    sdm_field_real = fix_field_name(sdm_field, ocrm_columns)
                    gp_val = v.get(gp_field_real)
                    sdm_val = o.get(sdm_field_real)
                    try:
                        diff = abs_diff(gp_val, sdm_val)
                        flag = (gp_val is None or sdm_val is None) or (isinstance(diff, float) and diff > 1e-6)
                    except Exception as e:
                        print(f"比对异常: key={k}, 字段={gp_field}, gp_val={gp_val}, sdm_val={sdm_val}, 错误: {e}")
                        flag = True
                    if flag:
                        error_date = v.get('confirm_date') or o.get('confirm_date')
                        all_diff_rows.append([
                            'sdm', SDM_TABLE_NAME, k, groupby_str, gp_field, sdm_val,
                            'dcm', DCM_TABLE_NAME, k, gp_field, gp_val,
                            error_date, today_str, period_code, create_time_str
                        ])
                        group_diff_count += 1
                        field_diff_count[groupby_str][gp_field] += 1
            else:
                v = gp_dict[k]
                error_date = v.get('confirm_date')
                all_diff_rows.append([
                    'sdm', SDM_TABLE_NAME, None, groupby_str, None, None,
                    'dcm', DCM_TABLE_NAME, k, 'confirm_shr', v.get('confirm_shr'),
                    error_date, today_str, period_code, create_time_str
                ])
                group_diff_count += 1
        for k in ocrm_dict:
            if k not in gp_dict:
                o = ocrm_dict[k]
                error_date = o.get('confirm_date')
                all_diff_rows.append([
                    'sdm', SDM_TABLE_NAME, k, groupby_str, 'confirm_shr', o.get('confirm_shr'),
                    'dcm', DCM_TABLE_NAME, None, None, None,
                    error_date, today_str, period_code, create_time_str
                ])
                group_diff_count += 1
        print(f"本维度差异条数: {group_diff_count}")
        diff_count_by_group[groupby_str] = group_diff_count
    # ========== 5. 写入StarRocks业务临时表 ==========
    if all_diff_rows:
        print(f"即将写入临时表的差异条数: {len(all_diff_rows)}")
        print("差异示例:", all_diff_rows[:3])
    conn = pymysql.connect(**STARROCKS_CONFIG)
    insert_diff_to_starrocks(conn, TARGET_TABLE, all_diff_rows)
    conn.close()
    # 飞书卡片信息
    # 分维度统计异常条数
    content_lines = []
    for group, count in diff_count_by_group.items():
        if count > 0:
            content_lines.append(f"维度 <b>{group}</b>：<font color='red'><b>{count}</b></font> 条异常")
    # 自动生成用例及通过/未通过状态
    def format_case_results(field_diff_count):
        lines = []
        case_id = 1
        total = passed = failed = skipped = 0
        for groupby_fields in GROUPBY_CONFIGS:
            groupby_str = ','.join(groupby_fields)
            if groupby_str not in field_diff_count:
                continue
            for f1, f2 in COMPARE_FIELDS:
                if f1 == 'fa_nav' and 'fa_nav' not in groupby_fields:
                    skipped += 1
                    continue
                total += 1
                passed_flag = field_diff_count[groupby_str].get(f1, 0) == 0
                if passed_flag:
                    passed += 1
                else:
                    failed += 1
                status = '✅通过' if passed_flag else '❌未通过'
                lines.append(f"- 用例{case_id}：sdm中{groupby_str}维度的SUM({f1})与dcm一致：{status}")

                #这里配置用例的详情参数，如用例编号，表名，用例标题，用例状态
                testReport.stopTest(
                  case_id = f'用例{case_id}', # 用例编号
                  test_biao1 = 'table1', # 表名
                  test_biao2 = 'table2', # 表名
                  case_title = f'sdm中{groupby_str}维度的SUM({f1})与dcm一致', # 用例标题
                  case_status = status # 用例状态
                )
                case_id += 1

        # 生成测试报告合集
        testReport.result = set_case_result(total, passed, failed, skipped)

        summary = f"\n**测试统计：**\n总用例数：{total}，通过：{passed}，失败：{failed}，跳过：{skipped}"
        return '\n'.join(lines) + summary, total, passed, failed, skipped

    case_list_str, total_cases, passed_cases, failed_cases, skipped_cases = format_case_results(field_diff_count)
    # group by字段(动态生成维度信息)
    group_by_fields = ['confirm_date', 'fund_code', 'agency_code', 'business_code', 'ta_id','fa_nav']
    group_by_str = ', '.join(group_by_fields)
    # 卡片内容
    # 测试范围展示逻辑
    if start_date == end_date:
        test_range_str = start_date
    else:
        test_range_str = f"{start_date}~{end_date}"
    content_detail = {
        "GJTitle": "测试名称：",
        "GJContent": f"DCM迁移交易明细表测试\n\n测试表名：dws_sdm.inc_hd_trade_user_acct_fund_channel_bsns_1d, dwd.trade_ta_day\n"
                      f"测试范围：{test_range_str}  \n"
                      f"测试维度：{group_by_str}  \n"
                      f"---\n测试结果：\n临时表：<code>{TARGET_TABLE}</code>",
        "CWTitle": "是否通过：",
        "CWContent": f"N ，<at id={FEISHU_SEND_OPEN_ID}></at>  \n不一致说明：\n" + "\n".join(content_lines) + "\n\n**用例结果：**\n" + case_list_str,
        "GJLevel": "P1",
        "GJTime": current_time
    }
    try:
        token = get_tenant_access_token(FEISHU_APP_ID, FEISHU_APP_SECRET)
        alert_headers = "告警通知：DCM迁移比对异常"
        result = send_card_message(token, FEISHU_OPEN_ID, FEISHU_SEND_OPEN_ID, alert_headers, content_detail)
        if result.get('code', -1) == 0:
            print('✅ 飞书卡片消息发送成功', result)
        else:
            print('❌ 飞书卡片消息发送失败', result)
    except Exception as e:
        print('❌ 飞书卡片消息发送失败', e)
    else:
        print("✅ 无差异，数据一致。")

# 自动生成测试用例

def generate_test_cases():
    test_cases = []
    case_id = 1
    for groupby_fields in GROUPBY_CONFIGS:
        groupby_str = ','.join(groupby_fields)
        for f1, f2 in COMPARE_FIELDS:
            # 只在 group by 包含 fa_nav 时才生成 fa_nav 用例
            if f1 == 'fa_nav' and 'fa_nav' not in groupby_fields:
                continue
            case_desc = f"用例{case_id}：sdm中{groupby_str}维度的SUM({f1})与dcm一致"
            test_cases.append(case_desc)
            case_id += 1
    return test_cases

if __name__ == "__main__":
    main()
    # 自动生成并输出测试用例
    print("\n自动生成的测试用例：")
    cases = generate_test_cases()
    for c in cases:
        print(c)