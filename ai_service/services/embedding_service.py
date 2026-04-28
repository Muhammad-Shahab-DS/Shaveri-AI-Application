from ai_service.services.gemini_client import gemini_client
from ai_service.utils.chunker import chunk_text


async def embed_text(text: str, source_label: str, agent_id: str, tenant_id: str,
                     knowledge_item_id: str) -> list:
    """Chunk text and generate embeddings for each chunk."""
    chunks = chunk_text(text, chunk_size=500, overlap=50)

    embedded_chunks = []
    # Process in batches of 100
    batch_size = 100
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        texts = [c["text"] for c in batch]

        embeddings = await gemini_client.embed(texts)

        for j, chunk in enumerate(batch):
            embedded_chunks.append({
                "text": chunk["text"],
                "embedding": embeddings[j],
                "metadata": {
                    "source_label": source_label,
                    "chunk_index": chunk["index"],
                    **chunk.get("metadata", {}),
                },
            })

    return embedded_chunks
