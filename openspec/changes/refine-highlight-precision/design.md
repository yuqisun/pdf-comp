# Design: refine-highlight-precision

## Current Architecture

```
extractor.py          comparator.py           renderer.py
┌─────────────┐      ┌──────────────┐       ┌─────────────┐
│ TextSpan    │      │ WordDiff     │       │ HighlightInfo│
│ - text      │      │ - text       │       │ - bbox (行级)│
│ - bbox ────────────│ - diff_type  │       │ - diff_type │
└─────────────┘      └──────────────┘       └─────────────┘
      │                    │                       │
      ▼                    ▼                       ▼
┌─────────────┐      ┌──────────────┐       使用 line_obj.bbox
│ TextLine    │      │ LineDiff     │       整行高亮
│ - text      │      │ - word_diffs │
│ - bbox      │      │ - line_obj_a │
│ - spans[]   │      │ - line_obj_b │
└─────────────┘      └──────────────┘
```

**问题**：WordDiff 只有文本和类型，没有位置信息；渲染时直接使用 `line_obj.bbox` 整行高亮。

## Proposed Architecture

```
extractor.py          comparator.py           renderer.py
┌─────────────┐      ┌──────────────┐       ┌─────────────┐
│ TextSpan    │      │ WordDiff     │       │ HighlightInfo│
│ - text      │      │ - text       │       │ - bbox (词级)│
│ - bbox ◄───────────│ - diff_type  │       │ - diff_type │
└─────────────┘      │ - spans[] ◄──────────└─────────────┘
                     └──────────────┘              │
                           │                       ▼
                     ┌──────────────┐       按词/span bbox
                     │ LineDiff     │       精确高亮
                     │ - word_diffs │
                     │ - line_obj_a │
                     └──────────────┘
```

## Key Changes

### 1. WordDiff 增强
```python
@dataclass
class WordDiff:
    text: str
    diff_type: DiffType
    spans: List[TextSpan] = field(default_factory=list)  # NEW: 关联的 span 位置
```

### 2. 词-Span 匹配算法
在比较时，将 WordDiff 与原始 TextLine 中的 spans 进行匹配：
- 按文本内容和顺序匹配
- 处理一个词可能跨多个 span 的情况
- 处理空格和标点符号

### 3. 高亮收集逻辑
```python
def collect_highlights(...):
    # 对于 MODIFIED 行：
    #   - 只收集变化词的 span bbox
    #   - 合并相邻的高亮区域
    # 对于 ADDED/REMOVED 行：
    #   - 仍使用整行 bbox
```

## Trade-offs

| 方案 | 优点 | 缺点 |
|------|------|------|
| **词级高亮** (选择) | 精确、清晰 | 实现复杂度增加 |
| 整行高亮 (当前) | 简单 | 视觉噪音大 |
| 字符级高亮 | 最精确 | 过于碎片化，不易阅读 |

## Edge Cases

1. **词跨多个 span**：例如加粗的部分词 → 合并相关 span 的 bbox
2. **空格处理**：空格通常不单独高亮，但变化的空格数量应反映
3. **中文无空格分词**：按 span 边界处理，不做语义分词
4. **整行新增/删除**：保持整行高亮
