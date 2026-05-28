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
apps/android 原生 Android App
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

## Android App

第一版 Android App 位于 `apps/android`，复用现有 FastAPI 后端，支持：

- 输入文字想法生成 3 条短视频方案
- 选择多个主视频素材并上传生成
- 查看标题、钩子、平台文案
- 打开后端生成的预览视频
- 刷新历史作品
- 下载成片/封面
- 分享视频链接
- 下载后直接分享成片/封面文件
- 测试后端连接状态
- 移动端轻编辑：标题、字幕时间轴、视觉模板、BGM 风格
- 移动端历史作品可选择具体音频素材作为 BGM
- 移动端可单独修改封面标题并只重生成封面
- 失败重试/重新渲染
- 重渲染完成系统通知

构建 debug APK：

```bash
npm run build:android
```

APK 输出：

```text
apps/android/app/build/outputs/apk/debug/app-debug.apk
```

模拟器访问本机后端默认使用：

```text
http://10.0.2.2:8000/api
```

真机调试时，把 App 首页里的 API 地址改成电脑局域网 IP，例如 `http://192.168.x.x:8000/api`。

## 环境变量

后端读取 `apps/api/.env`。默认先走豆包/火山方舟：设置 `AI_PROVIDER=doubao` 和 `DOUBAO_API_KEY`；不要把 `.env` 提交到仓库。

可参考：

```text
apps/api/.env.example
apps/web/.env.example
```

## MVP 当前能力

- 创建项目
- 上传一个或多个主视频素材
- 调用豆包/OpenAI/Gemini/OpenRouter/Ollama/百炼等兼容模型生成剪辑计划
- 返回 3 条短视频候选方案并渲染可预览 mp4
- 生成计划支持多片段时间线，渲染时会拼接开场钩子、高光补充和结尾记忆点
- 输入文字想法直接生成动态图文短视频
- 标题、逐句字幕时间轴、模板、BGM 轻量编辑后异步重渲染
- 生成结果和作品页支持失败重试/重新渲染预览
- 封面生成、封面单独下载、成片下载、渲染任务状态查看
- 关键帧抽取、视觉模型分析、可插拔 ASR 状态
- ASR 支持 OpenAI Whisper、公共回调式 Paraformer 预接入，以及可选本地 faster-whisper
- 素材分析页展示关键帧、视觉场景、ASR 状态、音频提取信息，并可直接把分析素材带回生成页
- 素材源清单、Pexels 搜索入口和外部素材入库
- 模板库已后端结构化管理，前端可加载模板的行业、特效组合和默认平台配置
- 本地音乐库扫描：`storage/videos` 中的 mp3/m4a/wav/aac/flac/ogg 可搜索、筛选并加入项目，同名 lrc 会作为歌词字幕时间轴，ncm 会标记为需合法转换
- 作品页支持将历史/导入素材重新作为生成素材
- 项目详情页集中展示素材、剪辑方案和渲染任务
- 生成页支持上传辅助素材：视频作为 B-roll，音频作为 BGM/音效，图片作为贴片叠加
- 生成页支持手动指定某个音频素材作为 BGM，也可继续使用 AI 自动匹配
- 每条剪辑方案会输出抖音、小红书、B 站、TikTok 的标题、标签和发布文案
- Android 端支持把成片和平台文案唤起到抖音、小红书、B 站 App 发布；后端提供 `/api/publish/platforms` 和 `/api/publish/edit-plans/{id}/{platform}` 发布包接口，为开放平台直发预留适配层
- 发布动作会写入发布记录，Android 方案卡支持喜欢、采用、不喜欢反馈，形成“生成 -> 编辑 -> 发布 -> 反馈”闭环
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
