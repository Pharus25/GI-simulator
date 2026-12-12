# 爱可菲的实验厨房

模拟器的网页界面。模拟在用户自己的浏览器里进行：Pyodide 在 Web Worker 中运行本仓库的 Python 代码，不需要后端。

## 开发

```bash
npm install
PYTHON=~/miniconda3/envs/py312/bin/python npm run py   # 打包 wheel、游戏数据和角色目录到 public/py/
npm run dev
```

改了 `src/gi_simulator/` 下的 Python 代码或 genshindb 数据后，重新运行 `npm run py` 再刷新页面。

## 测试与构建

```bash
npm test          # 手法文本解析等前端单元测试
npm run build     # 类型检查并输出到 dist/
npm run preview   # 本地预览 dist/
```

`dist/` 是纯静态文件（含 `py/` 下的 wheel 和数据约 3.5 MB，`icons/` 下的图标约 1.1 MB），可以放到任意静态托管上，子路径也可以。Pyodide 运行时（约 10 MB）从 jsdelivr CDN 加载，Python 依赖 `enka` 由 micropip 从 PyPI 安装。

## 目录

- `src/engine/`：Worker 与主线程通信；Python 入口是 `gi_simulator.web`（`catalog`、`simulate`、`brief`（只返回汇总，换武器对比用）、`panels`）。
- `src/model/`：队伍、手法的数据结构；`script.ts` 是手法的文本写法（接近 gcsim）。`presets.ts` 管自动保存的草稿和分享链接，`library.ts` 管「我的配队」，两者分开存在浏览器的 localStorage 里；改了存储格式要兼容旧数据或提高 `library.ts` 的版本号。
- `src/components/`：队伍、手法、模拟、报告四块界面。
- `../scripts/build_web.py`：生成 `public/py/` 下的文件，并从 enka.network 下载已支持的角色、武器、圣遗物套装图标到 `public/icons/`，再从米游社下载模拟面板用的 4 张爱可菲表情（派蒙的画作第41弹）到 `public/icons/stickers/`、从 enka.network 下载爱可菲名片的两种尺寸到 `public/icons/banner/`（只补缺的，需要 Pillow；缺图时界面只显示文字）。
- `src/assets/stickers/`：日本麦当劳联动的 4 张红裙Q版爱可菲（欢迎卡、提示卡、搜不到时、报告盖章）。没有官方下载地址，是去掉水印和残留黑底后，按各自显示的尺寸从原图缩成 2 倍、3 倍并轻微锐化的 webp（`<名字>@2x.webp`、`@3x.webp`，页面用 `srcset` 按屏幕挑），随代码提交、由 Vite 打包。
