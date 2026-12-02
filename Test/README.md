# SoilSOM: AI-Based Soil Organic Matter Estimator

SoilSOM is a deep-learning-powered web application designed to estimate Soil Organic Matter (SOM %) from smartphone images. It utilizes a ResNet50 architecture to provide rapid, affordable soil health assessments for farmers and researchers.

## 🚀 Presentation Features (40% Milestone)
- **Premium Dashboard**: Professional glassmorphism UI for image uploads and real-time analysis.
- **ResNet50 AI Engine**: A real Convolutional Neural Network (CNN) trained for regression.
- **Soil Validator**: Built-in safety check to ensure only soil images are processed.
- **Instant Recommendations**: Data-driven advice based on SOM levels (<1% Critical, etc.).

---

## 📂 Project Structure
- `frontend/`: User Interface (HTML, CSS, JS).
- `backend/`: FastAPI server and ResNet50 inference logic.
- `backend/ml/`: Training and preprocessing scripts.
- `soil_dataset/`: Image dataset and ground truth labels.

---

## 🛠️ Step-by-Step Installation & Usage

### 1. Prerequisites
- **Python 3.10** (Recommended for TensorFlow stability).
- `pip` (Python package manager).

### 2. Setup Library Dependencies
Open your terminal in the project root and run:
```powershell
pip install -r backend/requirements.txt
```

### 3. Dataset Acquisition
The project includes a dataset of 1,100+ images.
- **Download Link**: [Soil Classification Dataset (GitHub)](https://github.com/Phantom-fs/Soil-Classification-Dataset)
- Folders: `Alluvial_Soil`, `Arid_Soil`, `Black_Soil`, etc.

### 4. Prepare Logic (Generate Labels)
To create the ground-truth linkage between images and SOM %, run:
```powershell
python soil_dataset/generate_labels.py
```
*This creates `som_ground_truth.csv`.*

### 5. Training the AI Brain (ResNet50)
To train the model from scratch (already completed, but can be re-run):
```powershell
cd backend/ml
python train_model.py
```
*This saves the model to `backend/models/som_model.h5`.*

### 6. Run the Application
1. **Start Backend**:
   ```powershell
   cd backend
   python main.py
   ```
2. **Open Frontend**:
   Double-click `frontend/index.html` to open the interactive dashboard.

---

## 🔐 User Authentication (Signup & Login)
To make the project presentation-ready, a secure user management system has been added to the **Vanilla** version.
- **Database**: `backend/soil_users.db` (SQLite).
- **Security**: Direct password hashing with `bcrypt` (RFC 2307) and JWT (JSON Web Tokens).
- **Validation**: Stricter email domain validation (e.g., prevents truncated domains like `@g.com`).

**How to use:**
1. Open `frontend/auth.html` (automatically redirects from `index.html` if not logged in).
2. Click **Sign Up** to create an account.
3. **Login** to access the AI analysis dashboard.

---

## ⚠️ Troubleshooting & Common Errors

If you face errors while running `python main.py`, follow these solutions:

| Error Message | Solution |
| :--- | :--- |
| `ModuleNotFoundError: No module named 'sqlalchemy'` | Run `pip install sqlalchemy` |
| `ImportError: cannot import name 'create_all'` | This was an internal typo, I have fixed it in `db_models.py`. |
| `ImportError: email-validator is not installed` | Run `pip install email-validator` |
| `ValueError: password cannot be longer than 72 bytes` | Fixed by switching `passlib` to direct `bcrypt` hashing in `auth_utils.py`. |
| `AttributeError: module 'bcrypt' has no attribute '__about__'` | Fixed by installing `pip install "bcrypt==4.0.1"`. |

**Quick Fix for all dependencies:**
```powershell
pip install fastapi uvicorn opencv-python numpy pillow tensorflow pandas scikit-learn matplotlib sqlalchemy "bcrypt==4.0.1" python-jose[cryptography] python-multipart email-validator
```

---

## ⚛️ Parallel React Version
A modern version of this project is available in `frontend-react/`. 
- **Setup**: Requires **Node.js** and **npm install**.
- **Features**: Same AI engine but uses **React Hooks**, **Vite**, and **Framer-Motion** for premium animations.
- See `frontend-react/README_REACT.md` for full instructions.

---

## 🧠 AI Methodology
1. **Model**: ResNet50 (Transfer Learning from ImageNet).
2. **Preprocessing**: Images resized to 224x224, normalized to [0,1], and augmented with rotations/flips.
3. **Regression**: The final layer is a single linear neuron predicting the continuous SOM percentage.
4. **Validation**: OpenCV color/texture analysis prevents non-soil images from being processed.Stricter backend validation ensures only authenticated users with valid emails can perform analysis.

---

## 📝 Authors
-Alyan & Numair 
