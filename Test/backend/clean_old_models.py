# backend/clean_old_models.py
import os
import glob

MODELS_DIR = os.path.join(os.path.dirname(__file__), "models")

# Files to keep
KEEP_FILES = {
    "ResNet50_Final.keras",
    "ResNet50_Final_Phase1_history.png",
    "ResNet50_Final_Phase2_history.png",
    "ResNet50_Final_confusion_matrix.png",
    "ResNet50_Final_classification_report.txt",
    "final_model_metrics.csv",
    "model_comparison_results.csv"
}

def clean_old_models():
    deleted_bytes = 0
    deleted_count = 0
    
    for filename in os.listdir(MODELS_DIR):
        filepath = os.path.join(MODELS_DIR, filename)
        if os.path.isfile(filepath) and filename not in KEEP_FILES:
            size = os.path.getsize(filepath)
            os.remove(filepath)
            deleted_bytes += size
            deleted_count += 1
            print(f"Deleted obsolete file: {filename} ({size / (1024*1024):.1f} MB)")
            
    print(f"\nCleanup complete. Removed {deleted_count} files, freed {deleted_bytes / (1024*1024):.1f} MB.")

if __name__ == "__main__":
    clean_old_models()
