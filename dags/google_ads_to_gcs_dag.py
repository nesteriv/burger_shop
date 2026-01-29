import os
import yaml
from datetime import datetime, timedelta
from airflow.decorators import dag, task
from airflow.providers.google.ads.transfers.ads_to_gcs import GoogleAdsToGcsOperator

# Default arguments for the DAG
default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

@dag(
    default_args=default_args,
    schedule_interval="@daily",
    start_date=datetime(2023, 1, 1),
    catchup=False,
    tags=['google_ads', 'reporting', 'gcs'],
    description='A DAG to fetch Google Ads reports and upload to GCS based on configuration.'
)
def google_ads_to_gcs_dag():

    @task
    def load_report_config():
        """
        Reads the reporting configuration from a YAML file and prepares parameters
        for the GoogleAdsToGcsOperator.
        """
        config_path = os.path.join(os.path.dirname(__file__), "reporting_config.yaml")

        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Configuration file not found at {config_path}")

        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        reports_params = []
        for report in config.get("reports", []):
            # Map config keys to operator arguments
            params = {
                "customer_id": report["customer_id"],
                "query": report["query"],
                "bucket": report["gcs_bucket"],
                "object_name": report["gcs_path"],
                # Optional: Override connection IDs if needed, otherwise rely on defaults in partial()
                # "google_ads_conn_id": "google_ads_default",
                # "gcp_conn_id": "google_cloud_default",
            }
            reports_params.append(params)

        return reports_params

    # Task to load config
    report_params = load_report_config()

    # Dynamic Task Mapping to create a task for each report
    # We use partial() to set common arguments and expand_kwargs() to map over the list of params
    fetch_and_upload = GoogleAdsToGcsOperator.partial(
        task_id="fetch_and_upload_report",
        google_ads_conn_id="google_ads_default",
        gcp_conn_id="google_cloud_default",
        gzip=False,
        # api_version="v17", # Use default or specific version supported by the library
    ).expand_kwargs(report_params)

# Instantiate the DAG
google_ads_dag = google_ads_to_gcs_dag()
