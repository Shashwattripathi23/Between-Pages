import os, time
import requests
from dotenv import load_dotenv

load_dotenv()
KEY = os.environ.get("MUSICAPI_KEY", "")
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
CREATE_URL = "https://api.musicapi.ai/api/v1/sonic/create"
POLL_URL = "https://api.musicapi.ai/api/v1/sonic/task/{task_id}"


def musicapi_backend(prompt, duration, params, out_path):
    r = requests.post(CREATE_URL, headers=HEADERS, timeout=60, json={
        "custom_mode": False, "mv": "sonic-v5",
        "make_instrumental": True,
        "gpt_description_prompt": prompt[:400],
    })
    task_id = r.json().get("task_id")
    if not task_id:
        print("create failed:", r.text)
        return False

    for _ in range(20):                         # about 10 minutes
        time.sleep(30)
        try:
            res = requests.get(POLL_URL.format(task_id=task_id), headers=HEADERS, timeout=60).json()
        except Exception as exc:
            print("poll error, retrying:", exc)
            continue
        clips = res.get("data") or []
        if not isinstance(clips, list):
            continue
        if any(c.get("state") == "failed" for c in clips):
            print("generation failed:", res)
            return False
        if clips and all(c.get("state") == "succeeded" for c in clips):
            audio = requests.get(clips[0]["audio_url"], timeout=120)
            audio.raise_for_status()
            out_path.write_bytes(audio.content)
            return True
    print("timed out waiting for", task_id)
    return False