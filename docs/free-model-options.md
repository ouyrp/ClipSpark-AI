# ClipSpark AI 模型接入方案

## 推荐默认方案

### 1. 豆包 / 火山方舟

- 配置项：`AI_PROVIDER=doubao`
- 推荐模型：
  - 文本剪辑方案：`doubao-seed-2-0-lite-260428`
  - 关键帧视觉理解：`doubao-seed-2-0-lite-260428`
- 优点：国内访问稳定，火山方舟支持 OpenAI SDK 兼容调用，适合头条系模型优先的部署。
- 适合：优先打通 MVP、稳定生成剪辑计划和关键帧视觉摘要。
- 注意：需要配置 `DOUBAO_API_KEY`。如果火山方舟控制台使用推理接入点，模型配置也可以填接入点 ID。

### 2. OpenAI 官方 API

- 配置项：`AI_PROVIDER=openai`
- 推荐模型：
  - 文本剪辑方案：`gpt-4o-mini`
  - 关键帧视觉理解：`gpt-4o-mini`
- 优点：官方接口稳定，和当前后端 OpenAI SDK 调用路径完全一致。
- 适合：稳定生成剪辑计划和视觉摘要。
- 注意：需要配置 `OPENAI_API_KEY`，生产可按质量和成本再调整具体模型。

## 免费/本地备选方案

### 3. Gemini API 免费层

- 配置项：`AI_PROVIDER=gemini`
- 推荐模型：
  - 文本剪辑方案：`gemini-2.5-flash-lite`
  - 关键帧视觉理解：`gemini-2.5-flash`
- 优点：官方支持图片、视频、音频等多模态输入；免费层支持 text/image/video 输入输出 token。
- 适合：视频理解、关键帧分析、字幕/标题/剪辑策略生成。
- 注意：免费层内容可能用于产品改进；生产环境建议升级付费层。

### 4. OpenRouter Free Router

- 配置项：`AI_PROVIDER=openrouter_free`
- 推荐模型：`openrouter/free`
- 优点：自动路由到当前可用免费模型，支持低成本试验。
- 适合：文本剪辑方案、部分视觉分析备选。
- 注意：免费模型可用性、延迟、结构化输出能力会变化，不建议作为唯一生产链路。

### 5. 本地 Ollama

- 配置项：`AI_PROVIDER=ollama`
- 推荐模型：
  - 文本：`qwen2.5:7b`
  - 视觉：`qwen2.5vl:7b`
- 优点：无云端 API 费用，素材不出本机。
- 适合：离线开发、隐私敏感素材、演示环境。
- 注意：需要本机显存/内存，模型质量和速度取决于机器性能。

## 保留但不默认

### 6. 百炼普通 API

- 配置项：`AI_PROVIDER=bailian`
- 要求：使用普通 DashScope API Key，通常是 `sk-...`。
- 注意：`sk-sp-...` 是 Coding Plan 专属 Key，和百炼通用 API Base URL 不互通，不适合当前后端调用。

## 第一阶段落地策略

1. 默认使用豆包/火山方舟：先走国内访问更稳定的头条系模型。
2. OpenAI/Gemini 作为外部模型备选：当需要对比质量时切换。
3. OpenRouter 作为免费兜底：当 key 没配或额度不足时，可切到免费路由。
4. Ollama 作为本地兜底：后续可做“隐私模式”。
5. 每次生成都记录 `ai_provider` 和 `ai_model`，方便后续对比出片质量。

## 环境变量示例

```env
AI_PROVIDER=doubao
DOUBAO_API_KEY=your_volcengine_ark_api_key
DOUBAO_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
DOUBAO_TEXT_MODEL=doubao-seed-2-0-lite-260428
DOUBAO_VISION_MODEL=doubao-seed-2-0-lite-260428

OPENAI_API_KEY=your_openai_api_key
OPENAI_TEXT_MODEL=gpt-4o-mini
OPENAI_VISION_MODEL=gpt-4o-mini

GEMINI_API_KEY=your_gemini_api_key
GEMINI_TEXT_MODEL=gemini-2.5-flash-lite
GEMINI_VISION_MODEL=gemini-2.5-flash

OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_TEXT_MODEL=openrouter/free
OPENROUTER_VISION_MODEL=openrouter/free

OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_TEXT_MODEL=qwen2.5:7b
OLLAMA_VISION_MODEL=qwen2.5vl:7b
```
