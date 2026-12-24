import io, json, os, pathlib, html
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

OUT_DIR = pathlib.Path("site")
ISSUES_DIR = OUT_DIR / "issues"
ISSUES_DIR.mkdir(parents=True, exist_ok=True)

creds_info = json.loads(os.environ["GDRIVE_SA_JSON"])
folder_id = os.environ["GDRIVE_FOLDER_ID"].strip()

creds = service_account.Credentials.from_service_account_info(
    creds_info, scopes=["https://www.googleapis.com/auth/drive.readonly"]
)
service = build("drive", "v3", credentials=creds)

files, token = [], None
while True:
    resp = service.files().list(
        q=f"'{folder_id}' in parents and trashed = false",
        fields="nextPageToken, files(id, name, modifiedTime)",
        orderBy="modifiedTime desc",
        pageSize=200,
        pageToken=token,
    ).execute()
    files += resp.get("files", [])
    token = resp.get("nextPageToken")
    if not token:
        break

issues, seen = [], set()

for f in files:
    # Drive names may contain "/" etc.; keep only the basename, and only .html files.
    # Newest first, so a re-uploaded date keeps its latest version.
    name = pathlib.Path(f["name"]).name
    if not name.endswith(".html") or name in seen:
        continue
    seen.add(name)
    dest = ISSUES_DIR / name
    request = service.files().get_media(fileId=f["id"])
    with io.FileIO(dest, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
    issues.append({"name": name, "label": name.removesuffix(".html")})

if not issues:
    raise SystemExit("No .html files found: check the folder ID and that the service account can view the folder.")

issues.sort(key=lambda x: x["name"], reverse=True)
latest_href = f"issues/{issues[0]['name']}" if issues else ""

cards = "\n".join(
    f'<a class="card" href="issues/{html.escape(i["name"])}">'
    f'<span class="date">{html.escape(i["label"])}</span>'
    f'<span class="arrow">打开当期网页 →</span></a>'
    for i in issues
)

index_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Kem Glitch Daily Archive</title>
  <style>
    body {{ font-family: Inter, -apple-system, sans-serif; background: #FAF8F2; color: #141413; margin: 0; padding: 32px 20px; }}
    .wrap {{ max-width: 760px; margin: 0 auto; }}
    h1 {{ font-size: 28px; margin: 0 0 8px; }}
    p {{ color: #52524E; margin: 0 0 24px; font-size: 14px; }}
    .latest {{ display: inline-block; padding: 10px 18px; background: #141413; color: #fff; text-decoration: none; border-radius: 8px; font-weight: 700; margin-bottom: 28px; }}
    .grid {{ display: grid; gap: 12px; }}
    .card {{ display: flex; justify-content: space-between; align-items: center; padding: 16px 20px; background: #fff; border: 1.5px solid #141413; border-radius: 10px; box-shadow: 3px 3px 0 #141413; text-decoration: none; color: inherit; }}
    .card:hover {{ transform: translate(-1px, -1px); }}
    .date {{ font-family: ui-monospace, monospace; font-weight: 700; font-size: 16px; }}
    .arrow {{ font-size: 13px; color: #1B5EBF; font-weight: 600; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Kem Glitch 每日视频追踪归档</h1>
    <p>每日 10:30 (MYT) 自动从 Google Drive 同步并部署至 GitHub Pages · 共 {len(issues)} 期</p>
    {f'<a class="latest" href="{html.escape(latest_href)}">直达最新一期 ({html.escape(issues[0]["label"])}) →</a>' if issues else ''}
    <div class="grid">{cards}</div>
  </div>
</body>
</html>
"""
(OUT_DIR / "index.html").write_text(index_html, encoding="utf-8")
print(f"Built site with {len(issues)} issue(s).")
