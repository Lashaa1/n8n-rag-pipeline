"""
Cloud Function: gcs-to-n8n

Triggered by GCS object.finalize events.
Forwards file metadata to the n8n webhook for processing.

Deploy:
    gcloud functions deploy gcs-to-n8n \
        --gen2 --runtime=python312 --region=europe-west1 \
        --source=. --entry-point=gcs_to_n8n \
        --trigger-event-filters="type=google.cloud.storage.object.v1.finalized" \
        --trigger-event-filters="bucket=for_vectorization"
"""

import json
import os

import functions_framework
import requests

N8N_WEBHOOK_URL = os.environ.get(
    "N8N_WEBHOOK_URL",
    "https://agihive.app.n8n.cloud/webhook/gcs-file-created",
)


@functions_framework.cloud_event
def gcs_to_n8n(cloud_event):
    """Handle GCS object.finalize events and forward to n8n."""
    data = cloud_event.data

    file_name = data.get("name", "")
    bucket_name = data.get("bucket", "")

    # Skip output files to prevent infinite loops
    if file_name.endswith(".vectors.json"):
        print(f"Skipping output file: {file_name}")
        return

    print(f"New file detected: gs://{bucket_name}/{file_name}")

    payload = {
        "bucket": bucket_name,
        "name": file_name,
        "contentType": data.get("contentType", "application/octet-stream"),
        "size": data.get("size", 0),
        "timeCreated": data.get("timeCreated", ""),
    }

    try:
        response = requests.post(
            N8N_WEBHOOK_URL,
            json=payload,
            timeout=30,
        )
        response.raise_for_status()
        print(f"✓ Notified n8n: {file_name} ({response.status_code})")
    except requests.RequestException as e:
        print(f"✗ Failed to notify n8n: {e}")
        raise
