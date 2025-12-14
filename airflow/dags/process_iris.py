from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.operators.email import EmailOperator

from iris_ml_processor import process_iris_data


with DAG(
    dag_id="process_iris",
    start_date=datetime(2025, 4, 22),
    end_date=datetime(2025, 4, 24),
    schedule="@daily",
    catchup=True,
    max_active_runs=1,
    tags=["iris", "dbt", "ml"],
) as dag:

    # 1) dbt transformation
    dbt_transform = BashOperator(
        task_id="dbt_transform_iris",
        bash_command=r"""
        set -e

        mkdir -p /home/airflow/.dbt

        cat > /home/airflow/.dbt/profiles.yml << 'YAML'
        homework:
        target: dev
        outputs:
            dev:
            type: postgres
            host: postgres_analytics
            user: etl_user
            password: etl_password
            port: 5432
            dbname: analytics
            schema: homework
        YAML

        cd /opt/airflow/dags/dbt/homework
        dbt debug
        dbt seed --full-refresh
        dbt run -s iris_processed
        """
    )


    # 2) ML training
    train_model = PythonOperator(
        task_id="train_iris_model",
        python_callable=process_iris_data,
    )

    # 3) Email
    notify = EmailOperator(
        task_id="notify_success",
        to="abespaly@gmail.com",
        subject="✅ process_iris успішно завершено: {{ ds }}",
        html_content="""
        <p>DAG <b>process_iris</b> успішно виконався за дату {{ ds }}.</p>
        <p>dbt → ML → DB results ✔</p>
        """,
    )

    dbt_transform >> train_model >> notify
