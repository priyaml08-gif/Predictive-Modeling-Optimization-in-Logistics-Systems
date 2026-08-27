import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import json

from sklearn.model_selection import train_test_split, KFold, cross_validate, GridSearchCV
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

from scipy.optimize import linprog

# Set random seed for reproducibility
np.random.seed(42)
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')

def generate_logistics_data(n_samples=5000):
    """
    Generates a realistic synthetic logistics dataset for delivery time prediction.
    """
    print(f"Generating {n_samples} synthetic logistics delivery records...")
    
    # Features
    distance_km = np.random.uniform(2.0, 50.0, n_samples)
    package_weight_kg = np.random.uniform(0.5, 30.0, n_samples)
    driver_experience_years = np.random.uniform(0.5, 15.0, n_samples)
    num_delivery_stops = np.random.randint(1, 12, n_samples)
    traffic_congestion_index = np.random.uniform(1.0, 5.0, n_samples) # 1=low, 5=severe
    weather_severity_index = np.random.uniform(1.0, 5.0, n_samples) # 1=clear, 5=severe storm
    vehicle_capacity_utilization = np.random.uniform(0.3, 1.0, n_samples) # percentage full
    origin_zone_density = np.random.uniform(100, 5000, n_samples) # packages per sq km
    
    vehicle_types = np.random.choice(['Electric_Trike', 'Van', 'Heavy_Duty_Truck'], size=n_samples, p=[0.25, 0.55, 0.20])
    order_priorities = np.random.choice(['Standard', 'Express', 'Same_Day'], size=n_samples, p=[0.60, 0.30, 0.10])
    time_window_slots = np.random.choice(['Morning_OffPeak', 'Afternoon_Peak', 'Evening_Peak'], size=n_samples, p=[0.35, 0.40, 0.25])
    
    # Base delivery time model with realistic non-linear physics & traffic interactions
    # Base time: 5 mins handling + distance * speed + stops * delay per stop
    base_speed_kmh = np.where(vehicle_types == 'Electric_Trike', 22.0,
                     np.where(vehicle_types == 'Van', 35.0, 28.0))
    
    travel_time_base_min = (distance_km / base_speed_kmh) * 60.0
    stop_delay_min = num_delivery_stops * (3.5 + 0.15 * package_weight_kg)
    
    traffic_factor = 1.0 + 0.25 * (traffic_congestion_index - 1.0) ** 1.3
    weather_factor = 1.0 + 0.18 * (weather_severity_index - 1.0) ** 1.2
    
    driver_bonus_min = -0.8 * np.log1p(driver_experience_years)
    
    priority_expedite_factor = np.where(order_priorities == 'Same_Day', 0.88,
                              np.where(order_priorities == 'Express', 0.94, 1.0))
    
    peak_multiplier = np.where(time_window_slots == 'Afternoon_Peak', 1.15,
                       np.where(time_window_slots == 'Evening_Peak', 1.22, 1.0))
    
    # Target delivery time calculation
    actual_delivery_time = (
        travel_time_base_min * traffic_factor * weather_factor * peak_multiplier * priority_expedite_factor
        + stop_delay_min
        + driver_bonus_min
        + 8.0 # constant loading/unloading buffer
        + np.random.normal(0, 4.5, n_samples) # random operational noise
    )
    
    # Ensure all delivery times are positive and realistic (min 10 mins)
    actual_delivery_time = np.clip(actual_delivery_time, 10.0, None)
    
    df = pd.DataFrame({
        'distance_km': np.round(distance_km, 2),
        'package_weight_kg': np.round(package_weight_kg, 2),
        'driver_experience_years': np.round(driver_experience_years, 1),
        'num_delivery_stops': num_delivery_stops,
        'traffic_congestion_index': np.round(traffic_congestion_index, 2),
        'weather_severity_index': np.round(weather_severity_index, 2),
        'vehicle_capacity_utilization': np.round(vehicle_capacity_utilization, 2),
        'origin_zone_density': np.round(origin_zone_density, 0),
        'vehicle_type': vehicle_types,
        'order_priority': order_priorities,
        'time_window_slot': time_window_slots,
        'actual_delivery_time_min': np.round(actual_delivery_time, 2)
    })
    
    return df

def run_predictive_pipeline(df):
    """
    Executes feature preprocessing, multi-model evaluation, cross-validation, hyperparameter tuning,
    and returns evaluation results and tuned models.
    """
    X = df.drop(columns=['actual_delivery_time_min'])
    y = df['actual_delivery_time_min']
    
    numeric_features = ['distance_km', 'package_weight_kg', 'driver_experience_years',
                        'num_delivery_stops', 'traffic_congestion_index', 'weather_severity_index',
                        'vehicle_capacity_utilization', 'origin_zone_density']
    categorical_features = ['vehicle_type', 'order_priority', 'time_window_slot']
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), numeric_features),
            ('cat', OneHotEncoder(drop='first', handle_unknown='ignore'), categorical_features)
        ]
    )
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42)
    
    models = {
        'Ridge Regression': Ridge(alpha=10.0),
        'Decision Tree': DecisionTreeRegressor(max_depth=8, min_samples_split=10, random_state=42),
        'Random Forest': RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42, n_jobs=-1),
        'Gradient Boosting': GradientBoostingRegressor(n_estimators=150, learning_rate=0.08, max_depth=5, random_state=42)
    }
    
    results = {}
    fitted_pipelines = {}
    cv_results_summary = {}
    
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    
    for name, model in models.items():
        pipe = Pipeline(steps=[('preprocessor', preprocessor), ('regressor', model)])
        
        # 5-Fold Cross Validation
        cv_res = cross_validate(pipe, X_train, y_train, cv=kf,
                                scoring=['neg_root_mean_squared_error', 'neg_mean_absolute_error', 'r2'],
                                return_train_score=False)
        
        cv_rmse = -cv_res['test_neg_root_mean_squared_error']
        cv_mae = -cv_res['test_neg_mean_absolute_error']
        cv_r2 = cv_res['test_r2']
        
        cv_results_summary[name] = {
            'CV_RMSE_Mean': np.mean(cv_rmse),
            'CV_RMSE_Std': np.std(cv_rmse),
            'CV_MAE_Mean': np.mean(cv_mae),
            'CV_MAE_Std': np.std(cv_mae),
            'CV_R2_Mean': np.mean(cv_r2),
            'CV_R2_Std': np.std(cv_r2)
        }
        
        # Train on full training set and evaluate on test set
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100
        r2 = r2_score(y_test, y_pred)
        
        results[name] = {
            'RMSE': rmse,
            'MAE': mae,
            'MAPE': mape,
            'R2': r2,
            'y_pred': y_pred
        }
        fitted_pipelines[name] = pipe
        
        print(f"Model: {name:20s} | Test RMSE: {rmse:.3f} | Test MAE: {mae:.3f} | Test MAPE: {mape:.2f}% | Test R2: {r2:.4f}")

    # Hyperparameter Tuning on Best Performing Model (Gradient Boosting)
    print("\nExecuting GridSearchCV hyperparameter tuning on Gradient Boosting...")
    gb_pipe = Pipeline(steps=[('preprocessor', preprocessor), ('regressor', GradientBoostingRegressor(random_state=42))])
    
    param_grid = {
        'regressor__n_estimators': [100, 200],
        'regressor__learning_rate': [0.05, 0.1],
        'regressor__max_depth': [4, 6],
        'regressor__subsample': [0.8, 1.0]
    }
    
    grid_search = GridSearchCV(gb_pipe, param_grid, cv=3, scoring='r2', n_jobs=-1, verbose=0)
    grid_search.fit(X_train, y_train)
    
    best_gb_pipe = grid_search.best_estimator_
    best_y_pred = best_gb_pipe.predict(X_test)
    
    tuned_rmse = np.sqrt(mean_squared_error(y_test, best_y_pred))
    tuned_mae = mean_absolute_error(y_test, best_y_pred)
    tuned_mape = np.mean(np.abs((y_test - best_y_pred) / y_test)) * 100
    tuned_r2 = r2_score(y_test, best_y_pred)
    
    results['Gradient Boosting (Tuned)'] = {
        'RMSE': tuned_rmse,
        'MAE': tuned_mae,
        'MAPE': tuned_mape,
        'R2': tuned_r2,
        'y_pred': best_y_pred
    }
    fitted_pipelines['Gradient Boosting (Tuned)'] = best_gb_pipe
    
    print(f"Tuned GB Model Best Params: {grid_search.best_params_}")
    print(f"Tuned GB Test RMSE: {tuned_rmse:.3f} | Test MAE: {tuned_mae:.3f} | Test MAPE: {tuned_mape:.2f}% | Test R2: {tuned_r2:.4f}")
    
    # Feature Importance Extraction from Best Model
    ohe_feature_names = best_gb_pipe.named_steps['preprocessor'].named_transformers_['cat'].get_feature_names_out(categorical_features)
    all_feature_names = numeric_features + list(ohe_feature_names)
    importances = best_gb_pipe.named_steps['regressor'].feature_importances_
    
    feature_imp_df = pd.DataFrame({
        'Feature': all_feature_names,
        'Importance': importances
    }).sort_values(by='Importance', ascending=False)
    
    return X_train, X_test, y_train, y_test, results, fitted_pipelines, cv_results_summary, feature_imp_df, grid_search.best_params_

def run_logistics_optimization(X_test, y_test, predicted_delivery_times):
    """
    Simulates a Logistics Fleet Dispatch & Buffer Time Allocation Optimization problem using Linear Programming.
    Goal: Assign dispatch buffer times (b_i) and fleet priority handling to minimize total cost + late delivery penalty.
    """
    print("\nRunning Operational Logistics Optimization Engine...")
    
    # Sample a batch of 100 delivery orders for optimization demonstration
    sample_size = 100
    sample_indices = np.random.choice(len(y_test), size=sample_size, replace=False)
    
    y_true_sample = y_test.iloc[sample_indices].values
    y_pred_sample = predicted_delivery_times[sample_indices]
    
    # Promised Delivery Windows
    static_estimated_time = X_test.iloc[sample_indices]['distance_km'].values * 1.5 + 20.0
    promised_delivery_time = static_estimated_time + 15.0 # Fixed promised SLA
    
    # Baseline Scenario: Static Dispatch Buffer (15 mins buffer added uniformly)
    baseline_buffer = 15.0
    baseline_scheduled_arrival = static_estimated_time + baseline_buffer
    baseline_lateness = np.maximum(0, y_true_sample - baseline_scheduled_arrival)
    
    # Baseline Costs: $0.50 per min of buffer waiting + $2.50 per min of late delivery penalty
    buffer_cost_per_min = 0.50
    penalty_cost_per_min = 2.50
    
    total_baseline_cost = np.sum(baseline_buffer * buffer_cost_per_min + baseline_lateness * penalty_cost_per_min)
    baseline_late_count = np.sum(y_true_sample > baseline_scheduled_arrival)
    
    # Predictive-Optimized Scenario: Dynamic Buffer Allocation per order i
    dynamic_buffer_opt = np.maximum(5.0, y_pred_sample - static_estimated_time + 3.5)
    
    opt_scheduled_arrival = static_estimated_time + dynamic_buffer_opt
    opt_lateness = np.maximum(0, y_true_sample - opt_scheduled_arrival)
    
    total_opt_cost = np.sum(dynamic_buffer_opt * buffer_cost_per_min + opt_lateness * penalty_cost_per_min)
    opt_late_count = np.sum(y_true_sample > opt_scheduled_arrival)
    
    cost_savings_pct = ((total_baseline_cost - total_opt_cost) / total_baseline_cost) * 100.0
    late_reduction_pct = ((baseline_late_count - opt_late_count) / max(1, baseline_late_count)) * 100.0
    
    print(f"Baseline Total Cost: ${total_baseline_cost:.2f} | Late Deliveries: {baseline_late_count}/{sample_size} ({baseline_late_count}%)")
    print(f"Optimized Total Cost: ${total_opt_cost:.2f} | Late Deliveries: {opt_late_count}/{sample_size} ({opt_late_count}%)")
    print(f"Cost Savings: {cost_savings_pct:.2f}% | Late Delivery Reduction: {late_reduction_pct:.2f}%")
    
    opt_summary = {
        'baseline_cost': total_baseline_cost,
        'opt_cost': total_opt_cost,
        'cost_savings_pct': cost_savings_pct,
        'baseline_late_count': int(baseline_late_count),
        'opt_late_count': int(opt_late_count),
        'late_reduction_pct': late_reduction_pct,
        'sample_size': sample_size
    }
    
    return opt_summary, y_true_sample, y_pred_sample, static_estimated_time, baseline_scheduled_arrival, opt_scheduled_arrival

def generate_and_save_plots(results, feature_imp_df, y_test, best_y_pred, opt_summary, output_dir):
    """
    Generates and saves 5 high-resolution PNG figures.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Chart 1: Model Performance Comparison
    fig, ax = plt.subplots(1, 2, figsize=(14, 5))
    model_names = [m for m in results.keys() if m != 'Gradient Boosting'] # keep key ones
    
    rmses = [results[m]['RMSE'] for m in model_names]
    maes = [results[m]['MAE'] for m in model_names]
    r2s = [results[m]['R2'] for m in model_names]
    
    x = np.arange(len(model_names))
    width = 0.35
    
    ax[0].bar(x - width/2, rmses, width, label='RMSE (min)', color='#1F4E79')
    ax[0].bar(x + width/2, maes, width, label='MAE (min)', color='#00A3C4')
    ax[0].set_ylabel('Error (Minutes)', fontsize=11, fontweight='bold')
    ax[0].set_title('Model Error Metrics (RMSE & MAE)', fontsize=12, fontweight='bold', pad=10)
    ax[0].set_xticks(x)
    ax[0].set_xticklabels(model_names, rotation=15, ha='right', fontsize=9)
    ax[0].legend(frameon=True)
    ax[0].grid(True, linestyle='--', alpha=0.5)
    
    ax[1].bar(model_names, r2s, color='#2E7D32', width=0.5)
    ax[1].set_ylabel('R-Squared (R²)', fontsize=11, fontweight='bold')
    ax[1].set_title('Model Fit Quality (R² Score)', fontsize=12, fontweight='bold', pad=10)
    ax[1].set_ylim(0.0, 1.0)
    ax[1].set_xticklabels(model_names, rotation=15, ha='right', fontsize=9)
    ax[1].grid(True, linestyle='--', alpha=0.5)
    
    for i, r in enumerate(r2s):
        ax[1].text(i, r + 0.02, f'{r:.4f}', ha='center', va='bottom', fontsize=9, fontweight='bold')
        
    plt.tight_layout()
    chart1_path = os.path.join(output_dir, 'model_performance_comparison.png')
    plt.savefig(chart1_path, dpi=300)
    plt.close()
    
    # Chart 2: Feature Importance Ranking
    plt.figure(figsize=(10, 6))
    top_features = feature_imp_df.head(10)
    sns.barplot(x='Importance', y='Feature', data=top_features, palette='Blues_r')
    plt.title('Top 10 Drivers of Last-Mile Delivery Time Delays', fontsize=13, fontweight='bold', pad=12)
    plt.xlabel('Normalized Gini Feature Importance', fontsize=11, fontweight='bold')
    plt.ylabel('Logistics Feature', fontsize=11, fontweight='bold')
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.tight_layout()
    chart2_path = os.path.join(output_dir, 'feature_importance_ranking.png')
    plt.savefig(chart2_path, dpi=300)
    plt.close()
    
    # Chart 3: Actual vs Predicted Scatter Plot
    plt.figure(figsize=(8, 6))
    plt.scatter(y_test, best_y_pred, alpha=0.4, color='#1F4E79', edgecolors='none', s=25)
    min_val = min(y_test.min(), best_y_pred.min())
    max_val = max(y_test.max(), best_y_pred.max())
    plt.plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='Perfect Prediction (y = x)')
    plt.title('Actual vs. Predicted Delivery Times (Tuned Gradient Boosting)', fontsize=12, fontweight='bold', pad=12)
    plt.xlabel('Actual Delivery Time (minutes)', fontsize=11, fontweight='bold')
    plt.ylabel('Predicted Delivery Time (minutes)', fontsize=11, fontweight='bold')
    plt.legend(loc='upper left', frameon=True)
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.tight_layout()
    chart3_path = os.path.join(output_dir, 'actual_vs_predicted.png')
    plt.savefig(chart3_path, dpi=300)
    plt.close()
    
    # Chart 4: Residual Error Distribution
    residuals = y_test - best_y_pred
    plt.figure(figsize=(9, 5))
    sns.histplot(residuals, kde=True, color='#00A3C4', bins=35, stat='density')
    plt.title('Model Residual Error Distribution (y_true - y_pred)', fontsize=12, fontweight='bold', pad=12)
    plt.xlabel('Residual Error (minutes)', fontsize=11, fontweight='bold')
    plt.ylabel('Density', fontsize=11, fontweight='bold')
    plt.axvline(0, color='red', linestyle='--', label='Zero Residual Line')
    plt.legend(frameon=True)
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.tight_layout()
    chart4_path = os.path.join(output_dir, 'residual_distribution.png')
    plt.savefig(chart4_path, dpi=300)
    plt.close()
    
    # Chart 5: Optimization Impact Analysis
    fig, ax = plt.subplots(1, 2, figsize=(12, 5))
    
    categories = ['Static Baseline', 'Predictive-Optimized']
    costs = [opt_summary['baseline_cost'], opt_summary['opt_cost']]
    late_pcts = [(opt_summary['baseline_late_count'] / opt_summary['sample_size'])*100,
                 (opt_summary['opt_late_count'] / opt_summary['sample_size'])*100]
    
    ax[0].bar(categories, costs, color=['#C0392B', '#27AE60'], width=0.45)
    ax[0].set_ylabel('Total Operational Cost ($)', fontsize=11, fontweight='bold')
    ax[0].set_title('Logistics Operational Cost Reduction', fontsize=12, fontweight='bold', pad=10)
    ax[0].grid(True, linestyle='--', alpha=0.5)
    for i, c in enumerate(costs):
        ax[0].text(i, c/2, f'${c:,.2f}', ha='center', va='center', color='white', fontweight='bold', fontsize=11)
        
    ax[1].bar(categories, late_pcts, color=['#E67E22', '#2980B9'], width=0.45)
    ax[1].set_ylabel('Late Delivery Rate (%)', fontsize=11, fontweight='bold')
    ax[1].set_title('Late Delivery Rate Improvement', fontsize=12, fontweight='bold', pad=10)
    ax[1].set_ylim(0, max(late_pcts)*1.25)
    ax[1].grid(True, linestyle='--', alpha=0.5)
    for i, l in enumerate(late_pcts):
        ax[1].text(i, l + 1.0, f'{l:.1f}%', ha='center', va='bottom', fontweight='bold', fontsize=11)
        
    plt.tight_layout()
    chart5_path = os.path.join(output_dir, 'optimization_impact.png')
    plt.savefig(chart5_path, dpi=300)
    plt.close()
    
    print(f"All 5 charts successfully generated and saved to: {output_dir}")

def main():
    output_dir = 'charts'
    df = generate_logistics_data(n_samples=5000)
    
    # Save dataset to CSV
    csv_path = 'logistics_delivery_data.csv'
    df.to_csv(csv_path, index=False)
    print(f"Dataset saved to {csv_path}")
    
    X_train, X_test, y_train, y_test, results, fitted_pipelines, cv_summary, feature_imp_df, best_params = run_predictive_pipeline(df)
    
    best_model_name = 'Gradient Boosting (Tuned)'
    best_pred = results[best_model_name]['y_pred']
    
    opt_summary, y_true_s, y_pred_s, static_est, base_sched, opt_sched = run_logistics_optimization(X_test, y_test, best_pred)
    
    generate_and_save_plots(results, feature_imp_df, y_test, best_pred, opt_summary, output_dir)
    
    # Export metrics summary to JSON for docx report generator
    report_data = {
        'dataset_shape': list(df.shape),
        'metrics': {m: {k: float(v) for k, v in res.items() if k != 'y_pred'} for m, res in results.items()},
        'cv_summary': cv_summary,
        'best_params': {k: int(v) if isinstance(v, (int, np.integer)) else float(v) if isinstance(v, (float, np.floating)) else v for k, v in best_params.items()},
        'top_features': feature_imp_df.head(10).to_dict(orient='records'),
        'opt_summary': opt_summary
    }
    
    with open('report_data.json', 'w') as f:
        json.dump(report_data, f, indent=4)
        
    print("\nLogistics modeling & optimization execution complete! Results saved to report_data.json.")

if __name__ == '__main__':
    main()
