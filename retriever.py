"""RAG-пошук: нарізання статей на чанки, вектори e5, пошук за косинусною близькістю."""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
EMB_MODEL = "intfloat/multilingual-e5-base"
CHUNK_SIZE = 1000      # за експериментом з Lab 5: 1000 символів дає кращий Hit Rate, ніж 500
CHUNK_OVERLAP = 150


def load_corpus(path=None):
    path = Path(path or HERE / "data" / "corpus.json")
    return json.loads(path.read_text(encoding="utf-8"))


def make_chunks(docs, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP):
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap, keep_separator="end",
        separators=["\n\n", "\n", ". ", " ", ""])
    return [{"text": piece, "source": d["source"]}
            for d in docs for piece in splitter.split_text(d["text"])]


class Retriever:
    def __init__(self, docs=None, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP):
        from sentence_transformers import SentenceTransformer
        self.docs = docs if docs is not None else load_corpus()
        self.chunks = make_chunks(self.docs, chunk_size, chunk_overlap)
        self.model = SentenceTransformer(EMB_MODEL)
        self.vecs = self.model.encode(["passage: " + c["text"] for c in self.chunks],
                                      normalize_embeddings=True, show_progress_bar=False)

    def search(self, question, k=4):
        q = self.model.encode(["query: " + question], normalize_embeddings=True)[0]
        scores = self.vecs @ q                       # вектори нормовані: скалярний добуток = косинус
        top = np.argsort(-scores)[:k]
        return [self.chunks[i] | {"score": float(scores[i])} for i in top]
