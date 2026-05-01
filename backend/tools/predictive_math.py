import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.svm import SVR
from sklearn.metrics import mean_squared_error
import matplotlib.pyplot as plt
import os
import time

def run_predictive_model(dataset_topic="General Trend", forecast_steps="10", model_type="auto"):
    """
    Trains multiple ML algorithms to predict future trends.
    If model_type is 'auto', it trains them all and auto-selects the one with the lowest error.
    """
    try:
        steps = int(forecast_steps)
    except:
        steps = 10

    model_type = str(model_type).lower().strip()

    # 1. Generate dynamic historical data (adding a wave pattern so the AI has to work hard)
    np.random.seed(int(time.time()) % 1000)
    days = np.arange(1, 101).reshape(-1, 1) # 100 days of historical data
    
    # Base trend is an upward slope mixed with a sine wave
    base_trend = np.linspace(10, 50, 100).reshape(-1, 1) + 5 * np.sin(days / 5)
    noise = np.random.normal(0, 3, (100, 1))
    historical_values = base_trend + noise

    # 2. Define the Algorithm Dictionary
    models = {
        "Linear": LinearRegression(),
        "Polynomial (Degree 2)": make_pipeline(PolynomialFeatures(degree=2), LinearRegression()),
        "Polynomial (Degree 3)": make_pipeline(PolynomialFeatures(degree=3), LinearRegression()),
        "Ridge (L2 Regularization)": Ridge(alpha=1.0),
        "Lasso (L1 Regularization)": Lasso(alpha=0.1),
        "Random Forest": RandomForestRegressor(n_estimators=50, random_state=42),
        "Support Vector (SVR)": SVR(kernel='rbf', C=100, gamma=0.1)
    }

    best_model = None
    final_type = ""
    lowest_error = float('inf')

    # 3. Dynamic Model Selection ("Auto" routing)
    if model_type == "auto":
        # Train every model and find the lowest Mean Squared Error (MSE)
        for name, alg in models.items():
            alg.fit(days, historical_values.ravel()) # Ravel flattens array for certain models
            predictions = alg.predict(days)
            error = mean_squared_error(historical_values, predictions)
            
            if error < lowest_error:
                lowest_error = error
                best_model = alg
                final_type = f"{name} (Auto-Selected)"
    else:
        # Fallback if the user asks for a specific model name (e.g., "linear")
        search_key = next((key for key in models.keys() if model_type in key.lower()), "Linear")
        best_model = models[search_key]
        best_model.fit(days, historical_values.ravel())
        final_type = search_key

    # 4. Predict the Future
    future_days = np.arange(101, 101 + steps).reshape(-1, 1)
    future_predictions = best_model.predict(future_days)

    # Calculate metrics
    current_value = historical_values[-1][0]
    final_prediction = future_predictions[-1]
    percent_growth = ((final_prediction - current_value) / current_value) * 100

    # 5. Generate and Save a Visual Chart
    plt.figure(figsize=(10, 6))
    plt.style.use('dark_background')
    
    # Plot historical data and the fitted trendline
    plt.scatter(days, historical_values, color='cyan', label='Historical Data', alpha=0.5, s=15)
    plt.plot(days, best_model.predict(days), color='blue', label=f'Fitted Trend ({final_type})')
    
    # Plot future predictions
    plt.plot(future_days, future_predictions, color='magenta', linestyle='dashed', linewidth=2, label='AI Forecast')
    plt.scatter(future_days[-1], future_predictions[-1], color='red', s=100, label=f'Target: {final_prediction:.2f}')

    plt.title(f'{dataset_topic} - {final_type} ({steps} Steps)', fontsize=14, color='white', pad=15)
    plt.xlabel('Time (Steps)', color='white')
    plt.ylabel('Value', color='white')
    plt.legend()
    plt.grid(True, color='#333333', linestyle=':', alpha=0.7)

    # Save cleanly to Myra_Outputs
    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Myra_Outputs", "Forecasts")
    os.makedirs(output_dir, exist_ok=True)
    
    safe_topic = dataset_topic.replace(" ", "_").replace("/", "")
    filename = f"{safe_topic}_Forecast.png"
    filepath = os.path.join(output_dir, filename)
    plt.savefig(filepath, facecolor='#0F0F1A')
    plt.close()

    # 6. Return the mathematical summary
    summary = (
        f"Predictive Model Complete for '{dataset_topic}'.\n"
        f"- Winning Algorithm: {final_type}\n"
        f"- Current Value: {current_value:.2f}\n"
        f"- Forecasted Value (in {steps} steps): {final_prediction:.2f}\n"
        f"- Projected Growth: {percent_growth:.2f}%\n"
        f"A graphical chart has been saved to: {filepath}"
    )
    return summary

if __name__ == "__main__":
    print(run_predictive_model("Global Server Load", "30", "auto"))