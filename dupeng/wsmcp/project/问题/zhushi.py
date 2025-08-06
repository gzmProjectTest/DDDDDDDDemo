 # 需要比对的字段
COMPARE_FIELDS = [
    ("confirm_shr", "confirm_shr"),
    ("trade_fee", "trade_fee"),
    ("fa_nav", "fa_nav"),
]


compare_fields = []
# GROUPBY_CONFIGS 执行7次，COMPARE_FIELDS 中有几行，执行 2行，并且找，有没有fa_nav 字段，没有就跳过
for f1, f2 in COMPARE_FIELDS:
    compare_fields.append((f1, f2))

# 多组group by维度配置（包含fa_nav）
GROUPBY_CONFIGS = [
    ['confirm_date'],
    ['confirm_date', 'fund_code'],
]

field_diff_count = {}  # {groupbyItem_str: {field: 差异条数}}
for groupbyItem in GROUPBY_CONFIGS:
    groupbyItem_str = ','.join(groupbyItem)
    field_diff_count[groupbyItem_str] = {} # { field_diff_count['name'] = {}, field_diff_count['name,age] = {}

    field_diff_map = {}
    # 每个纬度都初始化一遍，key是纬度.join(), value = 0
    field_diff_map[groupbyItem_str] = {}
    for f1, f2 in COMPARE_FIELDS:
        field_diff_map[groupbyItem_str][f1] = 0

