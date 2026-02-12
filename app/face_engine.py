import cv2
import numpy as np
import insightface
from insightface.app import FaceAnalysis
import threading
import pickle
from app.config import Config
from app.db import get_db_connection, init_db

class FaceEngine:
    def __init__(self):
        # Initialize DB ensures tables exist
        init_db()

        # Initialize InsightFace
        # providers=['CPUExecutionProvider'] forces generic CPU usage.
        # 'buffalo_l' is more accurate but heavier. 'buffalo_sc' is lighter.
        # User requested HIGH accuracy, so we try buffalo_l first.
        # We might need to handle the download of models if not present, 
        # but insightface does this automatically usually.
        self.app = FaceAnalysis(name='buffalo_l', providers=['CPUExecutionProvider'])
        # det_thresh is detection threshold
        self.app.prepare(ctx_id=0, det_size=(640, 640), det_thresh=Config.DET_THRESH)
        
        self.known_embeddings = [] # List of (user_id, embedding_array)
        self.lock = threading.Lock()
        self.reload_embeddings()

    def reload_embeddings(self):
        """Load embeddings from DB into memory for fast matching."""
        with self.lock:
            conn = get_db_connection()
            c = conn.cursor()
            c.execute('SELECT user_id, embedding FROM embeddings')
            rows = c.fetchall()
            self.known_embeddings = []
            for row in rows:
                user_id = row['user_id']
                emb_blob = row['embedding']
                emb_arr = pickle.loads(emb_blob)
                self.known_embeddings.append((user_id, emb_arr))
            conn.close()
            print(f"Loaded {len(self.known_embeddings)} embeddings.")

    def add_embedding(self, user_id, embedding):
        """Save embedding to DB and memory."""
        emb_blob = pickle.dumps(embedding)
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('INSERT INTO embeddings (user_id, embedding) VALUES (?, ?)', (user_id, emb_blob))
        conn.commit()
        conn.close()
        
        with self.lock:
            self.known_embeddings.append((user_id, embedding))

    def process_frame(self, frame):
        """
        Detect faces and return list of dicts:
        [{'bbox': [x1, y1, x2, y2], 'kps': [...], 'embedding': [...], 'user_id': ID/None, 'score': ...}]
        """
        if frame is None:
            return []

        # Resize for faster inference if needed, but FaceAnalysis handles det_size.
        # However, passing a smaller image to 'get' can be faster.
        # For buffalo_l on CPU, a full HD frame is slow.
        # Let's rely on InsightFace's internal resizing via det_size=(640,640) set in prepare.
        
        try:
            faces = self.app.get(frame)
        except Exception as e:
            print(f"FaceEngine Error: {e}")
            return []

        results = []
        for face in faces:
            # face.embedding is 512d or similar
            # face.bbox is [x1, y1, x2, y2]
            # face.det_score
            
            emb = face.embedding
            # Normalize embedding just in case (ArcFace usually are normalized, but good practice)
            # InsightFace output is already normalized typically.
            
            best_id = None
            best_score = -1.0
            
            # Compare with known
            with self.lock:
                for uid, k_emb in self.known_embeddings:
                    # Cosine similarity
                    sim = np.dot(emb, k_emb) / (np.linalg.norm(emb) * np.linalg.norm(k_emb))
                    if sim > best_score:
                        best_score = sim
                        best_id = uid

            final_id = None
            if best_score > Config.SIM_THRESHOLD:
                final_id = best_id
            
            results.append({
                'bbox': face.bbox.astype(int).tolist(),
                'kps': face.kps.astype(int).tolist(),
                'embedding': emb,
                'user_id': final_id,
                'similarity': float(best_score)
            })
            
        return results

face_engine = FaceEngine()
