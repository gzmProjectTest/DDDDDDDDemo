
import pandas as pd  # 导入pandas库，并简写为pd



from testReport.pythonCode.testResult import TestReportFunction

# 这里必须这样传值，要不然报错
testReport = TestReportFunction(
  templates = 2,
  report_dir = './testReport/pythonCode/reports', # 导出html文件目录
  filename = 'report.html', # 导出html文件名
  title = '测试报告', # 报告标题
  tester = '王诗敏', # 测试人员
  desc = "项目测试生成的报告", # 报告描述
  testReportData = [] # 测试数据
)




# 创建一个DataFrame，包含两列：'name'和'age'，分别有两行数据
# 'name'列包含'张三'和'李四'，'age'列包含18和20
# DataFrame是pandas中用于存储表格数据的主要数据结构

df = pd.DataFrame({
    'name': ['张三', '李si', '王五'],  # 姓名列
    'age': [18, 20, 30],
    'confirm_shr': [1, 2, 3],       # 年龄列
    'confirm_date': ['2025-01-01', '2025-01-02', '2025-01-03'] # 确认日期列
})
df2 = pd.DataFrame({
    'name': ['张三', '李四', '王五'],  # 姓名列
    'age': [18, 30, 31],         # 年龄列
    'confirm_shr': [1, 4, 6],       # 年龄列
    'confirm_date': ['2025-01-01', '2025-01-02', '2025-01-03'] # 确认日期列
})
#    name  age
#    张三    18
#    李四    20
# 使用iloc[0]获取DataFrame的第0行（第一行）数据，并打印出来
# print('0',df.iloc[0])  # 输出：0 name    张三\n    age     18\nName: 0, dtype: object

# 使用iloc[1]获取DataFrame的第1行（第二行）数据，并打印出来
# print('1',df.iloc[1])  # 输出：1 name    李四\n    age     20\nName: 1, dtype: object

# 构造唯一key
def make_key(row, nav_col):
    # print('123-row', row, 'nav_col', nav_col)
    # return 张三_18 李四_20
    return f"{row['name']}_{row['age']}"

# print('12345', df.to_dict('records')) # [{'name': '张三', 'age': 18}, {'name': '李四', 'age': 20}]
# 转换为字典，key为多字段拼接-执行 
# ocrm_dict = {}
# for row in df.to_dict('records'):
    # print('key', make_key(row, 'fa_nav'))
    # ocrm_dict[make_key(row, 'fa_nav')] = row
# print('ocrm_dict', ocrm_dict)

# 转换为字典，key为多字段拼接-执行  key是绝对的唯一
ocrm_dict = {make_key(r, 'fa_nav') : r for r in df.to_dict('records')}
gp_dict = {make_key(r, 'fa_nav') : r for r in df2.to_dict('records')}
# print('ocrm_dict', ocrm_dict) #数据库表中所有的列，ocrm_dict {'张三_18': {'name': '张三', 'age': 18, 'confirm_shr': 1}, '李si_20': {'name': '李si', 'age': 20, 'confirm_shr': 2}, '王五_30': {'name': '王五', 'age': 30, 'confirm_shr': 3}}
# print('gp_dict', gp_dict) #数据库表中所有的列，gp_dict {'张三_18': {'name': '张三', 'age': 18, 'confirm_shr': 4}, '李四_30': {'name': '李四', 'age': 30, 'confirm_shr': 2}, '王五_31': {'name': '王五', 'age': 31, 'confirm_shr': 3}}

# print('df.columns', df.columns) # Index(['name', 'age'], dtype='object')
# print('df.columns.tolist()', df.columns.tolist()) # ['name', 'age']

# 字段名自动修正（小写、下划线）
def fix_field_name(field, columns):
    field = field.lower()
    for col in columns:
        if col.lower() == field:
            return col
    return field  # fallback
# 获取列名
# print('list(df.columns)', list(df.columns)) # ['name', 'age']
gp_columns = list(df.columns) # ['name', 'age', 'confirm_shr']
ocrm_columns = list(df2.columns) # ['name', 'age', 'confirm_shr']

# 需要比对的字段
COMPARE_FIELDS = [
    ("confirm_shr", "confirm_shr"),
    # ("name", "name"),
    ("age", "age")
]

# 业务字段列表
BIZ_FIELDS = [
    'age', 'name', 'confirm_shr'
]

for abc, efg in COMPARE_FIELDS: #
    print('abc', abc, 'efg', efg)
    # print()

# 给表中对比的字段，生成三个空列表
diff_by_field = {
  abc: {
    'value_diff': [], # 值不一致
    'dcm_only': [], # 只有dcm有
    'sdm_only': [] # 只有sdm有
  }
  for abc, efg in COMPARE_FIELDS
}
# {
#     'confirm_shr': {'value_diff': [], 'dcm_only': [], 'sdm_only': []},
#     'age': {'value_diff': [], 'dcm_only': [], 'sdm_only': []}
# }
# print('diff_by_field', diff_by_field)

# 绝对值输出
def abs_diff(a, b):
    try:
        # print(f"abs_diff: a={a}({type(a)}), b={b}({type(b)})") #abs_diff: a=18(<class 'int'>), b=18(<class 'int'>)
        if a is None or b is None:
            return 'None'
        return round(abs(float(a) - float(b)), 8)
    except Exception as e:
        # print(f"abs_diff error: {e}")
        return 'error'

diff_rows = []  # 所有不一致数据
for k in gp_dict: # 以gp_dict集合对象为中心， 遍历gp_dict中的key，ocrm_dict中是否存在gp_dict中的key
    if k in ocrm_dict: # 判断gp_dict中的key是否在ocrm_dict中
        gp_obj = gp_dict[k] # {'name': '张三', 'age': 18, 'confirm_shr': 4}
        ocrm_obj = ocrm_dict[k] # {'name': '张三', 'age': 18, 'confirm_shr': 1}
        # key 张三_18 
        # gp_obj === v {'name': '张三', 'age': 18, 'confirm_shr': 4}
        # ocrm_obj ===o {'name': '张三', 'age': 18, 'confirm_shr': 1}
        # print('key', k, 'v', v, 'o', o) 
        # 遍历 COMPARE_FIELDS 集合有name，age，没有confirm_shr，gp_columns / ocrm_columns 列集合中过滤，找到存在COMPARE_FIELDS中的字段
        for gp_field, sdm_field in COMPARE_FIELDS: 
            gp_column_key = fix_field_name(gp_field, gp_columns) # 找出COMPARE_FIELDS集合中的列
            # print('gp_column_key', gp_column_key) # name age
            sdm_column_key = fix_field_name(sdm_field, ocrm_columns) # 找出COMPARE_FIELDS集合中的列
            # print('sdm_column_key', sdm_column_key) # name age
            gp_val = gp_obj.get(gp_column_key)
            # print('gp_val', gp_val) #张三 18
            sdm_val = ocrm_obj.get(sdm_column_key)
            # print('sdm_val', sdm_val) # 张三 18
            diff = abs_diff(gp_val, sdm_val)
            # print('diff', diff) # 0.0
            flag = (gp_val is None or sdm_val is None) or (isinstance(diff, float) and diff > 1e-6)
            # print('flag', flag, 'gp_field', gp_field, 'sdm_field', sdm_field) # False 不会执行
            if flag:
                # print('flag--116', flag) # True 执行，将差值添加到value_diff列表中
                diff_by_field[gp_field]['value_diff'].append(k) # 唯一标识-添加到value_diff列表中
                # 构造一行，sdm/dcm字段分别填充，存放 gp_dict 或者 ocrm_dict 中的值，记录 COMPARE_FIELDS 共有字段，src 字段 记录 来源
                row = {'confirm_date': gp_obj.get('confirm_date') or ocrm_obj.get('confirm_date'), 'diff_field': gp_field, 'src': 'both'}
                for yewu_field in BIZ_FIELDS: # 遍历 BIZ_FIELDS 集合，存放业务的data值
                    row[f'sdm_{yewu_field}'] = ocrm_obj.get(yewu_field, None) # 存放业务的data值
                    row[f'dcm_{yewu_field}'] = gp_obj.get(yewu_field, None) # 存放业务的data值
                diff_rows.append(row) # 将一行数据添加到diff_rows列表中

    else: # 判断gp_dict中的key ❌不在ocrm_dict中，给confirm_shr['dcm_only']列表中添加唯一标识
        gp_obj1 = gp_dict[k] # {'name': '张三', 'age': 18, 'confirm_shr': 4}
        diff_by_field['confirm_shr']['dcm_only'].append(k) # 唯一标识-添加到dcm_only列表中
        row = {
            'confirm_date': gp_obj1.get('confirm_date'),
            'diff_field': 'confirm_shr',
            'src': 'dcm_only'
        }
        for f in BIZ_FIELDS:
            row[f'sdm_{f}'] = None
            row[f'dcm_{f}'] = gp_obj1.get(f, None)
        diff_rows.append(row) # 将一行数据添加到diff_rows列表中
# print('diff_rows', diff_rows) # 打印diff_rows列表
# [
#   {'confirm_date': '2025-01-02', 'diff_field': 'confirm_shr', 'src': 'dcm_only', 'sdm_age': None, 'dcm_age': 30, 'sdm_name': None, 'dcm_name': '李四', 'sdm_confirm_shr': None, 'dcm_confirm_shr': 4},
#   {'confirm_date': '2025-01-03', 'diff_field': 'confirm_shr', 'src': 'dcm_only', 'sdm_age': None, 'dcm_age': 31, 'sdm_name': None, 'dcm_name': '王五', 'sdm_confirm_shr': None, 'dcm_confirm_shr': 6}
# ]

def stopTest(self, case_title, case_id, case_status):
  case_row = {
    'test_title': case_title,
    'test_id': case_id,
    'state': case_status,
  }
  self.fields['results'].append(case_row)

# # 这里必须这样传值，要不然报错
# testReport = TestReportFunction(
#   templates = 2,
#   report_dir = './testReport/pythonCode/reports', # 导出html文件目录
#   filename = 'report.html', # 导出html文件名
#   title = '测试报告', # 报告标题
#   tester = '王诗敏', # 测试人员
#   desc = "项目测试生成的报告", # 报告描述
#   testReportData = [] # 测试数据
# )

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

testReport.result = set_case_result(190, 167, 23, 6)



print('207')
testReport.stopTest(
  case_id = '用例001',
  test_biao1 = 'table1',
  test_biao2 = 'table2',
  case_title ='sdm中confirm_date,fund code,business code,agency code,ta_id,fa nav维度的SUM(performance reward agency_cny)与dcm一致',
  case_status = '成功'
)

# 最后所有的数据都获取到再生成
testReport.get_reports()








