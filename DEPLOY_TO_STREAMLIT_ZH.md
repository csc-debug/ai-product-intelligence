# v1.5 部署说明

1. 先备份本地 `data/portfolio_demo.db`（应用也会在 schema migration 时建立备份）。
2. 解压 v1.5 ZIP 到原 GitHub Repository 文件夹，选择覆盖同名代码文件。保留 `.git` 文件夹和 `data` 文件夹。
3. GitHub Desktop 查看变更，填写 Summary，例如 `Update product workflow to v1.5`，Commit to main，再 Push origin。
4. Streamlit Cloud 会自动重部署。刷新原本的 URL。
5. v1.5 会自动将旧数据库做增量 schema migration，并保留已有原始记录、主档及审核历史。

不要删除 `.git` 或整个 `data` 文件夹。`Reset demo data` 会备份后重建演示数据库，谨慎使用。
