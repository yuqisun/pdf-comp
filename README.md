# PDF Comparison Tool

比较两个文字版 PDF 文件的内容差异，生成带有差异高亮的双列对比结果 PDF。

## 功能特点

- 📄 提取 PDF 文本内容
- 🔍 智能识别差异（新增、删除、修改）
- 🎨 彩色高亮显示差异
  - 🟢 绿色：新增内容
  - 🔴 红色：删除内容
  - 🟡 黄色：修改内容
- 📊 双列并排布局，清晰对比

## 安装

### 环境要求

- Python 3.10+

### 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

```bash
python pdf_compare.py file_a.pdf file_b.pdf
```

这将生成 `comparison_result.pdf` 文件。

### 指定输出文件名

```bash
python pdf_compare.py file_a.pdf file_b.pdf -o my_comparison.pdf
```

### 显示详细信息

```bash
python pdf_compare.py file_a.pdf file_b.pdf -v
```

### 完整示例

```bash
python pdf_compare.py doc_v1.pdf doc_v2.pdf -o diff_result.pdf -v
```

输出：
```
Comparing: doc_v1.pdf vs doc_v2.pdf
Extracting text from PDFs...
  doc_v1.pdf: 5 pages, 120 lines
  doc_v2.pdf: 5 pages, 125 lines
Comparing texts...
  Found 3 added, 1 removed, 2 modified, 114 equal lines
Generating comparison PDF: diff_result.pdf
Comparison complete! Output saved to: diff_result.pdf
Differences found: 3 added, 1 removed, 2 modified
```

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `file_a` | 第一个 PDF 文件路径 | (必需) |
| `file_b` | 第二个 PDF 文件路径 | (必需) |
| `-o, --output` | 输出 PDF 文件路径 | `comparison_result.pdf` |
| `-v, --verbose` | 显示详细进度信息 | 关闭 |

## 输出格式

生成的 PDF 文件包含：

1. **标题**: "PDF Comparison Results"
2. **统计信息**: 显示新增、删除、修改、相同的行数
3. **对比表格**: 
   - 左列：第一个 PDF 的内容
   - 右列：第二个 PDF 的内容
   - 差异处用颜色高亮标记

## 限制

- ⚠️ 仅支持文字版 PDF（可复制文本的 PDF）
- ❌ 不支持扫描版/图片版 PDF
- ❌ 不支持加密的 PDF 文件
- ❌ 不支持 PDF 表单和注释的比较

## 项目结构

```
pdf_comp/
├── pdf_compare.py      # 主入口
├── requirements.txt    # 依赖
├── README.md          # 文档
├── src/
│   ├── __init__.py
│   ├── extractor.py   # PDF 文本提取
│   ├── comparator.py  # 文本差异比较
│   ├── renderer.py    # 结果 PDF 生成
│   └── cli.py         # 命令行接口
└── tests/
    ├── __init__.py
    ├── test_extractor.py
    ├── test_comparator.py
    ├── test_renderer.py
    └── test_cli.py
```

## 运行测试

```bash
pytest tests/ -v
```

## 技术栈

- **PyMuPDF (fitz)**: PDF 文本提取
- **difflib**: 文本差异比较
- **ReportLab**: PDF 生成

## License

MIT
