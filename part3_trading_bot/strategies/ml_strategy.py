"""
ML Trading Strategy — XGBoost classifier that confirms or overrides rule-based signals.
Trains on 2 years of historical data. Retrains weekly.
"""
import joblib
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np
from part3_trading_bot.data.preprocessor import prepare_ml_dataset, get_feature_columns, add_technical_indicators
from shared.logger import get_logger

log = get_logger("ml_strategy")

MODEL_DIR = Path(__file__).parent.parent.parent / "data" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = MODEL_DIR / "ml_strategy.joblib"
MODEL_META_PATH = MODEL_DIR / "ml_strategy_meta.json"

SIGNAL_BUY = "BUY"
SIGNAL_HOLD = "HOLD"
BUY_THRESHOLD = 0.55  # Probability threshold to trigger BUY signal


def train(dfs: dict[str, pd.DataFrame]) -> dict:
    """
    Train the ML classifier on historical data from multiple symbols.
    dfs: dict of symbol → OHLCV DataFrame
    Returns training metrics dict.
    """
    try:
        from xgboost import XGBClassifier
        from sklearn.model_selection import TimeSeriesSplit
        from sklearn.metrics import classification_report
        from sklearn.preprocessing import StandardScaler
    except ImportError:
        raise ImportError("xgboost and scikit-learn required. Run: pip install xgboost scikit-learn")

    # Combine data from all symbols
    all_X = []
    all_y = []
    for symbol, df in dfs.items():
        if len(df) < 100:
            log.warning(f"Skipping {symbol} — insufficient data ({len(df)} bars)")
            continue
        try:
            X, y = prepare_ml_dataset(df)
            all_X.append(X)
            all_y.append(y)
        except Exception as e:
            log.warning(f"Feature prep failed for {symbol}: {e}")

    if not all_X:
        raise ValueError("No valid training data after preprocessing")

    X_full = pd.concat(all_X).reset_index(drop=True)
    y_full = pd.concat(all_y).reset_index(drop=True)

    log.info(f"Training on {len(X_full)} samples | positive rate: {y_full.mean():.1%}")

    # Time-series aware split (no data leakage)
    split = int(len(X_full) * 0.8)
    X_train, X_test = X_full[:split], X_full[split:]
    y_train, y_test = y_full[:split], y_full[split:]

    # Train XGBoost
    model = XGBClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    # Evaluate
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    from sklearn.metrics import accuracy_score
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, output_dict=True)

    log.info(f"ML model trained | accuracy={accuracy:.3f} | precision={report['1']['precision']:.3f} | recall={report['1']['recall']:.3f}")

    # Save model
    joblib.dump(model, MODEL_PATH)

    import json
    meta = {
        "trained_at": datetime.utcnow().isoformat(),
        "symbols": list(dfs.keys()),
        "n_samples": len(X_full),
        "accuracy": accuracy,
        "precision_buy": report["1"]["precision"],
        "recall_buy": report["1"]["recall"],
        "feature_columns": get_feature_columns(),
    }
    MODEL_META_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    log.info(f"Model saved to {MODEL_PATH}")

    return meta


def load_model():
    """Load the trained model from disk. Returns None if not found."""
    if not MODEL_PATH.exists():
        log.warning("No trained model found. Run train() first.")
        return None
    model = joblib.load(MODEL_PATH)
    log.debug("ML model loaded")
    return model


def predict(df: pd.DataFrame, model=None) -> tuple[str, float]:
    """
    Predict signal for the latest bar in df.
    Returns (signal, confidence): ("BUY", 0.72) or ("HOLD", 0.35)
    """
    if model is None:
        model = load_model()
    if model is None:
        return SIGNAL_HOLD, 0.0

    try:
        df_feat = add_technical_indicators(df.copy())
        df_feat = df_feat.dropna()

        if df_feat.empty:
            return SIGNAL_HOLD, 0.0

        features = get_feature_columns()
        available = [f for f in features if f in df_feat.columns]
        latest = df_feat[available].iloc[[-1]]

        prob = model.predict_proba(latest)[0][1]
        signal = SIGNAL_BUY if prob >= BUY_THRESHOLD else SIGNAL_HOLD
        return signal, float(prob)

    except Exception as e:
        log.error(f"ML prediction failed: {e}")
        return SIGNAL_HOLD, 0.0


def is_model_fresh(max_age_days: int = 7) -> bool:
    """Return True if the model was trained within max_age_days."""
    if not MODEL_META_PATH.exists():
        return False
    import json
    meta = json.loads(MODEL_META_PATH.read_text())
    trained_at = datetime.fromisoformat(meta["trained_at"])
    age = (datetime.utcnow() - trained_at).days
    return age <= max_age_days
