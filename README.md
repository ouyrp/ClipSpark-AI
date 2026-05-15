# ClipSpark AI

AI 短视频剪辑工具 MVP。当前技术栈：

- 前端：Next.js + React + TypeScript
- 后端：Python + FastAPI
- AI：豆包/火山方舟优先，兼容 OpenAI/Gemini/OpenRouter/Ollama/百炼切换
- 视频处理：FFmpeg 本地渲染预览、封面和动态图文短片
- 存储：本地 `storage/`，生产可替换为 OSS

## 目录

```text
apps/web    Next.js 前端
apps/api    FastAPI 后端
docs        架构和技术方案
storage     本地开发存储目录
```

## 后端启动

```bash
cd apps/api
python -m venv .venv
source .venv/bin/activate
pip install .
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

健康检查：

```bash
curl http://localhost:8000/api/health
```

## 前端启动

```bash
cd apps/web
npm install
npm run dev
```

访问：

```text
http://localhost:3000
```

## 环境变量

后端读取 `apps/api/.env`。默认先走豆包/火山方舟：设置 `AI_PROVIDER=doubao` 和 `DOUBAO_API_KEY`；不要把 `.env` 提交到仓库。

可参考：

```text
apps/api/.env.example
apps/web/.env.example
```

## MVP 当前能力

- 创建项目
- 上传视频素材
- 调用豆包/OpenAI/Gemini/OpenRouter/Ollama/百炼等兼容模型生成剪辑计划
- 返回 3 条短视频候选方案并渲染可预览 mp4
- 输入文字想法直接生成动态图文短视频
- 标题、字幕、模板、BGM 轻量编辑后异步重渲染
- 封面生成、成片下载、渲染任务状态查看
- 关键帧抽取、视觉模型分析、可插拔 ASR 状态
- 素材源清单、Pexels 搜索入口和外部素材入库
- 作品页支持将历史/导入素材重新作为生成素材
- 同项目多视频素材会自动作为 B-roll 画中画叠加到主素材成片
- Freesound 音效搜索入口，支持 CC0/CC BY 过滤提示
- 同项目音频素材会自动低音量混入成片，原视频背景音保持静音
- `/api/health/config` 可查看 AI、ASR、Pexels、Freesound 等运行配置状态
- 项目和素材删除管理
- 生成结果喜欢/采用/不喜欢反馈，反哺后续风格推荐

下一步建议接入：

- 百炼 Paraformer 或 OpenAI Whisper 的稳定 ASR 生产配置
- Celery/Redis 渲染队列
- OSS 存储
- Mixkit 素材下载入库和授权过滤
