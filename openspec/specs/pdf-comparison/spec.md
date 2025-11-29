# pdf-comparison Specification

## Purpose
TBD - created by archiving change add-pdf-comparison. Update Purpose after archive.
## Requirements
### Requirement: PDF Text Extraction
系统 SHALL 从文字版 PDF 文件中提取文本内容，保留基本的页面和段落结构。

#### Scenario: 成功提取单页 PDF 文本
- **GIVEN** 一个包含文本的单页 PDF 文件
- **WHEN** 系统提取该文件的文本
- **THEN** 返回该页的完整文本内容

#### Scenario: 成功提取多页 PDF 文本
- **GIVEN** 一个包含多页文本的 PDF 文件
- **WHEN** 系统提取该文件的文本
- **THEN** 返回所有页面的文本内容，按页面顺序组织

#### Scenario: 处理无效 PDF 文件
- **GIVEN** 一个损坏或不存在的文件路径
- **WHEN** 系统尝试提取文本
- **THEN** 返回明确的错误信息

---

### Requirement: Text Difference Comparison
系统 SHALL 比较两份文本内容，识别出新增、删除和修改的部分。

#### Scenario: 识别新增内容
- **GIVEN** 文件 A 包含 "第一行" 和文件 B 包含 "第一行\n新增行"
- **WHEN** 系统比较这两份文本
- **THEN** 标记 "新增行" 为文件 B 中新增的内容

#### Scenario: 识别删除内容
- **GIVEN** 文件 A 包含 "第一行\n第二行" 和文件 B 包含 "第一行"
- **WHEN** 系统比较这两份文本
- **THEN** 标记 "第二行" 为文件 A 中被删除的内容

#### Scenario: 识别修改内容
- **GIVEN** 文件 A 包含 "原始文本" 和文件 B 包含 "修改文本"
- **WHEN** 系统比较这两份文本
- **THEN** 标记 "原始" 为删除，"修改" 为新增

#### Scenario: 完全相同的文件
- **GIVEN** 两个内容完全相同的 PDF 文件
- **WHEN** 系统比较这两份文本
- **THEN** 不标记任何差异

---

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

### Requirement: Side-by-Side PDF Output
系统 SHALL 生成一个双列布局的 PDF 文件，左侧显示文件 A 内容，右侧显示文件 B 内容。

#### Scenario: 生成双列布局 PDF
- **GIVEN** 两个已比较的 PDF 文件
- **WHEN** 系统生成结果 PDF
- **THEN** 输出的 PDF 包含两列，左侧为文件 A，右侧为文件 B

#### Scenario: 显示文件标题
- **GIVEN** 文件 A 名为 "doc_v1.pdf"，文件 B 名为 "doc_v2.pdf"
- **WHEN** 系统生成结果 PDF
- **THEN** 左列标题显示 "doc_v1.pdf"，右列标题显示 "doc_v2.pdf"

#### Scenario: 处理多页内容
- **GIVEN** 两个包含多页内容的 PDF 文件
- **WHEN** 系统生成结果 PDF
- **THEN** 自动分页，保持双列布局的一致性

---

### Requirement: Command Line Interface
系统 SHALL 提供命令行接口，接受两个 PDF 文件路径作为输入。

#### Scenario: 基本命令行调用
- **GIVEN** 用户在命令行中
- **WHEN** 执行 `python pdf_compare.py file_a.pdf file_b.pdf`
- **THEN** 系统读取两个文件并生成比较结果

#### Scenario: 指定输出文件名
- **GIVEN** 用户想要自定义输出文件名
- **WHEN** 执行 `python pdf_compare.py file_a.pdf file_b.pdf -o result.pdf`
- **THEN** 比较结果保存为 "result.pdf"

#### Scenario: 默认输出文件名
- **GIVEN** 用户未指定输出文件名
- **WHEN** 执行 `python pdf_compare.py file_a.pdf file_b.pdf`
- **THEN** 比较结果保存为 "comparison_result.pdf"

#### Scenario: 文件不存在错误
- **GIVEN** 指定的 PDF 文件不存在
- **WHEN** 用户执行比较命令
- **THEN** 显示错误信息 "Error: File 'xxx.pdf' not found"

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

