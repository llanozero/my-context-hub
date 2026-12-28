# My Context Hub（极简上下文库 + GitHub Pages 展示）

零 API 密钥、零服务器成本的极简配置：
- `sources.yaml`：填入你想跟踪的来源 GitHub 仓库；
- `context/`：放入你在本机用网页版模型调研后整理好的干净 Markdown 结论；
- `.github/workflows/update-pages.yml`：每天自动拉取来源仓库更新，或在你推送 `sources.yaml` / `context/` 时立刻刷新 `docs/`；
- `docs/`：GitHub Pages 静态看板，自带**一键复制干净上下文**按钮，随时反哺给网页版模型。

## 三步上线

1. 解压并推送到一个 **Public** GitHub 仓库（`main` 分支）。
2. 在 `Settings -> Actions -> General -> Workflow permissions` 勾选 **Read and write permissions**。
3. 在 `Settings -> Pages` 选择 `Deploy from a branch` -> `main` -> `/docs`，然后去 `Actions` 手动点一次 **Run workflow** 即可。
