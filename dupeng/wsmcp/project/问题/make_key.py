'''
Author: guozhiming12321 2522692552@qq.com
Date: 2025-07-25 00:52:14
LastEditors: guozhiming12321 2522692552@qq.com
LastEditTime: 2025-07-25 18:51:04
FilePath: /D/dupeng/wsmcp/project/make_key.py
Description: 这是默认设置,请设置`customMade`, 打开koroFileHeader查看配置 进行设置: https://github.com/OBKoro1/koro1FileHeader/wiki/%E9%85%8D%E7%BD%AE
'''

from curses import keyname
import pandas as pd
# 多组group by维度配置（包含fa_nav）
GROUPBY_CONFIGS = [
    ['confirm_date'],
    ['confirm_date', 'fund_code'],
    # ['confirm_date', 'fund_code', 'business_code'],
    # ['confirm_date', 'fund_code', 'agency_code'],
    # ['confirm_date', 'fund_code', 'business_code', 'agency_code'],
    # ['confirm_date', 'fund_code', 'business_code', 'agency_code', 'ta_id'],
    # ['confirm_date', 'fund_code', 'business_code', 'agency_code', 'ta_id', 'fa_nav'],
]

# 动态make_key（全局唯一定义）
def make_key(row, groupbyItem):
    return '_'.join([str(row.get(f, '') if row.get(f, '') is not None else '') for f in groupbyItem])

df_ocrm = pd.DataFrame({
        'name': ['张三', '李si'],  # 姓名列
        # 'age': [18, 20],
        # 'confirm_shr': [1, 2],
        'fund_code': ['001', '002'],       # 年龄列
        'confirm_date': ['20250111', '20250112'] # 确认日期列
    })
    
print('日志：38--records',df_ocrm.to_dict('records'))

for groupbyItem in GROUPBY_CONFIGS:
  print('日志：42-循环两圈',groupbyItem)

  ocrm_dict = {
    make_key(item, groupbyItem): item for item in df_ocrm.to_dict('records')
  }
  
  # 日志：42-循环两圈 ['confirm_date']
  # 日志：44 {
  #   '20250111': {'name': '张三', 'fund_code': '001', 'confirm_date': '20250111'},
  #   '20250112': {'name': '李si', 'fund_code': '002', 'confirm_date': '20250112'}
  # }

  # 日志：42-循环两圈 ['confirm_date', 'fund_code']
  # 日志：44 {
  #   '20250111_001': {'name': '张三', 'fund_code': '001', 'confirm_date': '20250111'},
  #   '20250112_002': {'name': '李si', 'fund_code': '002', 'confirm_date': '20250112'}
  # }
  print('日志：44',ocrm_dict)
