from sentence_transformers import SentenceTransformer
from compliance_rag.core.config import settings

_model = None

def get_model():
    global _model
    if _model is None:
       
        model_name = getattr(settings, "embed_model", "all-MiniLM-L6-v2")
        _model = SentenceTransformer(model_name)
    return _model

def embed_texts(texts: list[str]) -> list[list[float]]:
    model = get_model()
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    return embeddings.tolist()
