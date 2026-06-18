from __future__ import annotations

import optuna
import pandas as pd
import lightgbm as lgb
from sklearn.metrics import mean_absolute_percentage_error
from typing import Any

from src.models.backtest import rolling_origin_splits

def objective(trial: optuna.Trial, features: pd.DataFrame, feature_cols: list[str], target_col: str, date_col: str) -> float:
    params = {
        "objective": "regression",
        "metric": "mape",
        "boosting_type": "gbdt",
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
        "num_leaves": trial.suggest_int("num_leaves", 15, 127),
        "max_depth": trial.suggest_int("max_depth", 4, 12),
        "min_child_samples": trial.suggest_int("min_child_samples", 5, 100),
        "subsample": trial.suggest_float("subsample", 0.5, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.5, 1.0),
        "reg_alpha": trial.suggest_float("reg_alpha", 1e-8, 10.0, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-8, 10.0, log=True),
        "random_state": 42,
        "n_estimators": trial.suggest_int("n_estimators", 100, 500),
        "verbosity": -1,
    }
    
    splits = rolling_origin_splits(
        features, 
        date_col=date_col, 
        initial_train_weeks=26, 
        horizon_weeks=4, 
        step_weeks=4, 
        max_folds=3
    )
    
    if not splits:
        raise ValueError("Not enough data to create time splits for tuning.")
        
    scores = []
    
    for split in splits:
        train_df = split.train_df.copy()
        val_df = split.test_df.copy()
        
        cat_cols = [c for c in feature_cols if c in ["category", "sub_category"]]
        for c in cat_cols:
            train_df[c] = train_df[c].astype('category')
            val_df[c] = val_df[c].astype('category')
            
        model = lgb.LGBMRegressor(**params)
        model.fit(
            train_df[feature_cols], 
            train_df[target_col],
            eval_set=[(val_df[feature_cols], val_df[target_col])],
            categorical_feature=cat_cols,
        )
        
        preds = model.predict(val_df[feature_cols])
        score = mean_absolute_percentage_error(val_df[target_col], preds)
        scores.append(score)
        
    return sum(scores) / len(scores)

def tune_lgbm_hyperparameters(features: pd.DataFrame, feature_cols: list[str], target_col: str, date_col: str, n_trials: int = 15) -> dict[str, Any]:
    # Suppress optuna logging for cleaner output
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="minimize")
    study.optimize(lambda trial: objective(trial, features, feature_cols, target_col, date_col), n_trials=n_trials)
    
    best_params = study.best_params
    best_params["objective"] = "regression"
    best_params["metric"] = "mape"
    best_params["boosting_type"] = "gbdt"
    best_params["random_state"] = 42
    best_params["verbosity"] = -1
    
    return best_params
