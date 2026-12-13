# Three-Phase Fault Classification Using KNN

An Artificial Intelligence course project that implements the **K-Nearest Neighbors (KNN)** algorithm to classify electrical faults in a three-phase power system using current and voltage measurements.

The system identifies different fault conditions based on electrical parameters from three phases (A, B, and C), including phase-to-ground and phase-to-phase faults.

## Overview

Electrical faults in three-phase power systems can cause abnormal current and voltage conditions that affect system reliability and safety.

This project applies supervised machine learning, specifically the K-Nearest Neighbors (KNN) algorithm, to identify and classify fault types based on measured electrical parameters.

The classification process uses current and voltage measurements as input features and fault categories as target labels.

## Fault Classification

The system supports the following fault categories:

| Fault Type | Description |
|---|---|
| No Fault | Normal operating condition |
| LG | Single Line-to-Ground Fault |
| LL | Line-to-Line Fault |
| LLG | Double Line-to-Ground Fault |
| LLL | Three-Phase Fault |
| LLLG | Three-Phase-to-Ground Fault |

The classification also distinguishes the affected phases (A, B, and C).

## Dataset

The dataset is stored in `Data/classData.csv`.

It contains electrical measurements and fault labels used to train and evaluate the classification model.

### Input Features

| Feature | Description |
|---|---|
| Ia | Phase A current |
| Ib | Phase B current |
| Ic | Phase C current |
| Va | Phase A voltage |
| Vb | Phase B voltage |
| Vc | Phase C voltage |

### Target Labels

The target classification is generated from four binary columns:

- `G`: Ground fault indicator
- `C`: Phase C fault indicator
- `B`: Phase B fault indicator
- `A`: Phase A fault indicator

These four binary values are combined to identify the corresponding fault category.

## Methodology

The project uses the following machine learning workflow:

1. **Data Loading** – Load electrical measurements from the CSV dataset.
2. **Target Generation** – Convert binary fault indicators into fault categories.
3. **Data Splitting** – Divide the dataset into training and testing sets using stratified sampling.
4. **Data Augmentation** – Apply phase rotation to generate additional samples for asymmetric fault conditions.
5. **Feature Engineering** – Extract electrical features from current and voltage measurements.
6. **Feature Scaling** – Apply StandardScaler to normalize feature values.
7. **Model Training** – Train a KNN classifier using GridSearchCV for hyperparameter optimization.
8. **Model Evaluation** – Evaluate performance using Accuracy, Macro F1-Score, Classification Report, and Confusion Matrix.

## Project Structure

```text
Three-Phase-Fault-Classification/
│
├── Data/
│   └── classData.csv
│
├── model/
│   ├── augment.py
│   ├── check_generalization.py
│   ├── compare_features.py
│   ├── config.py
│   ├── data_loader.py
│   ├── evaluate.py
│   ├── features.py
│   ├── logger.py
│   ├── main.py
│   ├── train_knn.py
│   └── requirements.txt
│
├── predict.py
└── README.md
```

## Installation

Clone this repository:

```bash
git clone https://github.com/nugrahsdhka/Three-Phase-Fault-Classification.git
```

Navigate to the project directory:

```bash
cd Three-Phase-Fault-Classification
```

Install the required dependencies:

```bash
pip install -r model/requirements.txt
```

## Usage

### 1. Train the Model

Run the following command from the project root directory:

```bash
python model/main.py
```

The training process includes data preprocessing, feature engineering, hyperparameter tuning, and model evaluation.

### 2. Run Fault Prediction

After training the model, run:

```bash
python predict.py
```

Enter the electrical measurements when prompted:

- Ia
- Ib
- Ic
- Va
- Vb
- Vc

The system will display the predicted fault category and the distribution of votes from the nearest neighbors.

To exit, enter `q`.

## Model Configuration

Model configuration can be adjusted in `model/config.py`, including:

- Feature selection (`raw`, `residual`, or `extended`)
- Data augmentation
- Training and testing ratio
- Cross-validation folds
- KNN hyperparameter search space
- Random state

## Evaluation Metrics

The model is evaluated using:

- Accuracy
- Macro F1-Score
- Precision
- Recall
- Confusion Matrix

Training and evaluation results are automatically saved in timestamped folders inside the `output/` directory.

## Technologies

- Python
- Pandas
- NumPy
- Scikit-learn
- Matplotlib
- Joblib

## Academic Project

Developed as part of the Artificial Intelligence course project.
