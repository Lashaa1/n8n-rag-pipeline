/**
 * Cloud Function: notifyN8N
 *
 * Triggered by GCS object.finalize events.
 * Forwards file metadata to the n8n webhook for processing.
 *
 * Deploy:
 *   gcloud functions deploy notifyN8N \
 *     --gen2 --runtime=nodejs22 --region=europe-west1 \
 *     --source=. --entry-point=notifyN8N \
 *     --trigger-event-filters="type=google.cloud.storage.object.v1.finalized" \
 *     --trigger-event-filters="bucket=for_vectorization"
 */

import functions from "@google-cloud/functions-framework";

const N8N_WEBHOOK_URL =
  process.env.N8N_WEBHOOK_URL ||
  "https://agihive.app.n8n.cloud/webhook/gcs-file-created";

functions.cloudEvent("notifyN8N", async (cloudEvent) => {
  const file = cloudEvent.data;

  // Skip .vectors.json files to prevent infinite loops
  if (file.name && file.name.endsWith(".vectors.json")) {
    console.log(`Skipping output file: ${file.name}`);
    return;
  }

  console.log(`New file detected: gs://${file.bucket}/${file.name}`);

  const payload = {
    bucket: file.bucket,
    name: file.name,
    contentType: file.contentType || "application/octet-stream",
    size: file.size || 0,
    timeCreated: file.timeCreated || new Date().toISOString(),
  };

  try {
    const response = await fetch(N8N_WEBHOOK_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      throw new Error(`n8n responded with ${response.status}: ${response.statusText}`);
    }

    console.log(`✓ Notified n8n: ${file.name} (${response.status})`);
  } catch (error) {
    console.error(`✗ Failed to notify n8n: ${error.message}`);
    throw error;
  }
});
