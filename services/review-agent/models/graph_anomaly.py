import networkx as nx
from datetime import datetime, timedelta
import structlog
from typing import List, Dict, Any

logger = structlog.get_logger(__name__)

class ReviewGraphAnalyzer:
    def __init__(self):
        self.G = nx.Graph()  # Bipartite: reviewers + products
        self.reviewer_ips = {}  # {reviewer_id: ip_subnet}
        self.review_timestamps = []  # list of (reviewer_id, product_id, timestamp)
    
    def add_review_event(self, reviewer_id: str, product_id: str, ip_address: str, timestamp: datetime) -> None:
        self.G.add_node(reviewer_id, bipartite=0, type='reviewer')
        self.G.add_node(product_id, bipartite=1, type='product')
        self.G.add_edge(reviewer_id, product_id, timestamp=timestamp)
        
        # Store /24 subnet
        subnet = '.'.join(ip_address.split('.')[:3]) + '.0/24'
        self.reviewer_ips[reviewer_id] = subnet
        self.review_timestamps.append((reviewer_id, product_id, timestamp))
    
    def detect_clusters(self) -> List[Dict[str, Any]]:
        clusters = []
        
        # Create a projected graph of reviewers connected if they review the same product
        reviewer_nodes = [n for n, d in self.G.nodes(data=True) if d.get('type') == 'reviewer']
        try:
            from networkx.algorithms import bipartite
            reviewer_graph = bipartite.projected_graph(self.G, reviewer_nodes)
        except Exception:
            # Fallback if bipartite graph is not properly formed
            return clusters

        # 2. Compute communities (simple connected components for demo)
        components = list(nx.connected_components(reviewer_graph))
        
        for idx, comp in enumerate(components):
            if len(comp) > 3:  # Ring > 3 reviewers
                # Get associated products
                products = set()
                for reviewer in comp:
                    products.update(list(self.G.neighbors(reviewer)))
                    
                if len(products) > 2:  # > 2 products
                    # Check time span
                    comp_times = [t for r, p, t in self.review_timestamps if r in comp]
                    if comp_times:
                        time_span = max(comp_times) - min(comp_times)
                        if time_span < timedelta(hours=6):
                            clusters.append({
                                "cluster_id": f"RING_{idx}",
                                "reviewer_ids": list(comp),
                                "product_ids": list(products),
                                "confidence": 0.85 + min(0.1, len(comp)*0.01),
                                "signal_type": "rapid_bipartite_cluster"
                            })
                            
        return clusters
    
    def get_reviewer_ring_score(self, reviewer_id: str) -> float:
        clusters = self.detect_clusters()
        for c in clusters:
            if reviewer_id in c["reviewer_ids"]:
                return c["confidence"]
        return 0.0
    
    def seed_demo_graph(self) -> None:
        now = datetime.utcnow()
        # Normal behavior
        self.add_review_event("user1", "prodA", "192.168.1.1", now - timedelta(days=1))
        self.add_review_event("user2", "prodB", "10.0.0.1", now - timedelta(days=2))
        
        # Ring cluster 1
        for i in range(5):
            self.add_review_event(f"ring_user_{i}", "prodX", f"172.16.0.{i}", now - timedelta(minutes=i))
            self.add_review_event(f"ring_user_{i}", "prodY", f"172.16.0.{i}", now - timedelta(minutes=i+10))
            self.add_review_event(f"ring_user_{i}", "prodZ", f"172.16.0.{i}", now - timedelta(minutes=i+20))
            
        logger.info("Seeded demo graph", nodes=self.G.number_of_nodes(), edges=self.G.number_of_edges())
