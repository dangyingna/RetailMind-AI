"""文本分割工具。

把一份长文档切成几百字一段的小块，才能分别做向量检索。
策略：优先按段落/句号切，再按长度合并，并保留少量重叠，避免答案被切断。
"""

from typing import List, Optional

DEFAULT_SEPARATORS = ["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]


def split_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    separators: Optional[List[str]] = None,
) -> List[str]:
    text = (text or "").strip()
    if not text:
        return []
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap 必须小于 chunk_size")

    separators = separators or DEFAULT_SEPARATORS
    pieces = _split_recursive(text, chunk_size, separators)
    return _merge_pieces(pieces, chunk_size, chunk_overlap)


def _split_recursive(text: str, chunk_size: int, separators: List[str]) -> List[str]:
    if len(text) <= chunk_size:
        return [text]

    for index, separator in enumerate(separators):
        if separator == "":
            # 兜底：没有任何分隔符可用时，硬按字数切
            return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]
        if separator in text:
            parts = text.split(separator)
            pieces: List[str] = []
            for pos, part in enumerate(parts):
                # 把分隔符补回去，避免句子粘连
                piece = part + separator if pos < len(parts) - 1 else part
                pieces.extend(_split_recursive(piece, chunk_size, separators[index + 1 :]))
            return pieces

    return [text]


def _merge_pieces(pieces: List[str], chunk_size: int, chunk_overlap: int) -> List[str]:
    chunks: List[str] = []
    buffer = ""

    for piece in pieces:
        if len(buffer) + len(piece) <= chunk_size:
            buffer += piece
            continue

        if buffer:
            chunks.append(buffer)

        # 用上一块末尾若干字符做重叠，保证跨块的语义连续
        buffer = (buffer[-chunk_overlap:] if chunk_overlap and buffer else "") + piece
        while len(buffer) > chunk_size:
            chunks.append(buffer[:chunk_size])
            buffer = buffer[chunk_size - chunk_overlap :]

    if buffer.strip():
        chunks.append(buffer)

    return [chunk.strip() for chunk in chunks if chunk.strip()]
