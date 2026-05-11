from datetime import datetime, timedelta
import logging
from typing import List, Dict, Any

from airflow import DAG
from airflow.decorators import task
from airflow.models.param import Param
from airflow.exceptions import AirflowSkipException
from airflow.models.variable import Variable
import pendulum

from src.collectors.arxiv_collector import ArxivCategoryCollector
from src.collectors.arxiv_processor import process_single_article
from src.config.config_schema import config
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)

DEFAULT_ARGS = {
    "owner": "arxiv_team",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "start_date": pendulum.datetime(2025, 1, 1, tz="UTC"),
    "email_on_failure": False,
    "email_on_retry": False,
}

def slack_alert(context: Dict[str, Any]) -> None:
    slack_webhook = Variable.get("SLACK_WEBHOOK_URL", default_var=None)
    if not slack_webhook:
        return
    from slack_sdk.webhook import WebhookClient
    webhook = WebhookClient(slack_webhook)
    dag = context.get("dag")
    task = context.get("task")
    exception = context.get("exception")
    webhook.send(text=f"❌ DAG {dag.dag_id} failed at {task.task_id}\nError: {exception}")

@dag(
    dag_id="arxiv_incremental_ingestion",
    default_args=DEFAULT_ARGS,
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["arxiv", "ml", "indexing"],
    params={
        "categories": Param(default=["cs.LG", "cs.CV"], type="array", description="arXiv categories"),
        "max_per_category": Param(default=30, type="integer", ge=1, le=200),
    },
    on_failure_callback=slack_alert,
)
def arxiv_ingestion_dag():

    @task
    def get_last_run_date() -> str:
        last_run = Variable.get("last_arxiv_run_date", default_var=None)
        if last_run is None:
            default_date = pendulum.now().subtract(days=30).isoformat()
            logger.info(f"No previous run date, using {default_date}")
            return default_date
        logger.info(f"Last run date: {last_run}")
        return last_run

    @task
    def fetch_new_articles_metadata(since_date: str, categories: List[str], max_per_category: int) -> List[dict]:
        since_dt = pendulum.parse(since_date)
        collector = ArxivCategoryCollector(
            categories=categories,
            max_per_category=max_per_category,
            delay_seconds=config.arxiv.delay_seconds,
        )
        new_articles = collector.get_new_articles_metadata(categories, since_dt)
        if not new_articles:
            logger.info("No new articles found.")
            raise AirflowSkipException("No new articles to process")
        logger.info(f"Found {len(new_articles)} new articles")
        return new_articles

    @task(max_active_tis_per_dag=5, retries=1)
    def process_article(article_meta: dict) -> bool:
        success = process_single_article(article_meta, config)
        if not success:
            raise RuntimeError(f"Processing failed for {article_meta['title']}")
        return True

    @task
    def update_last_run_date(articles_metadata: List[dict], last_run_date: str) -> None:
        if not articles_metadata:
            return
        pub_dates = [pendulum.parse(meta["published"]) for meta in articles_metadata]
        max_date = max(pub_dates)
        new_last_run = (max_date + timedelta(seconds=1)).isoformat()
        Variable.set("last_arxiv_run_date", new_last_run)
        logger.info(f"Updated last_run_date to {new_last_run}")

    last_run = get_last_run_date()
    articles_meta = fetch_new_articles_metadata(
        since_date=last_run,
        categories="{{ params.categories }}",
        max_per_category="{{ params.max_per_category }}"
    )
    processing_results = process_article.expand(article_meta=articles_meta)
    update_last_run_date(articles_meta, last_run) >> processing_results

dag_instance = arxiv_ingestion_dag()