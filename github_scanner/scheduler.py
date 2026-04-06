"""
Scheduler — runs the GitHub scanner on a weekly cron.
Also detects fast-trending repos (gained >5k stars in 7 days).

Run as a persistent background process:
    python -m github_scanner.scheduler
"""
import time
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from config.settings import SCANNER_RESCAN_INTERVAL_DAYS
from shared.logger import get_logger
from github_scanner.scanner_agent import run_scan

log = get_logger("scheduler")

scheduler = BlockingScheduler(timezone="UTC")


def scheduled_scan():
    log.info(f"=== Scheduled scan triggered at {datetime.utcnow().isoformat()} ===")
    try:
        analyzed = run_scan()
        log.info(f"Scheduled scan complete: {len(analyzed)} repos analyzed")
    except Exception as e:
        log.error(f"Scheduled scan failed: {e}")


def start():
    """Start the scheduler. Runs scan every N days at 06:00 UTC."""
    log.info(
        f"GitHub Scanner Scheduler starting — "
        f"rescan every {SCANNER_RESCAN_INTERVAL_DAYS} days"
    )

    # Run immediately on startup
    log.info("Running initial scan...")
    scheduled_scan()

    # Then schedule recurring runs
    # Every N days at 06:00 UTC
    scheduler.add_job(
        scheduled_scan,
        trigger=CronTrigger(
            day=f"*/{SCANNER_RESCAN_INTERVAL_DAYS}",
            hour=6,
            minute=0,
            timezone="UTC"
        ),
        id="github_scan",
        name="Weekly GitHub Scanner",
        replace_existing=True,
    )

    log.info("Scheduler running. Press Ctrl+C to stop.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Scheduler stopped.")


if __name__ == "__main__":
    start()
