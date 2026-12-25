# 更新现有 Portfolio 到 v1.4（中文）

这次是对现有项目的增量更新，不需要重新创建 GitHub Repository 或 Streamlit App。

## 更新步骤

1. 先备份你本地项目文件夹；保留 `data/portfolio_demo.db` 和 `data/live_images/`。
2. 解压 v1.4 ZIP，把里面的文件复制到原本的 GitHub Repository 文件夹，并允许覆盖同名代码文件。
3. **不要删除或覆盖 `data/` 文件夹，也不要把本地 `.db` 上传到 GitHub。**
4. 打开 GitHub Desktop，确认 `app.py`、`requirements.txt`、README 等文件出现变更。
5. 输入 Summary（例如 `Add Python batch ingestion`），按 **Commit to main**，再按 **Push origin**。
6. Streamlit Community Cloud 会从 GitHub 更新部署，并从 `requirements.txt` 安装新增的 `openpyxl`。
7. 首次启动 v1.4 时，程序会把 SQLite schema 从 v1.3 升级到 v1.4，并在本地 `data/backups/` 建立升级前备份。

## 如何测试新功能

1. 打开网站的 **Data Intake**。
2. 在 **Import CSV / Excel file** 下载 CSV template。
3. 上传 CSV，点击 **Create Pending Batch**。
4. 在 **Batch Processing** 选择该 Batch，点击 **Process / Resume Pending Records**。
5. 确认结果进入 **Original incoming records**，再前往 **Translation** 执行 Dictionary standardisation。

## 本版本范围

- CSV / Excel 文件导入（每批最多 1,000 条非空记录）。
- Python 按每个 chunk 最多 100 条处理。
- Batch ID 与 Pending / Processing / Completed / Failed 状态。
- 同一 retailer + source link 的重复记录会跳过，不重复写入。
- Failed rows 可独立 Retry。
- 不需要 Airflow；当前是用于展示理解的轻量 Python prototype。

注意：Streamlit Community Cloud 的 SQLite 文件系统并不保证长期持久化。请把它视为作品集演示数据，不要导入公司机密或真实客户资料。
