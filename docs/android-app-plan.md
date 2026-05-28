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
- 项目详情：按项目聚合素材数量、音频数量、方案数量和渲染任务数量。
- 渲染队列：查看最近任务状态、进度、失败原因，并可从任务重试渲染。
- 发布动作：支持下载成片、下载封面、分享视频链接。
- 文件分享：支持先下载成片/封面到 App 私有目录，再通过系统分享面板分享文件。
- 保存到相册：成片保存到 `Movies/ClipSpark`，封面保存到 `Pictures/ClipSpark`，便于从发布 App 直接选取。
- 平台发布：支持将视频文件和平台文案唤起到抖音、小红书、B 站 App；未安装目标 App 时回退到系统分享面板。
- 发布记录：发布 App 被打开后写入后端发布记录，用于后续统计和复盘。
- 方案反馈：方案卡支持喜欢、采用、不喜欢，反馈会回写后端。
- 健康检查：可在 App 内测试后端连接和 ASR/AI 配置状态。
- 轻编辑：可修改标题、字幕时间轴、视觉模板、BGM 风格、具体 BGM 音频素材，并触发后端异步重渲染。
- 封面编辑：可单独修改封面标题并只重生成封面。
- 失败重试：历史方案可直接重新提交渲染任务。
- 系统通知：重渲染完成后发送本地通知。
- 通知权限：Android 13+ 首次打开时请求通知权限。
- API 地址可配置：模拟器默认 `http://10.0.2.2:8000/api`，真机可改为电脑局域网 IP。
- 本地草稿：保存 API 地址、创意表单、平台/基调、已选素材 URI 和最近一次生成结果。
- 模板套用：生成设置中可选择喜庆烟花、动漫弹幕、电影风、高能卡点、产品卖点等模板，App 会把 `template_id` 传给后端参与 AI 剪辑和特效/BGM 策略。
- 轻量设计系统：统一浅蓝品牌背景、圆角卡片、输入框、主次按钮、双列操作区、状态提示和标签样式。

## 技术选择

- 语言：Java
- UI：原生 Android View，先不引入 Compose/AndroidX，降低 Gradle 依赖复杂度
- 网络：`HttpURLConnection`
- JSON：Android 内置 `org.json`
- 构建：Gradle Wrapper + Android Gradle Plugin 7.2.2
- SDK：`compileSdk 32`，用于兼容当前本机 Gradle/AGP；后续升级 AGP 后再切到 35

## 当前模块

- `MainActivity`：页面入口、表单状态、用户动作编排。
- `UiKit`：原生 View 轻量设计系统，集中管理卡片、按钮、输入框、标签和主题色。
- `ClipSparkRepository`：生成、上传、历史作品、健康检查、编辑和渲染 API 编排。
- `ApiClient`：HTTP JSON、PATCH、multipart 上传。
- `PlanCardView`：单个方案卡片、编辑控件、下载/分享入口。
- `ProjectCardView`：项目聚合卡片，可进入项目方案和项目渲染任务。
- `RenderJobCardView`：渲染任务卡片，展示进度、失败原因和重试入口。
- `PublishPlatformCardView`：发布平台配置卡片，展示 App 分享或开放平台直发状态。
- `PlanEditUtils`：字幕时间轴、BGM 选项、模板到特效映射。
- `RenderJobPoller`：渲染任务轮询。
- `FileShareHelper`：下载、文件分享、渲染完成通知。
- `ShareFileProvider`：向系统分享面板暴露 App 私有文件。

## 后续迭代

1. 做项目详情二级页，展示素材明细、封面明细和导出记录。
2. 增加渲染队列实时刷新和任务取消入口。
3. 增加开放平台 OAuth 直发：移动端已接后端发布包接口，下一步在服务端补抖音和 B 站 OAuth 授权、上传和发布任务，小红书按开放能力和账号资质再接。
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
