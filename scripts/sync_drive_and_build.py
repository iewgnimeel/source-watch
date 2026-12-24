"""Sync <root>/<source>/*.html from Google Drive into site/ and build the index pages."""
import html, io, json, os, pathlib
from urllib.parse import quote

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

OUT_DIR = pathlib.Path("site")
FOLDER_MIME = "application/vnd.google-apps.folder"

STYLE = """
    body { font-family: Inter, -apple-system, sans-serif; background: #FAF8F2; color: #141413; margin: 0; padding: 32px 20px; }
    .wrap { max-width: 760px; margin: 0 auto; }
    h1 { font-size: 28px; margin: 0 0 8px; }
    p { color: #52524E; margin: 0 0 24px; font-size: 14px; }
    p a { color: #1B5EBF; }
    .latest { display: inline-block; padding: 10px 18px; background: #141413; color: #fff; text-decoration: none; border-radius: 8px; font-weight: 700; margin-bottom: 28px; }
    .grid { display: grid; gap: 12px; }
    .card { display: flex; flex-wrap: wrap; gap: 8px; justify-content: space-between; align-items: center; padding: 16px 20px; background: #fff; border: 1.5px solid #141413; border-radius: 10px; box-shadow: 3px 3px 0 #141413; text-decoration: none; color: inherit; }
    .card:hover { transform: translate(-1px, -1px); }
    .date { font-family: ui-monospace, monospace; font-weight: 700; font-size: 16px; }
    .arrow { font-size: 13px; color: #1B5EBF; font-weight: 600; }
"""


def page(title, body):
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)}</title>
  <style>{STYLE}</style>
</head>
<body>
  <div class="wrap">
{body}
  </div>
</body>
</html>
"""


def card(href, label, note):
    return (
        f'<a class="card" href="{html.escape(quote(href))}">'
        f'<span class="date">{html.escape(label)}</span>'
        f'<span class="arrow">{html.escape(note)} →</span></a>'
    )


def list_children(service, folder_id):
    """All non-trashed children of a folder, newest first."""
    files, token = [], None
    while True:
        resp = service.files().list(
            q=f"'{folder_id}' in parents and trashed = false",
            fields="nextPageToken, files(id, name, mimeType, modifiedTime)",
            orderBy="modifiedTime desc",
            pageSize=200,
            pageToken=token,
        ).execute()
        files += resp.get("files", [])
        token = resp.get("nextPageToken")
        if not token:
            return files


def download(service, file_id, dest):
    request = service.files().get_media(fileId=file_id)
    with io.FileIO(dest, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()


def main():
    creds = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["GDRIVE_SA_JSON"]),
        scopes=["https://www.googleapis.com/auth/drive.readonly"],
    )
    service = build("drive", "v3", credentials=creds)

    sources = {}  # source name -> {file name -> file id}
    for folder in list_children(service, os.environ["GDRIVE_FOLDER_ID"].strip()):
        if folder.get("mimeType") != FOLDER_MIME:
            if folder["name"].endswith(".html"):
                print(f"Skipped {folder['name']}: put it inside a source subfolder.")
            continue
        # Drive names may contain "/" or be ".."; keep only a safe basename
        source = pathlib.Path(folder["name"]).name
        if not source or source.startswith(".") or source == "index.html":
            print(f"Skipped folder with unusable name: {folder['name']!r}")
            continue
        for f in list_children(service, folder["id"]):
            name = pathlib.Path(f["name"]).name
            if f.get("mimeType") == FOLDER_MIME or not name.endswith(".html") or name == "index.html":
                continue
            # newest first, so a re-uploaded date keeps its latest version
            sources.setdefault(source, {}).setdefault(name, f["id"])

    if not sources:
        raise SystemExit(
            "No .html files found in any source subfolder: check the folder ID, "
            "the folder layout, and that the service account can view the folder."
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    home = []
    for source, files in sources.items():
        source_dir = OUT_DIR / source
        source_dir.mkdir(exist_ok=True)
        for name, file_id in files.items():
            download(service, file_id, source_dir / name)

        names = sorted(files, reverse=True)
        latest = names[0].removesuffix(".html")
        cards = "\n".join(card(n, n.removesuffix(".html"), "打开当期网页") for n in names)
        (source_dir / "index.html").write_text(page(
            f"{source} · Source Watch",
            f"""    <h1>{html.escape(source)}</h1>
    <p><a href="../">← 全部来源</a> · 共 {len(names)} 期</p>
    <a class="latest" href="{html.escape(quote(names[0]))}">直达最新一期 ({html.escape(latest)}) →</a>
    <div class="grid">{cards}</div>""",
        ), encoding="utf-8")
        home.append((latest, source, len(names)))

    cards = "\n".join(
        card(f"{source}/", source, f"最新 {latest} · 共 {count} 期")
        for latest, source, count in sorted(home, reverse=True)
    )
    (OUT_DIR / "index.html").write_text(page(
        "Source Watch",
        f"""    <h1>Source Watch</h1>
    <p>每日 10:30 (MYT) 自动从 Google Drive 同步 · {len(home)} 个来源</p>
    <div class="grid">{cards}</div>""",
    ), encoding="utf-8")
    print(f"Built site with {len(home)} source(s), {sum(c for _, _, c in home)} issue(s).")


if __name__ == "__main__":
    main()
