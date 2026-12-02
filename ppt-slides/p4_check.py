# -*- coding: utf-8 -*-
"""P4 重做版验证：新大纲内容落实 + 全局完整性"""
from pptx import Presentation

PPTX = r'C:/Users/Nan/Documents/GitHub/code_bromo/Bromo_temp.pptx'
OUT = r'C:/Users/Nan/Documents/GitHub/code_bromo/ppt-slides/p4_check.txt'

prs = Presentation(PPTX)
lines = []
lines.append(f'Total slides: {len(prs.slides)}')

def slide_texts(idx):
    texts = []
    for shape in prs.slides[idx].shapes:
        if shape.has_text_frame:
            t = shape.text_frame.text.strip()
            if t:
                texts.append(t)
    return texts

# --- P4 (索引 3) 新内容检查 ---
t4 = slide_texts(3)
p4_all = ' '.join(t4)

checks = {
    '引入句（想试试/认真起来）': '想试试' in p4_all and '认真起来' in p4_all,
    '主力卡标题「复古数码玩家」': '复古数码玩家' in p4_all,
    '主力标签': '主力' in p4_all,
    '主力卡-钱包投票（CCD/拍立得/半格）': 'CCD 相机' in p4_all and '拍立得' in p4_all and '半格胶片机' in p4_all,
    '主力卡-不为参数表付费': '不为参数表付费' in p4_all,
    '主力卡-生活场景句': '街角、朋友、一卷 36 张的周末' in p4_all,
    '次要卡「从胶片退坑的人」': '从胶片退坑的人' in p4_all,
    '次要标签': '次要转化' in p4_all,
    '次要卡-节奏保留论证': '节奏正是 Bromo 完整保留' in p4_all,
    '灰色小注-排除硬核玩家': '硬核胶片玩家不在目标用户内' in p4_all and '真底片' in p4_all,
    '分析面板标题': '与 AiKen 的用户关系' in p4_all,
    '面板副标题（同一波需求，动机分层）': '同一波需求，动机分层' in p4_all,
    '面板-需求同源': '需求同源' in p4_all and '市场教育与认知成本已被摊薄' in p4_all,
    '面板-动机分层': '动机分层' in p4_all and '投入深度' in p4_all,
    '面板-增量所在-存量升级': '存量升级' in p4_all,
    '面板-增量所在-价位补位': '价位补位' in p4_all and '¥1000–1500' in p4_all,
    '底部礼品行': '另一条自然通路是礼品' in p4_all,
}

# 删除项检查（不应再出现）
removed = {
    '旧引入句已删除': '口袋里最有性格' not in p4_all,
    '胶片爱好者卡已删除': '胶片爱好者' not in p4_all,
    '俏皮话-胶片的灵魂已删除': '胶片的灵魂' not in p4_all,
    '俏皮话-送得出手已删除': '送得出手' not in p4_all,
    '场景胶囊-citywalk已删除': 'citywalk' not in p4_all,
    '场景胶囊-旅行随拍已删除': '旅行随拍' not in p4_all,
    '场景胶囊-纪念日记录已删除': '纪念日记录' not in p4_all,
}

lines.append('=== P4 新内容检查 ===')
for name, ok in checks.items():
    lines.append(f'  [{"PASS" if ok else "FAIL"}] {name}')
lines.append('=== P4 删除项检查 ===')
for name, ok in removed.items():
    lines.append(f'  [{"PASS" if ok else "FAIL"}] {name}')

# --- P6 结论条微调检查 (索引 5) ---
t6 = slide_texts(5)
p6_all = ' '.join(t6)
lines.append('=== P6 结论条微调 ===')
lines.append(f'  [{"PASS" if "用户同源、动机分层" in p6_all else "FAIL"}] 结论条末尾追加"用户同源、动机分层"')

# --- 全局完整性 ---
lines.append('=== 全局 ===')
img_total = 0
for slide in prs.slides:
    for shape in slide.shapes:
        if shape.shape_type == 13:
            img_total += 1
lines.append(f'  Images embedded: {img_total} (expect 15)')

ph_words = ['TODO', 'PLACEHOLDER']
ph_found = False
for i, slide in enumerate(prs.slides, 1):
    for shape in slide.shapes:
        if shape.has_text_frame:
            t = shape.text_frame.text
            for w in ph_words:
                if w in t:
                    lines.append(f'  WARNING: slide {i} placeholder')
                    ph_found = True
if not ph_found:
    lines.append('  [PASS] No placeholders')

# 每页首文本
lines.append('=== 每页概览 ===')
for i, slide in enumerate(prs.slides, 1):
    texts = [shape.text_frame.text.strip() for shape in slide.shapes if shape.has_text_frame and shape.text_frame.text.strip()]
    first = texts[0][:28] if texts else '(no text)'
    lines.append(f'  Slide {i:2d}: {len(texts):2d} texts | {first}')

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
print('P4 check written to', OUT)
