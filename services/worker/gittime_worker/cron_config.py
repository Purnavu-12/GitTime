from rq import cron

from gittime_worker.visibility import sweep_public_visibility

# The scheduler process runs in UTC. Purges complete well inside the documented 24-hour window.
cron.register(
    sweep_public_visibility,
    queue_name="gittime-maintenance",
    cron="0 2 * * *",
    job_timeout=3600,
    result_ttl=86_400,
    failure_ttl=604_800,
)
