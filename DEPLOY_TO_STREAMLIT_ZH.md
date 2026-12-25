# 部署到 Streamlit Community Cloud（中文操作指南）

## 部署目标
把 Portfolio App 部署成一个可分享的 `*.streamlit.app` 网址。

## 1. 准备 GitHub Repository
1. 登录或注册 GitHub。
2. 点击 New repository。
3. Repository name 例如 `ai-product-intelligence-portfolio`。
4. 选择 Public（面试官可看代码）或 Private（只分享网页链接；Community Cloud 需授权访问私有仓库）。
5. Create repository。

## 2. 上传项目文件
1. 解压此 ZIP。
2. 打开解压后的文件夹。确认最外层直接看见 `app.py`、`requirements.txt`、`README.md`。
3. 在 GitHub Repository 页面选择 Add file → Upload files。
4. 把项目文件和文件夹上传，至少确保有：
   - `app.py`
   - `requirements.txt`
   - `.streamlit/config.toml`（可选配置，但建议保留）
   - `data/.gitkeep`
5. 不要上传 `.venv`、本地 `portfolio_demo.db`、`data/backups` 或任何 API Secret。
6. 点击 Commit changes。

注意：GitHub 网页上传对隐藏文件夹 `.streamlit` 的处理不够直观。如果无法上传它，可以先继续部署；Streamlit 会使用默认外观配置。也可以用 GitHub Desktop 上传完整解压文件夹。

## 3. 用 Streamlit Community Cloud 部署
1. 打开 https://share.streamlit.io/ 并用 GitHub 登录。
2. 点击 Create app。
3. 选择刚才的 Repository。
4. Branch 选择 `main`。
5. Main file path 填 `app.py`。
6. App URL 可以自选一个未被占用的短名称，例如 `product-intelligence-demo`。
7. 打开 Advanced settings；Python 选 3.13（如果列表没有 3.13，可先选 3.12）。当前应用的依赖写在 `requirements.txt`。
8. 这版没有需要填写的 API Secrets。点击 Deploy。

## 4. 部署成功后
Streamlit 会生成类似 `https://your-app-name.streamlit.app` 的网址。打开网址检查 Overview、Translation、Matching、Product Creation、QC & Insights 和 Ready for Use 页面。

## 5. 重要限制（当前 v1.4）
- 该版本以 SQLite 本地文件保存操作记录。Data Intake 支持 CSV / Excel 批次导入、Pending / Processing / Completed / Failed 状态、重复来源跳过及失败记录重试。Streamlit Community Cloud 不保证本地文件持久保存；重启、重新部署或平台维护后，用户现场新增的资料、Dictionary 审核和操作记录可能消失。
- 预载的 Portfolio Demo 数据会在应用重新初始化时重新建立。
- 适合展示流程与样本数据；如果要长期保存真实爬取记录和人工审核结果，需要之后改接托管数据库（例如 PostgreSQL / Supabase）。
- 公开 Repository 会公开源代码；不要把密码、App Secret、个人资料或真实客户资料提交到 GitHub。
- Taobao/Lazada Live Crawl 不保证在云端成功；应使用获准的来源，并遵守各网站条款。
