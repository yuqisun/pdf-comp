# pdf-comparison Specification (Delta)

## MODIFIED Requirements

### Requirement: Difference Highlighting
系统 SHALL 使用不同颜色高亮标记不同类型的差异，**对于修改的行只高亮实际变化的词或短语区域**。

#### Scenario: 高亮删除内容
- **GIVEN** 文本中有被删除的整行内容
- **WHEN** 系统生成比较结果
- **THEN** 使用红色背景高亮显示删除的整行

#### Scenario: 高亮新增内容
- **GIVEN** 文本中有新增的整行内容
- **WHEN** 系统生成比较结果
- **THEN** 使用绿色背景高亮显示新增的整行

#### Scenario: 精确高亮修改内容
- **GIVEN** 一行文本中只有部分词发生变化
- **WHEN** 系统生成比较结果
- **THEN** 只使用黄色背景高亮显示实际变化的词，而非整行

#### Scenario: 合并相邻变化区域
- **GIVEN** 一行中有多个相邻的词发生变化
- **WHEN** 系统生成比较结果
- **THEN** 将相邻的变化词合并为一个高亮区域

---

## ADDED Requirements

### Requirement: Word-Level Position Tracking
系统 SHALL 在文本比较时跟踪词级别的位置信息，以支持精确高亮。

#### Scenario: 关联词与位置
- **GIVEN** 从 PDF 提取的文本行包含多个 span（字体/样式片段）
- **WHEN** 系统比较两行文本并检测到词级差异
- **THEN** 每个差异词关联其在原始 PDF 中的边界框位置

#### Scenario: 处理跨 span 的词
- **GIVEN** 一个词的部分字符使用不同字体/样式（跨多个 span）
- **WHEN** 系统匹配词与位置
- **THEN** 合并相关 span 的边界框作为该词的位置
