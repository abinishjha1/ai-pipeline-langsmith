"""Synchronize a dedicated direct-child PDF folder using read-only Drive access."""
import os
import time
from storage import Principal, init, ingest, retire, catalog


def sync():
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    import re
    folder = os.environ["DRIVE_FOLDER"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", folder):
        raise ValueError("Invalid folder")
    account = Credentials.from_service_account_file(os.environ["GOOGLE_APPLICATION_CREDENTIALS"],
              scopes=["https://www.googleapis.com/auth/drive.readonly"])
    files = build("drive","v3",credentials=account,cache_discovery=False).files()
    files.get(fileId=folder,fields="id",supportsAllDrives=True).execute()
    user = Principal("drive-sync",os.environ["DRIVE_TEAM"],"admin")
    prefix = "drive:"+folder+":"
    seen = set()
    page = None
    while True:
        listing = files.list(q=f"'{folder}' in parents and trashed=false and mimeType='application/pdf'",
                             fields="nextPageToken,incompleteSearch,files(id,name,size)", pageToken=page,
                             supportsAllDrives=True,includeItemsFromAllDrives=True).execute()
        if listing.get("incompleteSearch"):
            raise RuntimeError("Incomplete search")
        for f in listing.get("files",[]):
            logical = prefix + f["id"]
            if int(f.get("size",0)) > 15*1024**2:
                continue
            data = files.get_media(fileId=f["id"],supportsAllDrives=True).execute()
            ingest(user,f["name"],data,os.getenv("DRIVE_AUDIENCE","team"),logical=logical,
                   ocr=os.getenv("DRIVE_OCR")=="1")
            seen.add(logical)
        page = listing.get("nextPageToken")
        if not page:
            break
    for row in catalog(user):
        if row["logical"].startswith(prefix) and row["logical"] not in seen:
            retire(user,row["revision"])
    return len(seen)


if __name__=="__main__":
    init()
    while True:
        try:
            print("PDFs synchronized",sync(),flush=True)
        except Exception as exc:
            print("Sync failed",type(exc).__name__,flush=True)
        time.sleep(max(60,int(os.getenv("DRIVE_INTERVAL_SECONDS","900"))))
