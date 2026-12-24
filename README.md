# Source Watch

每天 10:30 (MYT) 由 GitHub Actions 从 Google Drive 同步网页并部署到 GitHub Pages。

## Drive 结构

```
Source-Watch/          <- GDRIVE_FOLDER_ID 指向这里
  kem-glitch/          <- 一个来源一个子文件夹，名字会出现在网址里
    2026-12-25.html
```

加来源：在 `Source-Watch` 里新建子文件夹（建议英文小写），把文件存进去即可，不用改代码。

## 设置

两个 Actions Secret：`GDRIVE_SA_JSON`（只读 Service Account 的 JSON Key）和 `GDRIVE_FOLDER_ID`。
Service Account 的邮箱要被加为 `Source-Watch` 文件夹的查看者。
