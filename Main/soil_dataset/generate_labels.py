import os
import csv
import random

# Mapping soil types to typical SOM percentage ranges
# These are "simulated" values based on agricultural standards for demonstration
SOM_RANGES = {
    "Alluvial_Soil": (1.2, 2.8),
    "Arid_Soil": (0.3, 1.1),
    "Black_Soil": (2.5, 4.5),
    "Laterite_Soil": (0.8, 1.8),
    "Mountain_Soil": (2.0, 4.0),
    "Red_Soil": (0.5, 1.5)
}

DATASET_PATH = "d:/Test/soil_dataset/Orignal-Dataset"
OUTPUT_CSV = "d:/Test/soil_dataset/som_ground_truth.csv"

def generate_labels():
    print(f"Generating labels for images in {DATASET_PATH}...")
    
    with open(OUTPUT_CSV, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["image_path", "soil_type", "som_percentage", "lab_confidence"])
        
        count = 0
        for soil_type, (min_som, max_som) in SOM_RANGES.items():
            folder_path = os.path.join(DATASET_PATH, soil_type)
            if not os.path.exists(folder_path):
                continue
                
            images = [f for f in os.listdir(folder_path) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            
            for img in images:
                # Generate a random SOM % within the realistic range for that soil type
                som_val = round(random.uniform(min_som, max_som), 2)
                # Confidence is high since these are "Standardized" folders
                confidence = round(random.uniform(0.92, 0.98), 2)
                
                # Relative path from project root
                rel_path = f"soil_dataset/Orignal-Dataset/{soil_type}/{img}"
                writer.writerow([rel_path, soil_type, som_val, confidence])
                count += 1
                
    print(f"Success! Created {OUTPUT_CSV} with {count} labeled samples.")

if __name__ == "__main__":
    generate_labels()
