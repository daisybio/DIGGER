import json
import os
import time
import uuid

from django.conf import settings

# Outside MEDIA_ROOT, because nginx serves everything in there.
JOBS_PATH = os.path.join(settings.PROJECT_ROOT, 'run', 'jobs')
MAX_AGE_SECONDS = 31 * 24 * 60 * 60

os.makedirs(JOBS_PATH, exist_ok=True)


def save_job(ids, organism):
    job = str(uuid.uuid4())
    with open(os.path.join(JOBS_PATH, f'{job}.json'), 'w') as f:
        json.dump({'organism': organism, 'created': time.time(), 'input': list(ids)}, f)
    return job


def load_job(job, organism):
    """Return the submitted IDs, or None if the job is unknown, expired or belongs to another organism."""
    try:
        if str(uuid.UUID(job)) != job:
            return None
        with open(os.path.join(JOBS_PATH, f'{job}.json')) as f:
            data = json.load(f)
    except (ValueError, FileNotFoundError):
        return None
    if data['organism'] != organism or time.time() - data['created'] > MAX_AGE_SECONDS:
        return None
    return data['input']
