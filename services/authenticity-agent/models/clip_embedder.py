import hashlib
import numpy as np
import structlog
import PIL.Image

logger = structlog.get_logger(__name__)

class CLIPEmbedder:
    def __init__(self, model_name: str = 'openai/clip-vit-base-patch32'):
        self.model_loaded = False
        self.dim = 512
        try:
            from transformers import CLIPModel, CLIPProcessor
            self.model = CLIPModel.from_pretrained(model_name)
            self.processor = CLIPProcessor.from_pretrained(model_name)
            self.model_loaded = True
            logger.info("Successfully loaded real CLIP model.", model_name=model_name)
        except Exception as e:
            logger.warning(f"CLIP model not loaded, using mock embedder: {e}")
    
    def _get_deterministic_embedding(self, seed_str: str) -> np.ndarray:
        # Create a deterministic seed based on the input
        seed = int(hashlib.md5(seed_str.encode()).hexdigest()[:8], 16)
        rng = np.random.RandomState(seed)
        vec = rng.randn(self.dim)
        return vec / np.linalg.norm(vec)

    def embed_image(self, image: PIL.Image.Image) -> np.ndarray:
        if self.model_loaded:
            try:
                import torch
                inputs = self.processor(images=image, return_tensors="pt")
                with torch.no_grad():
                    image_features = self.model.get_image_features(**inputs)
                vec = image_features.numpy()[0]
                return vec / np.linalg.norm(vec)
            except Exception as e:
                logger.error(f"Error embedding image, falling back to mock: {e}")
                
        # Mock implementation: hash image bytes or just use size for demo
        seed_str = f"image_{image.size[0]}x{image.size[1]}"
        if hasattr(image, 'tobytes'):
            try:
                seed_str = str(hashlib.md5(image.tobytes()[:1000]).hexdigest())
            except Exception:
                pass
        return self._get_deterministic_embedding(seed_str)
    
    def embed_text(self, text: str) -> np.ndarray:
        if self.model_loaded:
            try:
                import torch
                inputs = self.processor(text=[text], padding=True, return_tensors="pt")
                with torch.no_grad():
                    text_features = self.model.get_text_features(**inputs)
                vec = text_features.numpy()[0]
                return vec / np.linalg.norm(vec)
            except Exception as e:
                logger.error(f"Error embedding text, falling back to mock: {e}")
                
        return self._get_deterministic_embedding(text)
    
    def similarity(self, emb1: np.ndarray, emb2: np.ndarray) -> float:
        # Cosine similarity (assuming vectors are normalized)
        return float(np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2)))
