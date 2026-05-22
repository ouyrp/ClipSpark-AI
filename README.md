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
- 生成结果和作品页支持失败重试/重新渲染预览
- 封面生成、成片下载、渲染任务状态查看
- 关键帧抽取、视觉模型分析、可插拔 ASR 状态
- 素材分析页展示关键帧、视觉场景、ASR 状态、音频提取信息，并可直接把分析素材带回生成页
- 素材源清单、Pexels 搜索入口和外部素材入库
- 本地音乐库扫描：`storage/videos` 中的 mp3/m4a/wav/aac/flac/ogg 可搜索、筛选并加入项目，同名 lrc 会作为歌词字幕时间轴，ncm 会标记为需合法转换
- 作品页支持将历史/导入素材重新作为生成素材
- 生成页支持上传辅助素材：视频作为 B-roll，音频作为 BGM/音效，图片作为贴片叠加
- 同项目多视频素材会自动作为 B-roll 画中画叠加到主素材成片
- Freesound 音效搜索入口，支持 CC0/CC BY 过滤提示
- 同项目音频素材会自动低音量混入成片，原视频背景音保持静音
- 外部 BGM 会按方案风格做轻量匹配：热血、伤感雪景、喜庆等方案优先选择更贴合的本地音乐
- 渲染任务已支持 FastAPI BackgroundTasks，Celery worker 也可执行同一套 FFmpeg 渲染逻辑
- `/api/health/config` 可查看 AI、ASR、Pexels、Freesound 等运行配置状态
- `/api/health/ai-test` 可真实调用当前文本模型，确认 AI 不是仅配置而是可返回结果
- `/api/health/vision-test` 可真实调用当前视觉模型，确认关键帧视觉理解是否可用
- `/api/health/asr-test` 可创建测试音频并检查 ASR/音频提取链路
- 每条生成结果会标记 AI 来源：真实模型、部分兜底或本地兜底
- 本地音乐若存在同名 `.lrc`，会记录歌词时间轴并在预览视频中叠加歌词字幕
- 项目和素材删除管理
- 生成结果喜欢/采用/不喜欢反馈，反哺后续风格推荐

下一步建议接入：

- 百炼 Paraformer 或 OpenAI Whisper 的稳定 ASR 生产配置
- Celery/Redis 渲染队列
- OSS 存储
- Mixkit 素材下载入库和授权过滤
