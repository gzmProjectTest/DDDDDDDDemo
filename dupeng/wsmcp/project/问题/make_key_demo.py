# 表-df_ocrm
  'name'   | 'confirm_shr' | 'fund_code' | 'confirm_date'
  '张san'  |    '11111'    |     001   |   '20250111'
  '李si'   |    '22222'    |     002   |   '20250112'

df_ocrm.to_dict('records')

# 表-arrData
arrData = [
  {
    'name': '张san',
    'confirm_shr': 11111,
    'fund_code': '001',
    'confirm_date': '20250111'
  }, 
  {
    'name': '李si',
    'confirm_shr': 22222,
    'fund_code': '002',
    'confirm_date': '20250112'
  }
]

# 动态make_key（全局唯一定义）
def make_key(row, fields):
    # 第一次循环 fields = ['confirm_date']
    # 第二次循环 fields = ['confirm_date', 'fund_code']
    return '_'.join([str(row.get(f, '') if row.get(f, '') is not None else '') for f in fields])

# 多组group by维度配置（包含fa_nav）
GROUPBY_CONFIGS = [
    ['confirm_date'],
    ['confirm_date', 'fund_code'],
]

for groupbyItem in GROUPBY_CONFIGS:
  # 循环两圈。重新初始化。
    ocrm_dict = {
      make_key(r, groupbyItem): r for r in arrData # 循环两次，两条数据
    }

new_ocrm_dict = {
  '20250111': { 'name': '张san', 'confirm_shr': 11111, 'fund_code': '001', 'confirm_date': '20250111' },
  '20250112_002': { 'name': '李si', 'confirm_shr': 22222, 'fund_code': '002', 'confirm_date': '20250112' }
}