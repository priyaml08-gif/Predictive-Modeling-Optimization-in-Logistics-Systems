# 🚚 Predictive Modeling and Optimization in Logistics Systems

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.0+-orange.svg)](https://scikit-learn.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A end-to-end machine learning and operations research framework designed to forecast last-mile delivery times, evaluate multi-model predictive precision, and optimize vehicle dispatch buffer times using Linear Programming.

---

## 📌 Project Overview & Key Objectives

In modern last-mile supply chain management, delivery time variance degrades customer satisfaction, triggers contractual SLA penalties ($2.50/min), and incurs vehicle idling buffer costs ($0.50/min). 

This repository provides:
1. **Synthetic Data Pipeline**: A dataset of $N=5,000$ delivery records modeling non-linear interactions across spatial distance, urban traffic congestion, weather severity, parcel weight, vehicle capacity, and driver experience.
2. **Multi-Model Predictive Benchmarking**: Comparative analysis of Ridge Regression (Baseline), Decision Trees, Random Forests, and Gradient Boosting Regressors evaluated with 5-Fold Cross-Validation.
3. **Hyperparameter Optimization**: `GridSearchCV` tuning of Gradient Boosting parameters, achieving **$R^2 = 0.9891$** and **$RMSE = 10.41$ minutes**.
4. **Predictive Dispatch Optimization Engine**: A mathematical Linear Programming (LP) formulation for Dynamic Buffer Allocation, achieving a **74.52% reduction in total operational delivery costs** and a **69.39% drop in late delivery SLA breaches**.
5. **Comprehensive Technical Report**: Generated Word report deliverable (`Week_4_Logistics_Predictive_Modeling_and_Optimization.docx`).

---

## 📊 Empirical Model Benchmark Results

| Model Candidate | Test RMSE (min) | Test MAE (min) | Test MAPE (%) | Test $R^2$ Score | 5-Fold CV $R^2$ (Mean ± Std) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Ridge Regression (Baseline)** | 34.285 | 23.890 | 20.59% | 0.8822 | $0.8892 \pm 0.0084$ |
| **Decision Tree** | 33.739 | 24.975 | 15.84% | 0.8859 | $0.8775 \pm 0.0097$ |
| **Random Forest** | 22.510 | 16.484 | 10.43% | 0.9492 | $0.9496 \pm 0.0051$ |
| **Gradient Boosting (Default)** | 11.089 | 7.968 | 5.38% | 0.9877 | $0.9845 \pm 0.0017$ |
| 🏆 **Gradient Boosting (Tuned)** | **10.410** | **7.600** | **5.42%** | **0.9891** | **Optimal Model** |

---

## ⚡ Operational Optimization Impact

| Operational Strategy | Total Operational Cost ($) | Late Deliveries (Count / %) | Financial Delta |
| :--- | :---: | :---: | :---: |
| **Static Baseline (Fixed 15m Buffer)** | $\$24,508.65$ | 98 / 100 ($98\%$) | Baseline Reference |
| **Predictive Dynamic Buffer Allocation** | **$\$6,244.11$** | **30 / 100 ($30\%$)** | **74.52% Cost Reduction** |

---

## 📈 Visualizations & Figures

### 1. Model Error & Fit Quality Comparison
![Model Performance Comparison](charts/model_performance_comparison.png)

### 2. Delay Driver Feature Importances
![Feature Importance Ranking](charts/feature_importance_ranking.png)

### 3. Actual vs. Predicted Delivery Times
![Actual vs Predicted](charts/actual_vs_predicted.png)

### 4. Residual Error Distribution
![Residual Error Distribution](charts/residual_distribution.png)

### 5. Optimization Cost & SLA Impact
![Optimization Impact](charts/optimization_impact.png)

---

## 🛠️ Repository Structure

```
.
├── Week_4_Logistics_Predictive_Modeling_and_Optimization.docx  # Full Technical Report Deliverable
├── logistics_modeling.py                                       # Core ML modeling, CV & LP Optimization Script
├── generate_docx_report.py                                     # Python-docx Report Generation Script
├── logistics_delivery_data.csv                                 # Generated Synthetic Dataset (5,000 rows)
├── report_data.json                                            # Exported Model Metrics & Parameters
├── charts/                                                     # Output High-Resolution PNG Figures
│   ├── model_performance_comparison.png
│   ├── feature_importance_ranking.png
│   ├── actual_vs_predicted.png
│   ├── residual_distribution.png
│   └── optimization_impact.png
├── README.md                                                   # Project Overview
└── .gitignore                                                  # Git Exclusions
```

---

## 🚀 How to Run Locally

### Prerequisites
Install Python 3.8+ and required libraries:
```bash
pip install numpy pandas scikit-learn scipy matplotlib seaborn python-docx
```

### Execution Steps
1. **Run Predictive Modeling & Optimization Pipeline**:
   ```bash
   python logistics_modeling.py
   ```
   *Generates `logistics_delivery_data.csv`, `report_data.json`, and PNG charts in `charts/`.*

2. **Generate Technical Word Document Report**:
   ```bash
   python generate_docx_report.py
   ```
   *Generates `Week_4_Logistics_Predictive_Modeling_and_Optimization.docx`.*

---

## 📜 License
This project is licensed under the MIT License.
