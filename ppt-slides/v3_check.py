# -*- coding: utf-8 -*-
"""v3 验证：10 处改动落实 + 全稿"认真"语族残留复查 + 完整性"""
from pptx import Presentation

PPTX = r'C:/Users/Nan/Documents/GitHub/code_bromo/Bromo产品定义介绍_v3.pptx'
OUT = r'C:/Users/Nan/Documents/GitHub/code_bromo/ppt-slides/v3_check.txt'

prs = Presentation(PPTX)
lines = []
lines.append(f'Total slides: {len(prs.slides)}')

# 收集全稿文本（页, 文本）
all_items = []
for i, slide in enumerate(prs.slides, 1):
    for shape in slide.shapes:
        if shape.has_text_frame:
            t = shape.text_frame.text.strip()
            if t:
                all_items.append((i, t))

def page_join(idx):
    return ' '.join(t for i, t in all_items if i == idx)

p1, p3, p4, p6, p16, p18 = (page_join(n) for n in (1, 3, 4, 6, 16, 18))

lines.append('=== 10 处改动落实检查 ===')
checks = [
    ('1. P1 副标题', p1, '完整保留经典胶片机的质感与节奏'),
    ('2. P3 定义句', p3, '「一台完整保留经典胶片机质感与节奏的复古数码相机。」'),
    ('3. P3 收束句(AiKen是)', p3, 'AiKen 是\"便捷的复古数码\"，Bromo 是\"有仪式感的复古数码\"'),
    ('4. P4 引入句', p4, 'AiKen 卖给入门尝鲜的人，Bromo 卖给对品质与质感要求更高、也愿意为此买单的人'),
    ('5. P4 主力卡(看重的不是)', p4, '他们看重的不是参数表，而是审美与体验'),
    ('6. P4 动机分层块', p4, 'AiKen 满足入门尝鲜——便捷、低价、够用'),
    ('6b. P4 动机分层(¥600差价)', p4, '¥600 的差价买到的'),
    ('6c. P4 动机分层(真实可感知)', p4, '真实、可感知的差异'),
    ('7. P6 结论条(产品线扩展)', p6, '把产品线从入门款扩展到质感款'),
    ('8. P16(操作复古做完整)', p16, '把\"操作复古\"做完整的，目前只有 Bromo'),
    ('9. P18 收束语', p18, '把经典胶片机的质感与节奏，完整带进数码时代'),
]
for name, page_text, needle in checks:
    ok = needle in page_text
    lines.append(f'  [{"PASS" if ok else "FAIL"}] {name}')

lines.append('=== 旧表述删除检查 ===')
removed = [
    ('P1 旧副标题已删', p1, '让人重新认真拍照'),
    ('P3 旧定义句已删', p3, '让人重新认真拍照'),
    ('P3 "定义了"已删', p3, 'AiKen 定义了'),
    ('P4 旧引入句已删', p4, '认真起来'),
    ('P4 "差别不在人群收入"已删', p4, '差别不在人群收入'),
    ('P4 "对得起认真"已删', p4, '对得起认真'),
    ('P4 "不为参数表付费"已删', p4, '不为参数表付费'),
    ('P6 "品类从入门款抬升"已删', p6, '把品类从入门款抬升到质感款'),
    ('P16 "机械仪式感只有这一台"已删', p16, '只有这一台'),
    ('P18 旧收束语已删', p18, '重新值得被认真对待'),
]
for name, page_text, needle in removed:
    ok = needle not in page_text
    lines.append(f'  [{"PASS" if ok else "FAIL"}] {name}')

lines.append('=== 全稿"认真"语族残留复查 ===')
mojibake_terms = ['认真起来', '重新认真', '对得起认真', '值得被认真对待']
found_any = False
for term in mojibake_terms:
    hits = [i for i, t in all_items if term in t]
    if hits:
        lines.append(f'  WARNING: "{term}" 残留于页 {hits}')
        found_any = True
    else:
        lines.append(f'  [PASS] "{term}" 无残留')
# 附加：任何含"认真"的文本（人工确认是否合理保留）
serious_hits = [(i, t[:60]) for i, t in all_items if '认真' in t]
if serious_hits:
    lines.append('  备注：以下文本仍含"认真"二字（需人工判断是否为合理保留）：')
    for i, t in serious_hits:
        lines.append(f'    - P{i}: {t}')
else:
    lines.append('  [PASS] 全稿已无"认真"字样')

lines.append('=== 全局完整性 ===')
img_total = 0
for slide in prs.slides:
    for shape in slide.shapes:
        if shape.shape_type == 13:
            img_total += 1
lines.append(f'  Images embedded: {img_total} (expect 15)')
ph_found = False
for i, t in all_items:
    if 'TODO' in t or 'PLACEHOLDER' in t:
        lines.append(f'  WARNING: slide {i} placeholder')
        ph_found = True
if not ph_found:
    lines.append('  [PASS] No placeholders')

lines.append('=== 每页概览 ===')
for i, slide in enumerate(prs.slides, 1):
    texts = [shape.text_frame.text.strip() for shape in slide.shapes if shape.has_text_frame and shape.text_frame.text.strip()]
    first = texts[0][:28] if texts else '(no text)'
    lines.append(f'  Slide {i:2d}: {len(texts):2d} texts | {first}')

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
print('v3 check written to', OUT)
