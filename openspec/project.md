# Project Context

## Purpose
PDF 文本比较工具 - 比较两个文字版 PDF 文件的内容差异，生成带有差异高亮的双列对比结果 PDF。

主要功能：
- 提取 PDF 文本内容
- 比较文本差异（新增、删除、修改）
- 生成双列布局的比较结果 PDF，差异处高亮显示

## Tech Stack
- Python 3.10+
- PyMuPDF (fitz) - PDF 文本提取
- difflib - 文本差异比较（Python 标准库）
- ReportLab - PDF 生成

## Project Conventions

### Code Style
- 遵循 PEP 8 规范
- 使用 type hints 进行类型注解
- 函数和类使用 docstring 文档
- 变量命名：snake_case
- 类命名：PascalCase

### Architecture Patterns
- 模块化设计，职责分离
  - `extractor.py` - PDF 文本提取
  - `comparator.py` - 文本差异比较
  - `renderer.py` - 结果 PDF 生成
  - `cli.py` - 命令行接口
- 单一入口点 `pdf_compare.py`

### Testing Strategy
- 使用 pytest 进行单元测试
- 测试文件放在 `tests/` 目录
- 每个模块对应一个测试文件
- 准备测试用 PDF 文件在 `tests/fixtures/`

### Git Workflow
- main 分支保持稳定
- 功能开发使用 feature/ 分支
- 提交信息格式：`type: description`
  - feat: 新功能
  - fix: 修复
  - docs: 文档
  - test: 测试

## Domain Context
- 仅支持文字版 PDF（可复制文本的 PDF）
- 不支持扫描版/图片版 PDF（需要 OCR）
- 差异高亮颜色约定：
  - 红色：删除的内容
  - 绿色：新增的内容
  - 黄色：修改的内容

## Important Constraints
- 不处理加密的 PDF 文件
- 不处理 PDF 表单和注释
- 输入文件必须是有效的 PDF 格式
- 专注于命令行工具，不提供 GUI

## External Dependencies
- PyMuPDF: https://pymupdf.readthedocs.io/
- ReportLab: https://www.reportlab.com/docs/reportlab-userguide.pdf
