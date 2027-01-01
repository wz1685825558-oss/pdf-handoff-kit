# PDF Handoff Kit · PDF 上下文交接工具

**本地提取、保留原页码、按需交给下一位 AI。**

用 Gemini 阅读较长文档、再让 GPT 分析精简的内容时，可以用此工具处理
PDF 文本、生成交接提示词、校验页码引用。工具本身不调用任何大模型 API，
不上传你的文档，不需要 API Key。

## 安装（Windows）

需要 Python 3.10 或更新版本。进入本项目文件夹，在终端运行：

```powershell
py -m pip install .
```

## 先试试内置示例

```powershell
py -m pdf_handoff extract examples/sample.pdf -o demo
py -m pdf_handoff audit examples/notes.md --manifest demo/manifest.json
py -m pdf_handoff handoff examples/notes.md --manifest demo/manifest.json -o demo/handoff.md
```

示例 PDF 第二页故意留空，因此出现无法提取文本的提醒是正常的。

## 使用方法

**1. 提取文本并生成提示词**

```powershell
py -m pdf_handoff extract 教材.pdf -o output --goal "准备期末考试"
```

`output` 中会生成带页码的 Markdown 分块、`manifest.json` 和读文档
提示词 `gemini-prompt.md`。也可以用 `--pages 1-10,25,40-42` 选择部分页面。
页码指 PDF 从第一页开始的物理页码，不是书页印刷页码。

**2. 让 Gemini 阅读。** 上传适合的分块或原 PDF，并粘贴生成的提示词。
把 Gemini 输出保存成 UTF-8 格式的 `notes.md`，其中引用用
`[[p:7]]` 或 `[[p:7-9]]` 表示。

**3. 核对引用范围**

```powershell
py -m pdf_handoff audit notes.md --manifest output/manifest.json
```

检查越界页码、格式错误、无可提取文本的页码和未引用的文本页面。
这只是引用范围检查，不会证明 Gemini 的答案正确。

**4. 生成交接笔记交给 GPT**

```powershell
py -m pdf_handoff handoff notes.md --manifest output/manifest.json -o gpt-note.md --goal "根据材料做复习提纲"
```

将 `gpt-note.md` 上传或复制给 GPT，并提出你的具体问题。

## 注意

- 扫描版 PDF、复杂表格和数学公式可能提取不完整，请对照原文或使用 OCR。
- 分块大小按照 Unicode 字符数计算，不是 token 数，不能保证套餐额度
  或 API 费用下降的具体比例。
- 输出目录或文件必须是新的，以免覆盖旧资料。
- 只分享你有权上传的文档；工具本身在运行时不会进行网络请求。

## 测试与贡献

```powershell
py -m unittest discover -s tests -v
```

欢迎提交真实可复现的问题、测试和改进。请不要公开自己的教材原件、
账号信息或其他隐私数据。项目采用 MIT 许可证。
