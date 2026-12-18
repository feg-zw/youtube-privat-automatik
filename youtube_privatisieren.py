import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]

credentials = Credentials(
    token=None,
    refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
    token_uri="https://oauth2.googleapis.com/token",
    client_id=os.environ["GOOGLE_CLIENT_ID"],
    client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
    scopes=SCOPES
)

youtube = build(
    "youtube",
    "v3",
    credentials=credentials
)

antwort = youtube.liveBroadcasts().list(
    part="id,snippet,status",
    mine=True,
    maxResults=50
).execute()

broadcasts = [
    item for item in antwort.get("items", [])
    if item.get("status", {}).get("lifeCycleStatus") == "complete"
]

if not broadcasts:
    print("Keine beendeten Livestreams gefunden.")
    exit()

video_ids = ",".join(item["id"] for item in broadcasts)

videos = youtube.videos().list(
    part="id,status,liveStreamingDetails,snippet",
    id=video_ids
).execute()

jetzt = datetime.now(timezone.utc)
grenze = jetzt - timedelta(hours=24)
zeitzone = ZoneInfo("Europe/Berlin")

for video in videos.get("items", []):
    endzeit_text = video.get(
        "liveStreamingDetails",
        {}
    ).get("actualEndTime")

    if not endzeit_text:
        continue

    endzeit = datetime.fromisoformat(
        endzeit_text.replace("Z", "+00:00")
    )

    lokales_datum = endzeit.astimezone(zeitzone)

    # Mittwoch = 2, Sonntag = 6
    if lokales_datum.weekday() not in (2, 6):
        continue

    if (
        video.get("status", {}).get("privacyStatus") == "unlisted"
        and endzeit <= grenze
    ):
        youtube.videos().update(
            part="status",
            body={
                "id": video["id"],
                "status": {
                    "privacyStatus": "private"
                }
            }
        ).execute()

        print(
            "Auf privat gestellt:",
            video["snippet"]["title"]
        )
