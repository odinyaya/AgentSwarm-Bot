#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""第四轮 v3：重新插入 Algorithm 1 伪代码（formalizes 段之后）"""
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r'C:\Users\Administrator\p1_review_out\P1_ITcon_full_revised_20260808.docx'
d = docx.Document(OUT)

# 找 formalizes 段落
target = None
for p in d.paragraphs:
    if 'formalizes the role-based coordination loop' in p.text:
        target = p
        break
print("formalizes para:", target is not None)

if target is not None:
    # 新建伪代码段落（BodyText 样式）
    new_p = OxmlElement('w:p')
    pPr = OxmlElement('w:pPr')
    pStyle = OxmlElement('w:pStyle')
    pStyle.set(qn('w:val'), 'BodyText')
    pPr.append(pStyle)
    new_p.append(pPr)

    lines = [
        '  status \u2190 m.poll_status()',
        '  event \u2190 {type: status.source, module: m.id, context: status.diagnostics}',
        '  if status.error \u2260 \u2205 then Alert(OPERATOR, event)',
        '  recovery \u2190 strategy.resolve(event)',
        '  m.apply_params(recovery.params)',
        '  m.safe_stop() if recovery.level = \u2018Emergency\u2019',
    ]
    for li, line in enumerate(lines):
        r = OxmlElement('w:r')
        rPr = OxmlElement('w:rPr')
        rf = OxmlElement('w:rFonts')
        rf.set(qn('w:ascii'), 'Consolas'); rf.set(qn('w:hAnsi'), 'Consolas')
        sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '18')
        it = OxmlElement('w:i')
        rPr.append(rf); rPr.append(sz); rPr.append(it)
        r.append(rPr)
        t = OxmlElement('w:t')
        t.set(qn('xml:space'), 'preserve')
        t.text = line
        r.append(t)
        new_p.append(r)
        if li < len(lines) - 1:
            br_r = OxmlElement('w:r')
            br_r.append(OxmlElement('w:br'))
            new_p.append(br_r)

    target._p.addnext(new_p)
    print("Algorithm 1 pseudo-code inserted")

d.save(OUT)
print("saved")
