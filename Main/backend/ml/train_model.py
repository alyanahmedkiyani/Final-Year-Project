import os
import tensorflow as tf
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
from tensorflow.keras.models import Model
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.applications import ResNet50
from tensorflow.keras.applications.resnet import preprocess_input
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report
from preprocessing import get_data_generators

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..'))
CSV_PATH = os.path.join(PROJECT_ROOT, "soil_dataset", "som_ground_truth.csv")
BASE_DIR = os.path.join(PROJECT_ROOT, "soil_dataset")
MODELS_DIR = os.path.join(PROJECT_ROOT, "backend", "models")
RESULTS_CSV = os.path.join(MODELS_DIR, "final_model_metrics.csv")
BATCH_SIZE = 16
EPOCHS_PHASE1 = 15 # Maximum epochs for Phase 1
EPOCHS_PHASE2 = 15 # Maximum epochs for Phase 2

# Ensure directories exist
if not os.path.exists(MODELS_DIR):
    os.makedirs(MODELS_DIR)

def build_model(input_shape=(224, 224, 3), num_classes=3):
    print("Initializing ResNet50 with pre-trained ImageNet weights...")
    base_model = ResNet50(weights='imagenet', include_top=False, input_shape=input_shape)

    # Freeze base model layers initially
    base_model.trainable = False
    
    # Add custom classification layers
    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = Dense(512, activation='relu')(x)
    x = Dropout(0.3)(x)
    x = Dense(256, activation='relu')(x)
    output = Dense(num_classes, activation='softmax')(x)
    
    model = Model(inputs=base_model.input, outputs=output)
    
    model.compile(
        optimizer=Adam(learning_rate=0.0001),
        loss='categorical_crossentropy', 
        metrics=['accuracy']
    )
    return model, base_model

def plot_history(history, model_name, phase="Phase1"):
    plt.figure(figsize=(12, 4))
    
    plt.subplot(1, 2, 1)
    plt.plot(history.history['accuracy'])
    plt.plot(history.history['val_accuracy'])
    plt.title(f'{model_name} {phase} Accuracy')
    plt.ylabel('Accuracy')
    plt.xlabel('Epoch')
    plt.legend(['Train', 'Val'], loc='lower right')
    
    plt.subplot(1, 2, 2)
    plt.plot(history.history['loss'])
    plt.plot(history.history['val_loss'])
    plt.title(f'{model_name} {phase} Loss')
    plt.ylabel('Loss')
    plt.xlabel('Epoch')
    plt.legend(['Train', 'Val'], loc='upper right')
    
    plt.savefig(os.path.join(MODELS_DIR, f"{model_name}_{phase}_history.png"))
    plt.close()

def evaluate_and_plot(model, val_gen, model_name, class_indices):
    print(f"Evaluating {model_name} on validation set...")
    val_gen.reset()
    
    predictions = model.predict(val_gen, steps=len(val_gen), verbose=1)
    y_pred = np.argmax(predictions, axis=1)
    y_true = val_gen.classes
    
    class_names = list(class_indices.keys())
    
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, average='weighted', zero_division=0)
    rec = recall_score(y_true, y_pred, average='weighted', zero_division=0)
    f1 = f1_score(y_true, y_pred, average='weighted', zero_division=0)
    
    # Confusion Matrix
    cm = confusion_matrix(y_true, y_pred)
    
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=class_names, yticklabels=class_names)
    plt.title(f'Confusion Matrix - {model_name}')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.savefig(os.path.join(MODELS_DIR, f"{model_name}_confusion_matrix.png"))
    plt.close()
    
    # Classification Report
    report = classification_report(y_true, y_pred, target_names=class_names, zero_division=0)
    with open(os.path.join(MODELS_DIR, f"{model_name}_classification_report.txt"), "w") as f:
        f.write(report)
        
    return acc, prec, rec, f1

def train_final_model():
    model_name = 'ResNet50_Final'
    print(f"\n{'='*50}\nStarting final training pipeline for {model_name}\n{'='*50}")
    
    train_gen, val_gen = get_data_generators(
        CSV_PATH, 
        os.path.dirname(CSV_PATH), 
        batch_size=BATCH_SIZE,
        preprocessing_function=preprocess_input
    )
    
    class_indices = train_gen.class_indices
    num_classes = len(class_indices)
    
    print(f"\n[DEBUG] Class Indices: {class_indices}")
    
    # 1. Build Model
    model, base_model = build_model(num_classes=num_classes)
    
    # Callbacks for Phase 1
    early_stop_1 = EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)
    checkpoint_1 = ModelCheckpoint(
        filepath=os.path.join(MODELS_DIR, f"{model_name}_phase1_best.keras"),
        monitor='val_loss',
        save_best_only=True
    )
    
    # 2. Phase 1: Train Head
    print("\n--- PHASE 1: Training Classification Head ---")
    history1 = model.fit(
        train_gen,
        validation_data=val_gen,
        epochs=EPOCHS_PHASE1,
        callbacks=[early_stop_1, checkpoint_1],
        verbose=1
    )
    
    # Explicitly load best weights from Phase 1 checkpoint in case EarlyStopping wasn't triggered
    if os.path.exists(checkpoint_1.filepath):
        print(f"Loading best Phase 1 weights from {checkpoint_1.filepath}...")
        model.load_weights(checkpoint_1.filepath)
        
    plot_history(history1, model_name, phase="Phase1")
    
    # 3. Phase 2: Fine-Tuning
    print("\n--- PHASE 2: Fine-Tuning ResNet50 Base ---")
    # Unfreeze the last convolutional block (conv5_block...)
    base_model.trainable = True
    for layer in base_model.layers:
        if not layer.name.startswith('conv5_'):
            layer.trainable = False
            
    # Recompile with very low learning rate
    model.compile(
        optimizer=Adam(learning_rate=1e-5),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    
    early_stop_2 = EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)
    checkpoint_2 = ModelCheckpoint(
        filepath=os.path.join(MODELS_DIR, f"{model_name}.keras"),
        monitor='val_loss',
        save_best_only=True
    )
    
    history2 = model.fit(
        train_gen,
        validation_data=val_gen,
        epochs=EPOCHS_PHASE2,
        callbacks=[early_stop_2, checkpoint_2],
        verbose=1
    )
    
    final_model_path = os.path.join(MODELS_DIR, f"{model_name}.keras")
    
    # 4. Load the BEST model saved by ModelCheckpoint for final evaluation
    if os.path.exists(final_model_path):
        print(f"Loading best Phase 2 weights from {final_model_path} for evaluation...")
        model.load_weights(final_model_path)
    
    plot_history(history2, model_name, phase="Phase2")
    
    print(f"\nFinal Optimized Model is saved at {final_model_path}")
    
    # 5. Evaluate
    acc, prec, rec, f1 = evaluate_and_plot(model, val_gen, model_name, class_indices)
    
    results = [{
        'Model': model_name,
        'Accuracy': acc,
        'Precision': prec,
        'Recall': rec,
        'F1 Score': f1
    }]
    
    df_results = pd.DataFrame(results)
    df_results.to_csv(RESULTS_CSV, index=False)
    print(f"\nTraining Complete! Final evaluation results saved to {RESULTS_CSV}")
    print(df_results)

if __name__ == "__main__":
    train_final_model()
