# Kem Glitch Daily

每天 10:30 (MYT) 由 GitHub Actions 从 Google Drive 同步 `YYYY-MM-DD.html` 并部署到 GitHub Pages。

需要两个 Actions Secret：`GDRIVE_SA_JSON`（只读 Service Account 的 JSON Key）和 `GDRIVE_FOLDER_ID`。
Service Account 的邮箱要被加为该 Drive 文件夹的查看者。
