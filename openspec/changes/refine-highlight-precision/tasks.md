# Tasks: refine-highlight-precision

## Task List

### Phase 1: 数据结构增强

- [x] **1.1 增强 WordDiff 数据类**
  - 在 `comparator.py` 中为 `WordDiff` 添加 `spans` 字段
  - 添加 `bbox` 属性计算合并后的边界框
  - 文件: `src/comparator.py`

- [x] **1.2 实现词-Span 匹配函数**
  - 创建 `match_words_to_spans()` 函数
  - 处理文本对齐和位置映射
  - 文件: `src/comparator.py`

### Phase 2: 比较逻辑更新

- [x] **2.1 更新词级比较逻辑**
  - 在 `_compare_words()` 中关联 span 位置
  - 从 `line_obj.spans` 提取词的位置信息
  - 文件: `src/comparator.py`

- [x] **2.2 添加单元测试**
  - 测试词-span 匹配的正确性
  - 测试边界情况（跨 span、中文等）
  - 文件: `tests/test_comparator.py`

### Phase 3: 渲染逻辑更新

- [x] **3.1 更新 collect_highlights 函数**
  - 对 MODIFIED 类型使用 word_diffs 的 span bbox
  - 合并相邻高亮区域减少碎片
  - 文件: `src/renderer.py`

- [x] **3.2 实现高亮区域合并**
  - 创建 `merge_adjacent_highlights()` 函数
  - 处理同行相邻高亮的合并
  - 文件: `src/renderer.py`

- [x] **3.3 添加渲染测试**
  - 验证词级高亮正确渲染
  - 验证合并逻辑工作正常
  - 文件: `tests/test_renderer.py`

### Phase 4: 集成验证

- [x] **4.1 端到端测试**
  - 使用实际 PDF 文件验证效果
  - 确认只有变化的词被高亮

- [x] **4.2 更新文档**
  - 更新 README 说明精确高亮功能
  - 文件: `README.md`

## Dependencies
- Task 2.1 depends on 1.1, 1.2
- Task 3.1 depends on 2.1
- Task 4.1 depends on all above
