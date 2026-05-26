# ClipSpark AI Android App 方案

## 定位

Android App 先作为 ClipSpark AI 的移动创作端，复用现有 FastAPI 后端完成 AI 理解、剪辑决策、FFmpeg 渲染和素材存储。手机端负责素材选择、任务发起、结果预览和发布前轻编辑。

这样做的好处是第一版上线快，手机端安装包轻，不需要在 Android 上直接集成 FFmpeg、Whisper 或大模型。

## 第一版 MVP

- 文字想法成片：输入创意，调用 `/api/text-generate`，返回 3 条方案。
- 多视频上传成片：从系统文件选择器选择多个视频，依次上传到 `/api/projects/{project_id}/assets`，再调用 `/api/projects/{project_id}/generate`。
- 结果展示：显示标题、钩子、风格、平台发布文案。
- 预览视频：通过系统播放器打开后端返回的 `preview_url`。
- 历史作品：读取最近项目和剪辑方案，移动端可回看已生成结果。
- 发布动作：支持下载成片、下载封面、分享视频链接。
- 文件分享：支持先下载成片/封面到 App 私有目录，再通过系统分享面板分享文件。
- 健康检查：可在 App 内测试后端连接和 ASR/AI 配置状态。
- 轻编辑：可修改标题、字幕时间轴、视觉模板、BGM 风格、具体 BGM 音频素材，并触发后端异步重渲染。
- 封面编辑：可单独修改封面标题并只重生成封面。
- 失败重试：历史方案可直接重新提交渲染任务。
- 系统通知：重渲染完成后发送本地通知。
- 通知权限：Android 13+ 首次打开时请求通知权限。
- API 地址可配置：模拟器默认 `http://10.0.2.2:8000/api`，真机可改为电脑局域网 IP。
- 本地草稿：保存 API 地址、创意表单、平台/基调、已选素材 URI 和最近一次生成结果。

## 技术选择

- 语言：Java
- UI：原生 Android View，先不引入 Compose/AndroidX，降低 Gradle 依赖复杂度
- 网络：`HttpURLConnection`
- JSON：Android 内置 `org.json`
- 构建：Gradle Wrapper + Android Gradle Plugin 7.2.2
- SDK：`compileSdk 32`，用于兼容当前本机 Gradle/AGP；后续升级 AGP 后再切到 35

## 当前模块

- `MainActivity`：页面入口、表单状态、用户动作编排。
- `ClipSparkRepository`：生成、上传、历史作品、健康检查、编辑和渲染 API 编排。
- `ApiClient`：HTTP JSON、PATCH、multipart 上传。
- `PlanCardView`：单个方案卡片、编辑控件、下载/分享入口。
- `PlanEditUtils`：字幕时间轴、BGM 选项、模板到特效映射。
- `RenderJobPoller`：渲染任务轮询。
- `FileShareHelper`：下载、文件分享、渲染完成通知。
- `ShareFileProvider`：向系统分享面板暴露 App 私有文件。

## 后续迭代

1. 做项目详情页，按项目聚合方案、素材、封面和导出记录。
2. 支持下载成片到相册，并调用系统分享面板发布文件。
3. 增加渲染队列页，展示多个任务的进度、失败原因和重试入口。
4. 增加账号/团队空间，区分个人历史作品和团队素材库。
5. 升级到 Kotlin + Jetpack Compose，做更完整的移动端交互。
6. 如果要离线能力，再评估移动端 FFmpeg、Whisper.cpp 或 MediaPipe。

## 构建

```bash
npm run build:android
```

输出：

```text
apps/android/app/build/outputs/apk/debug/app-debug.apk
```
