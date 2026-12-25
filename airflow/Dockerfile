ARG AIRFLOW_VERSION=2.10.5
FROM apache/airflow:${AIRFLOW_VERSION}-python3.11

ARG AIRFLOW_VERSION

COPY --chown=airflow:root requirements.txt /tmp/project-requirements.txt
COPY --chown=airflow:root airflow/requirements.txt /tmp/airflow-requirements.txt

RUN grep -Ev '^(dbt-(core|bigquery)|xgboost)' /tmp/project-requirements.txt > /tmp/airflow-project-requirements.txt \
    && pip install --no-cache-dir --timeout 120 --retries 10 \
        --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-3.11.txt" \
        -r /tmp/airflow-project-requirements.txt \
    && pip install --no-cache-dir --no-deps xgboost==2.1.4 \
    && python -m venv /home/airflow/dbt-venv \
    && /home/airflow/dbt-venv/bin/pip install --no-cache-dir --timeout 120 --retries 10 \
        -r /tmp/airflow-requirements.txt
