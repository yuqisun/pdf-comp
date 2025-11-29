# Proposal: refine-highlight-precision

## Summary
优化 PDF 对比高亮精度，从整行高亮改为只高亮具体变化的词或短语区域，减少视觉干扰，提高差异可读性。

## Motivation
当前实现对整行进行高亮，即使只有一个词发生变化，也会高亮整行。这导致：
1. 视觉噪音大，难以快速定位实际变化点
2. 对于长行文本，用户需要人工对比才能找到具体变化
3. 不符合用户对"精确标记"的期望

## Proposed Solution
利用现有的 `TextSpan`（包含单词级 bbox）和 `WordDiff`（包含词级差异），实现词级别的精确高亮：

1. **增强词级位置匹配**：将 `WordDiff` 与对应的 `TextSpan` bbox 关联
2. **精确高亮区域**：只高亮实际变化的词，而非整行
3. **合并相邻高亮**：连续变化的词合并为一个高亮区域，避免碎片化

## Scope
- 修改 `comparator.py`：增强词级差异的位置信息
- 修改 `renderer.py`：使用词级 bbox 而非行级 bbox 进行高亮
- 修改 `extractor.py`：可能需要优化 span 提取以更好支持词级定位

## Out of Scope
- 字符级别的差异检测（粒度过细）
- PDF 表格或图片的对比

## Success Criteria
- 修改行只高亮实际变化的词，而非整行
- 新增/删除行仍高亮整行（因为整行都是变化）
- 相邻变化词合并为一个高亮区域
- 所有现有测试通过
