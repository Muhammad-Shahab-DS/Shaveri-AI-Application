import re


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list:
    """Smart text chunking with overlap. Splits on paragraphs first, then sentences."""
    if not text or not text.strip():
        return []

    # Split into paragraphs
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    chunks = []
    current_chunk = ""
    current_words = 0

    for para in paragraphs:
        para_words = len(para.split())

        if current_words + para_words <= chunk_size:
            current_chunk += ("\n\n" if current_chunk else "") + para
            current_words += para_words
        else:
            if current_chunk:
                chunks.append(current_chunk)

            # If paragraph itself is too long, split by sentences
            if para_words > chunk_size:
                sentences = re.split(r"(?<=[.!?।])\s+", para)
                current_chunk = ""
                current_words = 0

                for sentence in sentences:
                    s_words = len(sentence.split())
                    if current_words + s_words <= chunk_size:
                        current_chunk += (" " if current_chunk else "") + sentence
                        current_words += s_words
                    else:
                        if current_chunk:
                            chunks.append(current_chunk)
                        current_chunk = sentence
                        current_words = s_words
            else:
                current_chunk = para
                current_words = para_words

    if current_chunk:
        chunks.append(current_chunk)

    # Add overlap
    result = []
    for i, chunk in enumerate(chunks):
        if i > 0 and overlap > 0:
            prev_words = chunks[i - 1].split()
            overlap_text = " ".join(prev_words[-overlap:])
            chunk = overlap_text + " " + chunk

        result.append({
            "text": chunk.strip(),
            "index": i,
            "metadata": {},
        })

    return result
