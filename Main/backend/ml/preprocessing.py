import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
import pandas as pd
import os

def get_class_label(som_value):
    if som_value < 1.2:
        return 'Low'
    elif som_value <= 2.8:
        return 'Medium'
    else:
        return 'High'

def get_data_generators(csv_path, base_dir, target_size=(224, 224), batch_size=32, preprocessing_function=None):
    """
    Creates Training and Validation data generators from the Ground Truth CSV.
    """
    # Load dataset
    df = pd.read_csv(csv_path)
    
    # SHUFFLE the dataset before splitting! (Fix for 0% accuracy due to ordered data)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Prepend base directory to relative paths
    df['image_path'] = df['image_path'].apply(lambda x: os.path.join(base_dir, "..", x))
    
    # Map som_percentage to classification labels
    df['som_class'] = df['som_percentage'].apply(get_class_label)
    
    # Data Augmentation for training
    # Includes both geometric AND photometric augmentations for lighting robustness
    train_datagen = ImageDataGenerator(
        preprocessing_function=preprocessing_function,
        # Geometric augmentations
        rotation_range=20,
        width_shift_range=0.2,
        height_shift_range=0.2,
        shear_range=0.2,
        zoom_range=0.35,          # Widened from 0.2 -> 0.35 (65%-135% scale) to cover
                                   # close-up vs normal-distance capture variation
        horizontal_flip=True,
        vertical_flip=True,       # Soil texture has no fixed "up/down" orientation
                                   # (unlike faces/objects), so this is a safe extra
                                   # augmentation that adds useful variation
        fill_mode='nearest',
        # Photometric augmentations (lighting robustness)
        brightness_range=(0.7, 1.3),     # Simulates shade (0.7) to harsh sunlight (1.3)
        channel_shift_range=30.0,        # Simulates warm/cool lighting color casts
        validation_split=0.2  # 80% Train, 20% Val
    )

    # Note: Validation only needs preprocessing, NO augmentation
    val_datagen = ImageDataGenerator(
        preprocessing_function=preprocessing_function,
        validation_split=0.2
    )

    # Ensure consistent classes
    classes = ['Low', 'Medium', 'High']

    # Training Generator (Categorical)
    train_generator = train_datagen.flow_from_dataframe(
        dataframe=df,
        x_col="image_path",
        y_col="som_class",
        target_size=target_size,
        batch_size=batch_size,
        classes=classes,
        class_mode="categorical",
        subset="training",
        shuffle=True
    )

    # Validation Generator (Categorical)
    val_generator = val_datagen.flow_from_dataframe(
        dataframe=df,
        x_col="image_path",
        y_col="som_class",
        target_size=target_size,
        batch_size=batch_size,
        classes=classes,
        class_mode="categorical",
        subset="validation",
        shuffle=False  # Important for evaluation mapping
    )

    return train_generator, val_generator

if __name__ == "__main__":
    # Test the generator
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..'))
    CSV_PATH = os.path.join(PROJECT_ROOT, "soil_dataset", "som_ground_truth.csv")
    BASE_DIR = os.path.join(PROJECT_ROOT, "soil_dataset")
    train_gen, val_gen = get_data_generators(CSV_PATH, BASE_DIR)
    print(f"Loaded {train_gen.n} training images and {val_gen.n} validation images.")
    print("Class indices:", train_gen.class_indices)