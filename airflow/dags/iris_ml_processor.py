# dags/iris_ml_processor.py
import os
import pandas as pd
from sqlalchemy import create_engine
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split


def process_iris_data(**kwargs):
    # Conn params (from docker env)
    pg_host = os.getenv("POSTGRES_ANALYTICS_HOST", "postgres_analytics")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    pg_db = os.getenv("ANALYTICS_DB", "analytics")
    pg_user = os.getenv("ETL_USER", "etl_user")
    pg_password = os.getenv("ETL_PASSWORD", "etl_password")

    conn_string = f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_db}"
    engine = create_engine(conn_string)

    # Read transformed data
    df = pd.read_sql("SELECT * FROM homework.iris_processed", engine)

    # Prepare features/target
    # keep numeric features only; label target must exist (you confirmed species_label_encoded exists)
    if "species_label_encoded" not in df.columns:
        raise ValueError("species_label_encoded not found in homework.iris_processed")

    y = df["species_label_encoded"]
    X = df.drop(columns=["species_label_encoded"])

    # drop any leftover non-numeric cols (just in case)
    X = X.select_dtypes(include=["number"]).copy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42
    )

    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X_train, y_train)

    train_score = float(clf.score(X_train, y_train))
    test_score = float(clf.score(X_test, y_test))

    # Feature importances
    feature_importance_df = pd.DataFrame(
        {"feature": X_train.columns, "importance": clf.feature_importances_}
    ).sort_values("importance", ascending=False)

    top_features = feature_importance_df.head(5)["feature"].tolist()

    # Train top5 model
    clf_top5 = RandomForestClassifier(n_estimators=100, random_state=42)
    clf_top5.fit(X_train[top_features], y_train)

    train_score_top5 = float(clf_top5.score(X_train[top_features], y_train))
    test_score_top5 = float(clf_top5.score(X_test[top_features], y_test))

    run_ts = pd.Timestamp.now()

    results_df = pd.DataFrame(
        {
            "model_type": ["full_model", "top5_features_model"],
            "train_accuracy": [train_score, train_score_top5],
            "test_accuracy": [test_score, test_score_top5],
            "features_count": [int(X_train.shape[1]), 5],
            "run_timestamp": [run_ts, run_ts],
        }
    )

    feature_importance_df = feature_importance_df.copy()
    feature_importance_df["run_timestamp"] = run_ts

    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE SCHEMA IF NOT EXISTS ml_results;")
        conn.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS ml_results.iris_model_metrics (
                id SERIAL PRIMARY KEY,
                model_type VARCHAR(100),
                train_accuracy FLOAT,
                test_accuracy FLOAT,
                features_count INTEGER,
                run_timestamp TIMESTAMP
            );
            """
        )
        conn.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS ml_results.iris_feature_importance (
                id SERIAL PRIMARY KEY,
                feature VARCHAR(100),
                importance FLOAT,
                run_timestamp TIMESTAMP
            );
            """
        )

        results_df.to_sql(
            "iris_model_metrics",
            conn,
            schema="ml_results",
            if_exists="append",
            index=False,
        )

        feature_importance_df.to_sql(
            "iris_feature_importance",
            conn,
            schema="ml_results",
            if_exists="append",
            index=False,
        )

    return {
        "top_features": top_features,
        "full_model_accuracy": test_score,
        "top5_model_accuracy": test_score_top5,
    }
