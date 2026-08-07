import faiss
import numpy as np
import structlog
from typing import List, Dict, Any

logger = structlog.get_logger(__name__)

class ReferenceEmbeddingIndex:
    def __init__(self, dim: int = 512):
        self.dim = dim
        self.index = faiss.IndexFlatIP(dim)  # Inner product (cosine after normalization)
        self.metadata: List[Dict[str, Any]] = []
    
    def add_reference(self, embedding: np.ndarray, metadata: dict) -> None:
        if embedding.shape != (self.dim,):
            raise ValueError(f"Expected embedding of dimension {self.dim}, got {embedding.shape}")
        
        # Ensure it's normalized for IP to act like Cosine Similarity
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
            
        # faiss expects 2D float32 array
        emb_2d = np.array([embedding], dtype=np.float32)
        self.index.add(emb_2d)
        self.metadata.append(metadata)
    
    def search(self, query: np.ndarray, k: int = 5) -> List[Dict[str, Any]]:
        if self.index.ntotal == 0:
            return []
            
        norm = np.linalg.norm(query)
        if norm > 0:
            query = query / norm
            
        query_2d = np.array([query], dtype=np.float32)
        
        k_actual = min(k, self.index.ntotal)
        scores, indices = self.index.search(query_2d, k_actual)
        
        results = []
        for j in range(k_actual):
            idx = indices[0][j]
            score = scores[0][j]
            if idx != -1 and idx < len(self.metadata):
                res = dict(self.metadata[idx])
                res["similarity"] = float(score)
                results.append(res)
                
        return results
    
    def seed_demo_index(self, embedder: Any) -> None:
        logger.info("Seeding demo index with synthetic references")
        categories = ["electronics", "footwear", "apparel", "accessories"]
        brands = ["TechPro", "SneakPeak", "FitGear", "LuxeLife"]
        
        for i in range(50):
            cat = categories[i % len(categories)]
            brand = brands[i % len(brands)]
            text_desc = f"{brand} {cat} product variant {i}"
            emb = embedder.embed_text(text_desc)
            
            meta = {
                "brand": brand,
                "category": cat,
                "product_id": f"REF_{i:03d}",
                "image_url": f"https://example.com/ref/{i}.jpg"
            }
            self.add_reference(emb, meta)
            
        logger.info("Seeded demo index", total_references=self.index.ntotal)
    
    def save(self, path: str) -> None:
        logger.info("Saving index to path", path=path)
        faiss.write_index(self.index, f"{path}.index")
        import json
        with open(f"{path}.json", "w") as f:
            json.dump(self.metadata, f)
            
    def load(self, path: str) -> None:
        logger.info("Loading index from path", path=path)
        try:
            self.index = faiss.read_index(f"{path}.index")
            import json
            with open(f"{path}.json", "r") as f:
                self.metadata = json.load(f)
        except Exception as e:
            logger.error("Failed to load index", error=str(e))
