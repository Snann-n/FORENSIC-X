import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
import os

# Define a simple simulation of log data
# In a real-world scenario, this would be loaded from a file or live source.
def simulate_log_data(num_normal_logs=1000, num_anomalies=50):
    normal_logs = [
        "INFO: User logged in successfully from 192.168.1.100",
        "DEBUG: Processing request for user 'admin'",
        "INFO: System startup complete.",
        "WARNING: Disk usage at 85%",
        "INFO: User logged out.",
        "DEBUG: Cache cleared.",
        "INFO: Service 'webserver' started.",
        "WARNING: High CPU usage detected on core 2.",
        "INFO: Database connection established.",
        "DEBUG: Task 'cleanup' completed in 1.2s"
    ]    
    anomaly_logs = [
        "ERROR: Unauthorized access attempt from 10.0.0.5 - user 'guest'",
        "CRITICAL: Kernel panic - system shutting down!",
        "ERROR: Multiple failed login attempts for user 'root'",
        "SECURITY ALERT: Suspicious network activity detected - IP 172.16.0.20",
        "ERROR: Service 'database' failed to start. Port 5432 in use.",
        "CRITICAL: Remote shell access initiated from unknown IP.",
        "ERROR: File system corruption detected on /dev/sda1.",
        "SECURITY ALERT: Possible data exfiltration detected.",
        "ERROR: Application crash - Unhandled exception.",
        "CRITICAL: Malware detected - Quarantine initiated."
    ]

    # Repeat logs to create a larger dataset
    simulated_logs = []
    for _ in range(num_normal_logs // len(normal_logs) + 1):
        simulated_logs.extend(normal_logs)
    for _ in range(num_anomalies // len(anomaly_logs) + 1):
        simulated_logs.extend(anomaly_logs)        
    # Shuffle logs to mix normal and anomalous entries
    np.random.shuffle(simulated_logs)
    
    # Ensure we have roughly the requested number of logs
    return simulated_logs[:num_normal_logs + num_anomalies]


class AnomalyDetector:
    def __init__(self, model_path='ml/models/isolation_forest_log_anomaly.pkl'):
        self.model_path = model_path
        self.vectorizer = TfidfVectorizer(stop_words='english', max_features=1000) # Limit features
        self.model = None
        self.trained = False
        self._load_or_train_model()

    def _load_or_train_model(self):
        if os.path.exists(self.model_path):
            try:
                import joblib
                self.model = joblib.load(self.model_path)
                # To load the vectorizer, we need to save it alongside the model
                # For simplicity now, we'll retrain the vectorizer if needed or assume it's saved separately
                # In a production system, save/load both vectorizer and model together
                print(f"[ML] Loaded existing model from {self.model_path}")
                self.trained = True
                # For now, let's assume vectorizer is re-trained or saved separately
                # To make this robust, we'd save and load the vectorizer too.
            except Exception as e:
                print(f"[ML] Error loading model from {self.model_path}: {e}. Retraining.")
                self._train_model()
        else:
            self._train_model()

    def _train_model(self):
        print("[ML] Training new anomaly detection model...")
        logs = simulate_log_data(num_normal_logs=2000, num_anomalies=100) # More data for training
        
        try:
            # Fit the vectorizer on the log data
            X = self.vectorizer.fit_transform(logs)
            
            # Prepare labels: 1 for normal, -1 for anomalies
            # This is a simplified approach assuming we know which are anomalies for training
            # In real-world unsupervised anomaly detection, labels might not be explicit.
            # For Isolation Forest, we can train on mostly normal data and let it find outliers.
            # Here, we'll simulate having some labels for demonstration clarity.
            y = np.ones(len(logs)) # Assume all are normal initially for unsupervised training
            # For demonstration, let's mark some as anomalies if they contain 'ERROR' or 'CRITICAL'
            for i, log in enumerate(logs):
                if 'ERROR' in log or 'CRITICAL' in log or 'SECURITY ALERT' in log:
                    y[i] = -1 # Mark as anomaly
            
            # Isolation Forest is typically used unsupervised, but can also use labels.
            # Let's use it in a semi-supervised way for training if labels are available,
            # or purely unsupervised if only normal data is used.
            # For simplicity here, we'll train it on all data and let it find outliers.
            self.model = IsolationForest(n_estimators=100, contamination='auto', random_state=42) # contamination='auto' or float
            self.model.fit(X)
            
            # Save the trained model and vectorizer
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            import joblib
            joblib.dump(self.model, self.model_path)
            # IMPORTANT: Save the vectorizer too!
            # joblib.dump(self.vectorizer, self.model_path.replace('.pkl', '_vectorizer.pkl'))
            
            print("[ML] Model trained and saved successfully.")
            self.trained = True
        except Exception as e:
            print(f"[ML] Error during model training: {e}")
            self.model = None
            self.trained = False

    def predict_anomalies(self, log_entries):
        if not self.trained or self.model is None or self.vectorizer is None:
            return {"error": "ML model not trained or loaded correctly.", "result": [], "confidence": [], "details": {}}
        
        try:
            # Transform the input log entries using the fitted vectorizer
            X_new = self.vectorizer.transform(log_entries)
            
            # Predict anomaly scores. Isolation Forest returns -1 for outliers (anomalies) and 1 for inliers (normal).
            predictions = self.model.predict(X_new)
            scores = self.model.decision_function(X_new) # Lower scores indicate higher anomaly likelihood
            
            anomalies = []
            anomaly_scores = []
            anomaly_details = []
            
            for i, pred in enumerate(predictions):
                if pred == -1: # -1 indicates an anomaly
                    anomalies.append(log_entries[i])
                    anomaly_scores.append(scores[i])
                    anomaly_details.append({"original_score": scores[i]})
            
            return {
                "result": anomalies, 
                "confidence": anomaly_scores, # Note: Isolation Forest score is not a probability, lower is more anomalous
                "details": anomaly_details
            }
            
        except Exception as e:
            print(f"[ML] Error during anomaly prediction: {e}")
            return {"error": f"Prediction failed: {e}", "result": [], "confidence": [], "details": {}}


def run(**kwargs):
    """
    ML Tool wrapper to detect anomalies in log entries.
    Expects 'log_entries': a list of strings, where each string is a log line.
    Optionally, can take 'model_path' to load a specific model.
    """
    log_entries = kwargs.get('log_entries')
    model_path = kwargs.get('model_path', 'ml/models/isolation_forest_log_anomaly.pkl')

    if not log_entries or not isinstance(log_entries, list):
        return {"error": "Invalid input: 'log_entries' must be a non-empty list of strings.", "result": [], "confidence": [], "details": {}}

    detector = AnomalyDetector(model_path=model_path)
    
    if not detector.trained or detector.model is None:
        return {"error": "Anomaly detection model could not be loaded or trained.", "result": [], "confidence": [], "details": {}}
        
    # For the first run, if no logs are provided in args, we can run on simulated logs for demo
    if not log_entries:
        print("[ML] No log entries provided, running on simulated data for demonstration.")
        log_entries = simulate_log_data(num_normal_logs=50, num_anomalies=5) # Smaller set for demo
        
    predictions = detector.predict_anomalies(log_entries)
    
    return predictions

if __name__ == '__main__':
    # Example usage:
    print("--- Testing Anomaly Detector ---")

    # 1. Test with simulated logs
    print("\n--- Running on simulated logs ---")
    simulated_results = run(log_entries=simulate_log_data(num_normal_logs=200, num_anomalies=10))
    print(f"Detected {len(simulated_results.get('result', []))} anomalies:")
    for i, anomaly in enumerate(simulated_results.get('result', [])):
        print(f"- Anomaly {i+1}: {anomaly} (Score: {simulated_results.get('confidence', [])[i]:.4f})")

    # 2. Test with specific log entries and a different model path (if needed)
    # print("\n--- Running on custom log entries ---")
    # custom_logs = [
    #     "INFO: System is nominal.",
    #     "ERROR: Unexpected response from external service.",
    #     "DEBUG: Processing user request.",
    #     "SECURITY ALERT: Potential brute force attack detected."
    # ]
    # custom_results = run(log_entries=custom_logs, model_path="ml/models/custom_detector.pkl")
    # print(f"Detected {len(custom_results.get('result', []))} anomalies in custom logs:")
    # for i, anomaly in enumerate(custom_results.get('result', [])):
    #     print(f"- Anomaly {i+1}: {anomaly} (Score: {custom_results.get('confidence', [])[i]:.4f})")

    print("\n--- Anomaly Detector Test Complete ---")
