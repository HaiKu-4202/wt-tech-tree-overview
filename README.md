# 战争雷霆研发计算器 · 全科技树

静态单页站点：`index.html` 为构建产物（`python build_final.py` 由 `index_template.html` + `data/merged.json` 生成）。

**在线地址**：https://haiku-4202.github.io/wt-tech-tree-overview/

- 响应式：手机 / 平板适配（顶栏双行、国家与分支横向滑动、详情面板抽屉 + 遮罩、按钮更大）
- 科技树 / 研发路径 / 目标装备研发点与银狮估算、可自选已研发载具
- 中英文自动检测与切换
- 顶栏「贡献」弹窗：AI 生成贡献名单与参考网站
- 10 个国家的背景：飘动国旗 + 4 张独立油画人物（`assets/figs/indiv/<nat>_<0-3>.png`，透明 PNG）
  - 页面内 🖼 弹窗可为单个槽位上传自定义图片（存本机 IndexedDB，覆盖内置图）

## 本地预览
直接打开 `index.html`，或 `python -m http.server`。

## 构建
```
python build_final.py          # index.html（引用 assets/ 下的图片）
python build_standalone.py     # index_standalone.html（图片全内嵌，单文件离线版，不入库）
```

## 部署
GitHub Pages：Branch `main` / root，需要 `index.html` 与 `assets/tt`、`assets/figs`、`assets/flag_*.gif`。
推送 `main` 后 Pages 会自动重新构建。
