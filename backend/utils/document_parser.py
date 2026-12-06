"""文档解析工具：把 pdf / word / txt 文件读成纯文本。

新增文件类型时，只要在这里补一个 _parse_xxx 并在 parse_document 里分发即可。
"""

import io
import os

# 前端上传框也要用这份白名单（保持前后端一致）
SUPPORTED_EXTENSIONS = {"pdf", "docx", "txt", "md"}


def get_extension(filename: str) -> str:
    """取小写扩展名，不带点。"""
    return os.path.splitext(filename or "")[1].lower().lstrip(".")


def parse_document(filename: str, content: bytes) -> str:
    """按扩展名解析文档，返回纯文本。解析失败会抛 ValueError，由接口转成友好提示。"""
    ext = get_extension(filename)
    if ext == "pdf":
        return _parse_pdf(content)
    if ext == "docx":
        return _parse_docx(content)
    if ext in ("txt", "md"):
        return _parse_text(content)
    if ext == "doc":
        raise ValueError("暂不支持旧版 .doc 文件，请用 Word 另存为 .docx 后再上传")
    raise ValueError(f"不支持的文件类型：{ext or '未知'}，仅支持 pdf / docx / txt / md")


def _parse_pdf(content: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("缺少 pypdf 依赖，请执行 pip install pypdf") from exc

    reader = PdfReader(io.BytesIO(content))
    pages = [(page.extract_text() or "") for page in reader.pages]
    return "\n".join(pages)


def _parse_docx(content: bytes) -> str:
    try:
        from docx import Document
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("缺少 python-docx 依赖，请执行 pip install python-docx") from exc

    document = Document(io.BytesIO(content))
    lines = [paragraph.text for paragraph in document.paragraphs]
    # Word 里的表格也要读出来，否则政策/价格表会丢内容
    for table in document.tables:
        for row in table.rows:
            lines.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(lines)


def _parse_text(content: bytes) -> str:
    # 常见中文环境可能是 GBK 编码，这里依次尝试
    for encoding in ("utf-8", "utf-8-sig", "gb18030"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("文本编码无法识别，请另存为 UTF-8 后重试")
