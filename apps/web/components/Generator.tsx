"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  AiTestResult,
  AsrTestResult,
  Asset,
  AssetSource,
  EditPlan,
  HealthConfig,
  Project,
  RenderJob,
  SourceSearchResult,
  TemplatePreset,
  VisionTestResult,
  analyzeAsset,
  createFeedback,
  createProject,
  deleteAsset,
  deleteProject,
  editPlanCoverDownloadUrl,
  editPlanDownloadUrl,
  generateFromText,
  generatePlans,
  getConfigStatus,
  getRenderJob,
  importLocalMusic,
  importSourceAsset,
  listAssetSources,
  listAssets,
  listEditPlans,
  listLocalMusic,
  listProjects,
  listRenderJobs,
  listTemplatePresets,
  rerenderEditPlan,
  rerenderEditPlanAsync,
  searchAssetSources,
  testAiProvider,
  testAsrProvider,
  testVisionProvider,
  updateEditPlan,
  uploadAsset,
} from "../lib/api";

type Step = "idle" | "creating" | "uploading" | "generating" | "done" | "error";
type View = "create" | "templates" | "analysis" | "works" | "project" | "cover" | "viral" | "talking" | "sales";

const fallbackTemplates: TemplatePreset[] = [
  {
    id: "cinematic",
    name: "电影风短片",
    tone: "cinematic",
    platform: "douyin",
    ratio: "9:16",
    goal: "剪出有电影质感的品牌短片，保留情绪铺垫、慢切和氛围字幕。",
    tags: ["电影感", "胶片颗粒", "氛围 BGM"],
  },
  {
    id: "anime",
    name: "动漫弹幕风",
    tone: "anime",
    platform: "douyin",
    ratio: "9:16",
    goal: "剪出节奏轻快的动漫风短片，加入弹出字幕、速度线和活力 BGM。",
    tags: ["动漫风", "弹出字幕", "速度线"],
  },
  {
    id: "festival",
    name: "喜庆烟花版",
    tone: "festival",
    platform: "kuaishou",
    ratio: "9:16",
    goal: "剪出热闹喜庆的活动短片，强调开场冲击、烟花特效和高亮标题。",
    tags: ["烟花", "闪光转场", "热闹"],
  },
  {
    id: "high_energy",
    name: "高能卡点版",
    tone: "high_energy",
    platform: "tiktok",
    ratio: "9:16",
    goal: "剪出高能卡点短片，把高光片段前置，强化节奏闪白和鼓点转场。",
    tags: ["卡点", "闪白", "快节奏"],
  },
  {
    id: "clean_product",
    name: "产品卖点版",
    tone: "clean_product",
    platform: "xiaohongshu",
    ratio: "9:16",
    goal: "剪出干净清爽的产品种草短片，突出卖点、字幕层级和封面可读性。",
    tags: ["产品", "种草", "清爽"],
  },
];

const workflowModules = {
  viral: {
    eyebrow: "viral cutter",
    title: "爆款拆条",
    description: "把长视频拆成多个高开场、高冲突、高完播潜力的短片方向，适合访谈、直播、课程和活动素材。",
    projectName: "爆款拆条项目",
    tone: "high_energy",
    platform: "douyin",
    ratio: "9:16",
    goal: "从长视频里拆出 3 条爆款潜力短片：前三秒强钩子、冲突或结果前置、节奏快、字幕关键词突出。",
    cards: [
      ["痛点前置", "先把用户最关心的问题放在 0-3 秒，制造继续看的理由。"],
      ["结果先给", "先展示结论、成果或反差，再回到过程片段。"],
      ["高光连剪", "优先选择表情、动作、转折和信息密度高的片段。"],
    ],
  },
  talking: {
    eyebrow: "talking package",
    title: "口播包装",
    description: "面向口播、知识分享、课程讲解，把内容包装成标题清晰、字幕好读、节奏稳定的短片。",
    projectName: "口播包装项目",
    tone: "clean_product",
    platform: "xiaohongshu",
    ratio: "9:16",
    goal: "把口播视频包装成清晰易懂的短片：保留核心观点，生成大标题、分段字幕、关键词高亮和温和 BGM。",
    cards: [
      ["观点标题", "自动提炼一句主标题，让观众一眼知道这条讲什么。"],
      ["字幕分层", "短句字幕叠加关键词，让口播信息更容易扫读。"],
      ["停顿优化", "减少无效等待，保留自然语气和重点停顿。"],
    ],
  },
  sales: {
    eyebrow: "commerce clip",
    title: "带货短片",
    description: "适合产品介绍、探店、种草和直播切片，强调卖点、场景、价格/行动引导和封面可读性。",
    projectName: "带货短片项目",
    tone: "clean_product",
    platform: "xiaohongshu",
    ratio: "9:16",
    goal: "剪出 3 条带货短片：突出产品卖点、使用场景、信任背书和行动引导，封面标题要清楚可读。",
    cards: [
      ["卖点提纯", "从素材里提炼 1-2 个最容易转化的核心卖点。"],
      ["场景证明", "优先选择展示使用过程、对比效果和真实反馈的画面。"],
      ["转化结尾", "结尾补上收藏、咨询、下单或进店的轻量行动引导。"],
    ],
  },
} as const;

export function Generator() {
  const [view, setView] = useState<View>("create");
  const [projectName, setProjectName] = useState("我的第一条 AI 剪辑项目");
  const [targetPlatform, setTargetPlatform] = useState("douyin");
  const [aspectRatio, setAspectRatio] = useState("9:16");
  const [creativeTone, setCreativeTone] = useState("auto");
  const [selectedTemplateId, setSelectedTemplateId] = useState("");
  const [aiProvider, setAiProvider] = useState("doubao");
  const [userGoal, setUserGoal] = useState("根据上传素材生成 3 条不同风格短片：素材匹配风、动漫风、季节氛围风。");
  const [ideaText, setIdeaText] = useState("做一条 AI 获客销售系统的短视频，突出自动找客户、自动跟进、提升成交效率。");
  const [files, setFiles] = useState<File[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [supplementalFile, setSupplementalFile] = useState<File | null>(null);
  const [selectedBgmAssetId, setSelectedBgmAssetId] = useState("");
  const [analysisFile, setAnalysisFile] = useState<File | null>(null);
  const [analysisResult, setAnalysisResult] = useState<Record<string, any> | null>(null);
  const [step, setStep] = useState<Step>("idle");
  const [error, setError] = useState("");
  const [project, setProject] = useState<Project | null>(null);
  const [asset, setAsset] = useState<Asset | null>(null);
  const [plans, setPlans] = useState<EditPlan[]>([]);
  const [editingId, setEditingId] = useState("");
  const [editError, setEditError] = useState("");
  const [libraryProjects, setLibraryProjects] = useState<Project[]>([]);
  const [libraryAssets, setLibraryAssets] = useState<Record<string, Asset[]>>({});
  const [libraryPlans, setLibraryPlans] = useState<EditPlan[]>([]);
  const [libraryRenderJobs, setLibraryRenderJobs] = useState<RenderJob[]>([]);
  const [libraryLoading, setLibraryLoading] = useState(false);
  const [selectedCoverPlanId, setSelectedCoverPlanId] = useState("");
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [coverTitle, setCoverTitle] = useState("");
  const [assetSources, setAssetSources] = useState<AssetSource[]>([]);
  const [templatePresets, setTemplatePresets] = useState<TemplatePreset[]>(fallbackTemplates);
  const [sourceQuery, setSourceQuery] = useState("AI sales background");
  const [sourceProvider, setSourceProvider] = useState("pexels");
  const [sourceKind, setSourceKind] = useState("videos");
  const [sourceUsableOnly, setSourceUsableOnly] = useState(true);
  const [sourceSearch, setSourceSearch] = useState<SourceSearchResult | null>(null);
  const [sourceLoading, setSourceLoading] = useState(false);
  const [sourceSavingId, setSourceSavingId] = useState("");
  const [feedbackSavingId, setFeedbackSavingId] = useState("");
  const [configStatus, setConfigStatus] = useState<HealthConfig | null>(null);
  const [aiTest, setAiTest] = useState<AiTestResult | null>(null);
  const [aiTesting, setAiTesting] = useState(false);
  const [visionTest, setVisionTest] = useState<VisionTestResult | null>(null);
  const [visionTesting, setVisionTesting] = useState(false);
  const [asrTest, setAsrTest] = useState<AsrTestResult | null>(null);
  const [asrTesting, setAsrTesting] = useState(false);

  const allPlans = useMemo(() => [...plans, ...libraryPlans], [plans, libraryPlans]);
  const selectedCoverPlan = allPlans.find((item) => item.id === selectedCoverPlanId) ?? allPlans[0];
  const currentProjectAssets = project ? libraryAssets[project.id] ?? [] : [];
  const currentProjectAudioAssets = currentProjectAssets.filter((item) => item.type === "audio" || item.type === "source_audio");

  useEffect(() => {
    void refreshConfigStatus();
  }, []);

  useEffect(() => {
    if ((view === "works" || view === "project" || view === "cover") && libraryProjects.length === 0) {
      void refreshLibrary();
    }
    if (view === "templates" && assetSources.length === 0) {
      void refreshAssetSources();
    }
  }, [view]);

  useEffect(() => {
    if (selectedCoverPlan && !selectedCoverPlanId) {
      setSelectedCoverPlanId(selectedCoverPlan.id);
      setCoverTitle(String(selectedCoverPlan.plan.title ?? selectedCoverPlan.plan.cover?.title ?? ""));
    }
  }, [selectedCoverPlan, selectedCoverPlanId]);

  async function refreshConfigStatus() {
    try {
      setConfigStatus(await getConfigStatus());
    } catch {
      setConfigStatus(null);
    }
  }

  async function runAiTest() {
    setAiTesting(true);
    setAiTest(null);
    try {
      setAiTest(await testAiProvider(aiProvider));
    } catch (err) {
      setAiTest({
        status: "failed",
        ai_provider: aiProvider,
        error: err instanceof Error ? err.message : "AI 自检失败",
      });
    } finally {
      setAiTesting(false);
    }
  }

  async function runVisionTest() {
    setVisionTesting(true);
    setVisionTest(null);
    try {
      setVisionTest(await testVisionProvider(aiProvider));
    } catch (err) {
      setVisionTest({
        status: "failed",
        ai_provider: aiProvider,
        error: err instanceof Error ? err.message : "视觉 AI 自检失败",
      });
    } finally {
      setVisionTesting(false);
    }
  }

  async function runAsrTest() {
    setAsrTesting(true);
    setAsrTest(null);
    try {
      setAsrTest(await testAsrProvider());
    } catch (err) {
      setAsrTest({
        status: "failed",
        error: err instanceof Error ? err.message : "ASR 自检失败",
      });
    } finally {
      setAsrTesting(false);
    }
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const uploadFiles = files.length ? files : file ? [file] : [];
    if (uploadFiles.length === 0 && !asset) {
      setError("请先选择一个或多个视频文件，或从素材库导入一个视频。");
      return;
    }

    setError("");
    setPlans([]);
    try {
      setStep("creating");
      const createdProject = project ?? (await createProject(projectName));
      setProject(createdProject);

      let selectedAsset = asset;
      let uploadedAssets: Asset[] = selectedAsset ? [selectedAsset] : [];
      if (uploadFiles.length > 0) {
        setStep("uploading");
        uploadedAssets = [];
        for (const item of uploadFiles) {
          uploadedAssets.push(await uploadAsset(createdProject.id, item));
        }
        selectedAsset = uploadedAssets.find(isVideoAsset) ?? null;
        if (selectedAsset) {
          setAsset(selectedAsset);
        }
      }
      if (!selectedAsset) {
        throw new Error("没有可用素材。");
      }
      if (!isVideoAsset(selectedAsset)) {
        throw new Error("主素材必须是视频。音频/图片会作为辅助素材参与 BGM、音效或后续素材库。");
      }

      setStep("generating");
      const generatedPlans = await generatePlans({
        projectId: createdProject.id,
        assetId: selectedAsset.id,
        assetIds: uploadedAssets.filter(isVideoAsset).map((item) => item.id),
        bgmAssetId: selectedBgmAssetId || undefined,
        targetPlatform,
        aspectRatio,
        versionCount: 3,
        userGoal,
        creativeTone,
        templateId: selectedTemplateId || undefined,
        aiProvider,
      });
      setPlans(generatedPlans);
      setFiles([]);
      setFile(null);
      setStep("done");
      await refreshLibrary();
    } catch (err) {
      setStep("error");
      setError(err instanceof Error ? err.message : "生成失败");
    }
  }

  async function generateIdeaVideo() {
    if (!ideaText.trim()) {
      setError("请先输入一个视频想法。");
      return;
    }

    setError("");
    setPlans([]);
    setAsset(null);
    try {
      setStep("generating");
      const generatedPlans = await generateFromText({
        idea: ideaText,
        projectName,
        targetPlatform,
        aspectRatio,
        versionCount: 3,
        creativeTone,
        templateId: selectedTemplateId || undefined,
        aiProvider,
      });
      if (generatedPlans[0]) {
        setProject({
          id: generatedPlans[0].project_id,
          name: projectName,
          status: "planned",
          created_at: "",
          updated_at: "",
        });
      }
      setPlans(generatedPlans);
      setStep("done");
      await refreshLibrary();
    } catch (err) {
      setStep("error");
      setError(err instanceof Error ? err.message : "文字生成视频失败");
    }
  }

  async function uploadSupplementalAsset() {
    if (!supplementalFile) {
      setError("请先选择一个辅助素材。");
      return;
    }
    setError("");
    try {
      setStep("creating");
      const targetProject = project ?? (await createProject(projectName || "素材增强项目"));
      setProject(targetProject);
      setStep("uploading");
      const uploaded = await uploadAsset(targetProject.id, supplementalFile);
      if (isVideoAsset(uploaded)) {
        setAsset(uploaded);
        setFile(null);
        setFiles([]);
      }
      if (uploaded.type === "audio" || uploaded.type === "source_audio") {
        setSelectedBgmAssetId(uploaded.id);
      }
      setSupplementalFile(null);
      setStep("done");
      await refreshLibrary();
    } catch (err) {
      setStep("error");
      setError(err instanceof Error ? err.message : "辅助素材上传失败");
    }
  }

  async function runAnalysis(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!analysisFile) {
      setError("请先选择一个要分析的视频文件。");
      return;
    }
    setError("");
    setAnalysisResult(null);
    try {
      setStep("creating");
      const createdProject = await createProject(`素材分析 - ${analysisFile.name}`);
      setProject(createdProject);
      setStep("uploading");
      const uploadedAsset = await uploadAsset(createdProject.id, analysisFile);
      setAsset(uploadedAsset);
      setStep("generating");
      const result = await analyzeAsset(createdProject.id, uploadedAsset.id, aiProvider);
      setAnalysisResult(result);
      setStep("done");
      await refreshLibrary();
    } catch (err) {
      setStep("error");
      setError(err instanceof Error ? err.message : "素材分析失败");
    }
  }

  async function refreshLibrary() {
    setLibraryLoading(true);
    try {
      const projects = await listProjects();
      setLibraryProjects(projects);
      const pairs = await Promise.all(
        projects.slice(0, 12).map(async (item) => {
          const [projectAssets, projectPlans, projectJobs] = await Promise.all([listAssets(item.id), listEditPlans(item.id), listRenderJobs(item.id)]);
          return { project: item, assets: projectAssets, plans: projectPlans, jobs: projectJobs };
        }),
      );
      setLibraryAssets(Object.fromEntries(pairs.map((item) => [item.project.id, item.assets])));
      setLibraryPlans(pairs.flatMap((item) => item.plans));
      setLibraryRenderJobs(pairs.flatMap((item) => item.jobs));
    } finally {
      setLibraryLoading(false);
    }
  }

  async function applyPlanEdit(item: EditPlan) {
    setEditingId(item.id);
    setEditError("");
    try {
      const updated = await updateEditPlan(item.id, {
        title: String(item.plan.title ?? ""),
        hook: String(item.plan.hook ?? ""),
        caption_lines: normalizeCaptionLines(item.plan.caption_lines),
        caption_segments: normalizeCaptionSegments(item.plan.caption_segments),
        visual_style: String(item.plan.visual_style ?? "vivid_pain_point"),
        effect_style: String(item.plan.effect_style ?? "vignette_focus"),
        bgm_style: String(item.plan.bgm?.style ?? "tech_pulse"),
        bgm_volume: Number(item.plan.bgm?.volume ?? 0.22),
      });
      replacePlan(updated);
      replaceLibraryPlan(updated);
      const jobStart = await rerenderEditPlanAsync(updated.id);
      const job = await waitForRenderJob(jobStart.job_id);
      await refreshLibrary();
      const [rendered] = await listEditPlans(updated.project_id).then((items) => items.filter((plan) => plan.id === updated.id));
      if (!rendered) {
        throw new Error(job.error_message || "重渲染完成，但未找到更新后的方案。");
      }
      replacePlan(rendered);
      replaceLibraryPlan(rendered);
      if (rendered.status === "render_failed" || job.status === "failed") {
        setEditError(String(rendered.plan.render_error ?? job.error_message ?? "重渲染失败"));
      }
    } catch (err) {
      setEditError(err instanceof Error ? err.message : "编辑失败");
    } finally {
      setEditingId("");
    }
  }

  async function retryPlanRender(item: EditPlan) {
    setEditingId(item.id);
    setEditError("");
    try {
      const jobStart = await rerenderEditPlanAsync(item.id);
      const job = await waitForRenderJob(jobStart.job_id);
      await refreshLibrary();
      const rendered = await listEditPlans(item.project_id).then((items) => items.find((plan) => plan.id === item.id));
      if (!rendered) {
        throw new Error(job.error_message || "重渲染完成，但未找到更新后的方案。");
      }
      replacePlan(rendered);
      replaceLibraryPlan(rendered);
      if (rendered.status === "render_failed" || job.status === "failed") {
        setEditError(String(rendered.plan.render_error ?? job.error_message ?? "重渲染失败"));
      }
    } catch (err) {
      setEditError(err instanceof Error ? err.message : "重渲染失败");
    } finally {
      setEditingId("");
    }
  }

  async function regenerateCover() {
    if (!selectedCoverPlan) return;
    setEditingId(selectedCoverPlan.id);
    setEditError("");
    try {
      const updated = await updateEditPlan(selectedCoverPlan.id, {
        title: coverTitle,
        hook: String(selectedCoverPlan.plan.hook ?? ""),
        caption_lines: normalizeCaptionLines(selectedCoverPlan.plan.caption_lines),
        caption_segments: normalizeCaptionSegments(selectedCoverPlan.plan.caption_segments),
        visual_style: String(selectedCoverPlan.plan.visual_style ?? "vivid_pain_point"),
        effect_style: String(selectedCoverPlan.plan.effect_style ?? "vignette_focus"),
        bgm_style: String(selectedCoverPlan.plan.bgm?.style ?? "tech_pulse"),
        bgm_volume: Number(selectedCoverPlan.plan.bgm?.volume ?? 0.22),
      });
      const rendered = await rerenderEditPlan(updated.id);
      replacePlan(rendered);
      replaceLibraryPlan(rendered);
    } catch (err) {
      setEditError(err instanceof Error ? err.message : "封面重生成失败");
    } finally {
      setEditingId("");
    }
  }

  async function waitForRenderJob(jobId: string) {
    for (let index = 0; index < 120; index += 1) {
      const job = await getRenderJob(jobId);
      setLibraryRenderJobs((current) => [job, ...current.filter((item) => item.id !== job.id)]);
      if (job.status === "succeeded" || job.status === "failed") {
        return job;
      }
      await new Promise((resolve) => window.setTimeout(resolve, 1500));
    }
    throw new Error("渲染任务超时，请稍后刷新作品页查看。");
  }

  async function refreshAssetSources() {
    setSourceLoading(true);
    try {
      const [sources, localMusic, remoteTemplates] = await Promise.all([listAssetSources(), listLocalMusic("", sourceUsableOnly), listTemplatePresets()]);
      setAssetSources(sources);
      setSourceSearch(localMusic);
      if (remoteTemplates.length > 0) {
        setTemplatePresets(remoteTemplates);
      }
    } finally {
      setSourceLoading(false);
    }
  }

  async function runSourceSearch() {
    setSourceLoading(true);
    try {
      if (sourceProvider === "local_music") {
        setSourceSearch(await listLocalMusic(sourceQuery, sourceUsableOnly));
      } else {
        setSourceSearch(await searchAssetSources(sourceQuery, sourceKind, sourceProvider));
      }
    } catch (err) {
      setSourceSearch({ source: sourceProvider, status: "failed", items: [], error: err instanceof Error ? err.message : "素材搜索失败" });
    } finally {
      setSourceLoading(false);
    }
  }

  async function saveSourceAsset(item: Record<string, any>) {
    if (String(item.source ?? sourceSearch?.source) === "local_music") {
      await saveLocalMusicAsset(item);
      return;
    }
    const downloadUrl = String(item.download_url ?? "");
    if (!downloadUrl) {
      setError("这个素材没有可下载地址。");
      return;
    }
    setSourceSavingId(String(item.id ?? downloadUrl));
    setError("");
    try {
      const targetProject = project ?? (await createProject(projectName || "素材库项目"));
      setProject(targetProject);
      const itemType = String(item.type ?? "video");
      const extension = itemType === "image" ? "jpg" : itemType === "audio" ? "mp3" : "mp4";
      const imported = await importSourceAsset(targetProject.id, {
        download_url: downloadUrl,
        filename: `${sourceSearch?.source ?? "asset"}-${String(item.id ?? "asset")}.${extension}`,
        source: sourceSearch?.source ?? "pexels",
        source_url: String(item.source_url ?? ""),
        license: String(item.license ?? ""),
        author: String(item.author ?? ""),
        asset_type: itemType,
      });
      if (isVideoAsset(imported)) {
        setAsset(imported);
        setFile(null);
      }
      setView("create");
      await refreshLibrary();
    } catch (err) {
      setError(err instanceof Error ? err.message : "素材入库失败");
    } finally {
      setSourceSavingId("");
    }
  }

  async function saveLocalMusicAsset(item: Record<string, any>) {
    if (!item.usable) {
      setError(String(item.note ?? "这个本地音乐格式暂时不能直接使用。"));
      return;
    }
    const localPath = String(item.local_path ?? "");
    if (!localPath) {
      setError("这个本地音乐缺少路径信息。");
      return;
    }
    setSourceSavingId(String(item.id ?? localPath));
    setError("");
    try {
      const targetProject = project ?? (await createProject(projectName || "本地音乐素材项目"));
      setProject(targetProject);
      const imported = await importLocalMusic(targetProject.id, {
        local_path: localPath,
        filename: String(item.filename ?? item.name ?? "local-music"),
      });
      setSelectedBgmAssetId(imported.id);
      setView("create");
      await refreshLibrary();
    } catch (err) {
      setError(err instanceof Error ? err.message : "本地音乐入库失败");
    } finally {
      setSourceSavingId("");
    }
  }

  async function sendPlanFeedback(item: EditPlan, action: string) {
    setFeedbackSavingId(`${item.id}:${action}`);
    try {
      await createFeedback(item.id, action);
      await refreshLibrary();
    } catch (err) {
      setEditError(err instanceof Error ? err.message : "反馈保存失败");
    } finally {
      setFeedbackSavingId("");
    }
  }

  async function useAsset(projectItem: Project, assetItem: Asset) {
    setProject(projectItem);
    setProjectName(projectItem.name);
    if (isVideoAsset(assetItem)) {
      setAsset(assetItem);
    }
    setFile(null);
    setFiles([]);
    setView("create");
  }

  function openPlan(projectItem: Project, planItem: EditPlan) {
    setProject(projectItem);
    setProjectName(projectItem.name);
    setPlans((current) => {
      const others = current.filter((item) => item.id !== planItem.id);
      return [planItem, ...others];
    });
    const projectAssets = libraryAssets[projectItem.id] ?? [];
    const primaryAsset = projectAssets.find((item) => item.id === planItem.asset_id);
    setAsset(primaryAsset && isVideoAsset(primaryAsset) ? primaryAsset : null);
    setFile(null);
    setFiles([]);
    setView("create");
  }

  function openProjectDetail(projectItem: Project) {
    setSelectedProjectId(projectItem.id);
    setProject(projectItem);
    setProjectName(projectItem.name);
    setView("project");
  }

  async function removeAsset(projectId: string, assetId: string) {
    await deleteAsset(projectId, assetId);
    if (asset?.id === assetId) {
      setAsset(null);
    }
    await refreshLibrary();
  }

  async function removeProject(projectId: string) {
    await deleteProject(projectId);
    if (project?.id === projectId) {
      setProject(null);
      setAsset(null);
      setPlans([]);
    }
    await refreshLibrary();
  }

  function applyTemplate(template: TemplatePreset) {
    setSelectedTemplateId(template.id);
    setCreativeTone(template.tone);
    setTargetPlatform(template.platform);
    setAspectRatio(template.ratio);
    setUserGoal(template.goal);
    setView("create");
  }

  function selectTemplate(templateId: string) {
    setSelectedTemplateId(templateId);
    const template = templatePresets.find((item) => item.id === templateId);
    if (!template) {
      return;
    }
    setCreativeTone(template.tone);
    setTargetPlatform(template.platform);
    setAspectRatio(template.ratio);
    setUserGoal(template.goal);
  }

  function applyWorkflow(kind: keyof typeof workflowModules) {
    const workflow = workflowModules[kind];
    setSelectedTemplateId("");
    setProjectName(workflow.projectName);
    setCreativeTone(workflow.tone);
    setTargetPlatform(workflow.platform);
    setAspectRatio(workflow.ratio);
    setUserGoal(workflow.goal);
    setView("create");
  }

  function updateLocalPlan(id: string, updater: (plan: Record<string, any>) => Record<string, any>) {
    setPlans((current) => current.map((item) => (item.id === id ? { ...item, plan: updater({ ...item.plan }) } : item)));
    setLibraryPlans((current) => current.map((item) => (item.id === id ? { ...item, plan: updater({ ...item.plan }) } : item)));
  }

  function replacePlan(next: EditPlan) {
    setPlans((current) => current.map((item) => (item.id === next.id ? next : item)));
  }

  function replaceLibraryPlan(next: EditPlan) {
    setLibraryPlans((current) => current.map((item) => (item.id === next.id ? next : item)));
  }

  return (
    <>
      <header className="topbar">
        <div className="brand">ClipSpark AI</div>
        <nav className="nav">
          <button className={navClass(["create", "viral", "talking", "sales", "cover"].includes(view))} onClick={() => setView("create")}>AI 创作</button>
          <button className={navClass(view === "templates")} onClick={() => setView("templates")}>模板库</button>
          <button className={navClass(view === "analysis")} onClick={() => setView("analysis")}>素材分析</button>
          <button className={navClass(view === "works")} onClick={() => setView("works")}>作品</button>
        </nav>
        <button className="loginButton" onClick={() => void refreshLibrary()}>刷新</button>
      </header>
      <div className="subnav">
        <button className={subnavClass(view === "create")} onClick={() => setView("create")}>一键成片</button>
        <button className={subnavClass(view === "viral")} onClick={() => setView("viral")}>爆款拆条</button>
        <button className={subnavClass(view === "talking")} onClick={() => setView("talking")}>口播包装</button>
        <button className={subnavClass(view === "sales")} onClick={() => setView("sales")}>带货短片</button>
        <button className={subnavClass(view === "cover")} onClick={() => setView("cover")}>封面生成</button>
      </div>

      {view === "create" && renderCreate()}
      {view === "templates" && renderTemplates()}
      {view === "analysis" && renderAnalysis()}
      {view === "works" && renderWorks()}
      {view === "project" && renderProjectDetail()}
      {view === "cover" && renderCover()}
      {view === "viral" && renderWorkflow("viral")}
      {view === "talking" && renderWorkflow("talking")}
      {view === "sales" && renderWorkflow("sales")}
    </>
  );

  function renderCreate() {
    const isWorking = ["creating", "uploading", "generating"].includes(step);
    return (
      <main className="main">
        <section className="homeHero">
          <div className="heroCopy">
            <p className="eyebrow">AI video studio</p>
            <h1>输入想法或上传素材，生成 3 种风格短片</h1>
            <p className="introText">可以直接写一句创意生成动态图文视频，也可以上传长视频让 AI 理解画面后自动剪辑。</p>
            <div className="heroActions">
              <button className="button compactButton" type="button" onClick={() => setView("templates")}>选择模板</button>
              <button className="ghostButton" type="button" onClick={() => setView("analysis")}>先分析素材</button>
            </div>
          </div>
          <div className="heroBoard">
            <div className="heroMetric"><strong>3</strong><span>自动生成方案</span></div>
            <div className="heroMetric"><strong>9:16</strong><span>默认竖屏出片</span></div>
            <div className="heroMetric"><strong>AI</strong><span>视觉理解 + 策略</span></div>
            <ConfigStrip />
          </div>
        </section>

        <section className="panel generatorPanel">
          <div className="panelTitle"><span>生成设置</span><strong>01</strong></div>
          <form onSubmit={onSubmit}>
            <ProjectFormFields />
            <button className="button" disabled={isWorking} type="submit">{isWorking ? "生成中..." : asset && !file ? "用当前素材生成剪辑方案" : "上传并生成剪辑方案"}</button>
          </form>
          <button className="secondaryButton fullButton" disabled={isWorking} type="button" onClick={() => void generateIdeaVideo()}>
            {isWorking ? "生成中..." : "不上传素材，直接文字成片"}
          </button>
          <StatusBlock />
        </section>

        <section className="panel resultsPanel">
          <div className="panelTitle"><span>生成结果</span><strong>{plans.length || "待生成"}</strong></div>
          <div className="stack">
            {project && <ProjectSummary project={project} asset={asset} />}
            {plans.length === 0 && <EmptyWorkbench />}
            {plans.map((item, index) => <PlanCard item={item} index={index} key={item.id} editable />)}
          </div>
        </section>
      </main>
    );
  }

  function renderTemplates() {
    return (
      <main className="wideMain">
        <section className="intro">
          <p className="eyebrow">template library</p>
          <h1>模板库</h1>
          <p className="introText">选择一个剪辑基调，系统会回填平台、比例、风格目标和特效策略，再进入一键成片。</p>
        </section>
        <section className="templateGrid">
          {templatePresets.map((item) => (
            <article className="templateCard" key={item.id}>
              <div className={`templatePreview ${item.id}`} />
              <h3>{item.name}</h3>
              <p>{item.goal}</p>
              <p>{item.tags.map((tag) => <span className="pill" key={tag}>{tag}</span>)}</p>
              {Array.isArray(item.effect_bundle) && item.effect_bundle.length > 0 && <p className="muted">特效组合：{item.effect_bundle.join(" / ")}</p>}
              <button className="button" type="button" onClick={() => applyTemplate(item)}>套用模板</button>
            </article>
          ))}
        </section>
        <section className="panel sourcePanel">
          <div className="panelTitle"><span>开源/免费素材源</span><strong>{assetSources.length || "待加载"}</strong></div>
          <div className="sourceSearch">
            <input className="input" value={sourceQuery} onChange={(event) => setSourceQuery(event.target.value)} />
            <select className="select" value={sourceProvider} onChange={(event) => {
              setSourceProvider(event.target.value);
              setSourceKind(event.target.value === "freesound" || event.target.value === "local_music" ? "audio" : "videos");
            }}>
              <option value="local_music">本地音乐库</option>
              <option value="pexels">Pexels 视频/图片</option>
              <option value="freesound">Freesound 音效</option>
            </select>
            {sourceProvider === "local_music" && (
              <label className="inlineToggle">
                <input type="checkbox" checked={sourceUsableOnly} onChange={(event) => setSourceUsableOnly(event.target.checked)} />
                <span>只看可用音频</span>
              </label>
            )}
            <button className="button compactButton" type="button" onClick={() => void runSourceSearch()}>{sourceLoading ? "搜索中..." : "搜索素材"}</button>
          </div>
          {sourceSearch?.source === "local_music" && sourceSearch.summary && (
            <p className="muted">
              已匹配 {String(sourceSearch.summary.total_count ?? sourceSearch.items.length)} 首，其中可用 {String(sourceSearch.summary.usable_count ?? 0)} 首、歌词 {String(sourceSearch.summary.lyrics_count ?? 0)} 份，当前展示 {String(sourceSearch.summary.returned_count ?? sourceSearch.items.length)} 条。
            </p>
          )}
          {sourceSearch?.note && <p className="muted">{sourceSearch.note}</p>}
          {sourceSearch?.error && <p className="muted">{sourceSearch.error}</p>}
          {sourceSearch && !sourceLoading && sourceSearch.items.length === 0 && (
            <div className="emptyState">
              <strong>没有找到可加入的素材</strong>
              <span>{sourceSearch.source === "local_music" ? "可以换个关键词，或关闭“只看可用音频”查看需要转换的 ncm 文件。" : "可以换个关键词，或检查素材源 API Key 配置。"}</span>
            </div>
          )}
          {sourceSearch && sourceSearch.items.length > 0 && (
            <div className="sourceResultGrid">
              {sourceSearch.items.slice(0, 12).map((item) => (
                <div className="sourceItem" key={String(item.id)}>
                  {item.preview_url && <img src={String(item.preview_url)} alt={String(item.author ?? "素材预览")} />}
                  <strong>{String(item.name ?? item.type ?? "素材")}</strong>
                  <small>{String(item.extension ?? item.type ?? "素材")} · {String(item.license ?? "")}{item.has_lrc ? " · 含歌词" : ""}</small>
                  <span>{String(item.name ?? item.author ?? "Pexels")}</span>
                  {item.note && <span>{String(item.note)}</span>}
                  <div className="sourceActions">
                    {item.source_url && <a href={String(item.source_url)} target="_blank" rel="noreferrer">查看来源</a>}
                    <button className="miniButton" type="button" disabled={Boolean((!item.usable && sourceSearch.source === "local_music") || sourceSavingId === String(item.id ?? item.download_url))} onClick={() => void saveSourceAsset(item)}>
                      {sourceSavingId === String(item.id ?? item.download_url) ? "入库中..." : item.usable === false ? "需转换" : "加入素材库"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
          <div className="sourceList">
            {assetSources.map((source) => (
              <p className="muted" key={source.id}>
                <strong>{source.name}</strong> · {source.types.join(" / ")} · {source.license}
              </p>
            ))}
          </div>
        </section>
      </main>
    );
  }

  function renderWorkflow(kind: keyof typeof workflowModules) {
    const workflow = workflowModules[kind];
    return (
      <main className="main">
        <section className="intro">
          <p className="eyebrow">{workflow.eyebrow}</p>
          <h1>{workflow.title}</h1>
          <p className="introText">{workflow.description}</p>
          <div className="toneChips">{workflow.cards.map(([title]) => <span key={title}>{title}</span>)}</div>
        </section>

        <section className="panel generatorPanel">
          <div className="panelTitle"><span>{workflow.title}设置</span><strong>已实现</strong></div>
          <label className="field">
            <span className="label">推荐平台</span>
            <input className="input" value={platformLabel(workflow.platform)} readOnly />
          </label>
          <label className="field">
            <span className="label">推荐比例</span>
            <input className="input" value={workflow.ratio} readOnly />
          </label>
          <label className="field">
            <span className="label">策略目标</span>
            <textarea className="textarea" value={workflow.goal} readOnly />
          </label>
          <button className="button" type="button" onClick={() => applyWorkflow(kind)}>套用并去生成</button>
        </section>

        <section className="panel resultsPanel">
          <div className="panelTitle"><span>剪辑策略</span><strong>3 步</strong></div>
          <div className="templateGrid workflowGrid">
            {workflow.cards.map(([title, body], index) => (
              <article className="templateCard workflowCard" key={title}>
                <div className={`workflowNumber n${index + 1}`}>{index + 1}</div>
                <h3>{title}</h3>
                <p>{body}</p>
              </article>
            ))}
          </div>
          <div className="workflowAction">
            <button className="button compactButton" type="button" onClick={() => applyWorkflow(kind)}>使用这个流程</button>
          </div>
        </section>
      </main>
    );
  }

  function renderAnalysis() {
    return (
      <main className="main">
        <section className="intro">
          <p className="eyebrow">asset intelligence</p>
          <h1>素材分析</h1>
          <p className="introText">单独上传素材，查看基础信息、关键帧、视觉理解状态和适合的剪辑基调。</p>
        </section>
        <section className="panel generatorPanel">
          <div className="panelTitle"><span>上传分析</span><strong>02</strong></div>
          <form onSubmit={runAnalysis}>
            <label className="field">
              <span className="label">视频素材</span>
              <input className="input" type="file" accept="video/*" onChange={(event) => setAnalysisFile(event.target.files?.[0] ?? null)} />
            </label>
            <label className="field">
              <span className="label">AI 模型</span>
              <ModelSelect />
            </label>
            <button className="button" type="submit">开始分析</button>
          </form>
          <StatusBlock />
        </section>
        <section className="panel resultsPanel">
          <div className="panelTitle"><span>分析结果</span><strong>{analysisResult ? "完成" : "待分析"}</strong></div>
          {!analysisResult && <p className="muted">分析后会展示关键帧、视频元数据和视觉模型返回摘要。</p>}
          {analysisResult && (
            <div className="analysisGrid">
              <InfoRow label="文件" value={String(analysisResult.filename ?? "-")} />
              <InfoRow label="时长" value={`${analysisResult.duration_seconds ?? "-"} 秒`} />
              <InfoRow label="尺寸" value={`${analysisResult.width ?? "-"} x ${analysisResult.height ?? "-"}`} />
              <InfoRow label="帧率" value={String(analysisResult.fps ?? "-")} />
              <InfoRow label="视觉摘要" value={String(analysisResult.analysis?.summary ?? "-")} wide />
              <InfoRow label="ASR 状态" value={String(analysisResult.analysis?.audio?.status ?? "-")} />
              <InfoRow label="音频信息" value={analysisAudioInfo(analysisResult.analysis?.audio?.audio_info)} />
              <InfoRow label="推荐基调" value={analysisToneLabel(String(analysisResult.analysis?.vision?.recommended_tone ?? "-"))} />
              <InfoRow label="识别字幕" value={analysisAudioText(analysisResult.analysis?.audio)} wide />
              <div className="analysisSection">
                <strong>视觉场景</strong>
                {analysisScenes(analysisResult.analysis?.vision).length > 0 ? (
                  <div className="sceneList">
                    {analysisScenes(analysisResult.analysis?.vision).map((scene, index) => (
                      <span key={`${scene}-${index}`}>{scene}</span>
                    ))}
                  </div>
                ) : (
                  <p className="muted">视觉模型没有返回明确场景，系统会使用基础素材信息和本地策略生成剪辑。</p>
                )}
              </div>
              <div className="frameStrip">
                {Array.isArray(analysisResult.analysis?.frames) && analysisResult.analysis.frames.map((url: string) => (
                  <img src={url} alt="关键帧" key={url} />
                ))}
              </div>
              <div className="analysisActions">
                <button className="button compactButton" type="button" disabled={!asset || !isVideoAsset(asset)} onClick={() => setView("create")}>用这个素材生成短片</button>
                <button className="ghostButton" type="button" onClick={() => void runVisionTest()}>测试视觉模型</button>
              </div>
            </div>
          )}
        </section>
      </main>
    );
  }

  function renderWorks() {
    return (
      <main className="wideMain">
        <section className="intro">
          <p className="eyebrow">works</p>
          <h1>作品</h1>
          <p className="introText">查看最近项目、上传素材和已经渲染的短视频预览。</p>
          <button className="button compactButton" type="button" onClick={() => void refreshLibrary()}>{libraryLoading ? "刷新中..." : "刷新作品"}</button>
        </section>
        <section className="workGrid">
          {libraryProjects.length === 0 && <div className="panel emptyPanel">还没有项目。先去一键成片上传一个视频。</div>}
          {libraryProjects.map((item) => {
            const projectPlans = libraryPlans.filter((plan) => plan.project_id === item.id);
            const projectJobs = libraryRenderJobs.filter((job) => job.project_id === item.id);
            return (
              <article className="workCard" key={item.id}>
                <h3>{item.name}</h3>
                <p><span className="pill">{item.status}</span><span className="pill">{projectPlans.length} 个方案</span><span className="pill">{projectJobs.length} 个渲染任务</span></p>
                <button className="miniButton" type="button" onClick={() => openProjectDetail(item)}>项目详情</button>
                {(libraryAssets[item.id] ?? []).map((projectAsset) => (
                  <div className="assetRow" key={projectAsset.id}>
                    <span>{assetTypeLabel(projectAsset.type)} · {projectAsset.filename} · {projectAsset.duration_seconds ?? "-"}s</span>
                    <button className="miniButton" type="button" disabled={!isVideoAsset(projectAsset)} onClick={() => void useAsset(item, projectAsset)}>
                      {isVideoAsset(projectAsset) ? "用它生成" : "辅助素材"}
                    </button>
                    <button className="miniButton danger" type="button" onClick={() => void removeAsset(item.id, projectAsset.id)}>删除</button>
                  </div>
                ))}
                {projectJobs.slice(0, 3).map((job) => (
                  <p className="muted" key={job.id}>渲染：{renderJobLabel(job)} · {job.progress}%{job.error_message ? ` · ${job.error_message}` : ""}</p>
                ))}
                <div className="miniPreviewGrid">
                  {projectPlans.slice(0, 3).map((plan) => (
                    <MiniPreview
                      plan={plan}
                      key={plan.id}
                      isRendering={editingId === plan.id}
                      onOpen={() => openPlan(item, plan)}
                      onRetry={() => void retryPlanRender(plan)}
                    />
                  ))}
                </div>
                <button className="miniButton danger" type="button" onClick={() => void removeProject(item.id)}>删除项目</button>
              </article>
            );
          })}
        </section>
      </main>
    );
  }

  function renderProjectDetail() {
    const currentProject = libraryProjects.find((item) => item.id === selectedProjectId) ?? project;
    const projectAssets = currentProject ? libraryAssets[currentProject.id] ?? [] : [];
    const projectPlans = currentProject ? libraryPlans.filter((plan) => plan.project_id === currentProject.id) : [];
    const projectJobs = currentProject ? libraryRenderJobs.filter((job) => job.project_id === currentProject.id) : [];
    return (
      <main className="wideMain">
        <section className="intro">
          <p className="eyebrow">project desk</p>
          <h1>{currentProject?.name ?? "项目详情"}</h1>
          <p className="introText">集中查看项目素材、生成方案、渲染任务和可继续操作的剪辑入口。</p>
          <div className="heroActions">
            <button className="button compactButton" type="button" onClick={() => setView("create")}>继续生成</button>
            <button className="ghostButton" type="button" onClick={() => void refreshLibrary()}>刷新项目</button>
          </div>
        </section>
        {!currentProject && <section className="panel emptyPanel">请先从作品页选择一个项目。</section>}
        {currentProject && (
          <section className="projectDesk">
            <div className="panel">
              <div className="panelTitle"><span>素材</span><strong>{projectAssets.length}</strong></div>
              <div className="stackList">
                {projectAssets.map((projectAsset) => (
                  <div className="assetRow" key={projectAsset.id}>
                    <span>{assetTypeLabel(projectAsset.type)} · {projectAsset.filename} · {projectAsset.duration_seconds ?? "-"}s</span>
                    <button className="miniButton" type="button" disabled={!isVideoAsset(projectAsset)} onClick={() => void useAsset(currentProject, projectAsset)}>
                      {isVideoAsset(projectAsset) ? "用它生成" : "辅助素材"}
                    </button>
                    <button className="miniButton danger" type="button" onClick={() => void removeAsset(currentProject.id, projectAsset.id)}>删除</button>
                  </div>
                ))}
              </div>
            </div>
            <div className="panel">
              <div className="panelTitle"><span>渲染任务</span><strong>{projectJobs.length}</strong></div>
              <div className="stackList">
                {projectJobs.length === 0 && <p className="muted">暂无渲染任务。</p>}
                {projectJobs.map((job) => (
                  <p className="muted" key={job.id}>渲染：{renderJobLabel(job)} · {job.progress}%{job.error_message ? ` · ${job.error_message}` : ""}</p>
                ))}
              </div>
            </div>
            <div className="panel projectPlanPanel">
              <div className="panelTitle"><span>剪辑方案</span><strong>{projectPlans.length}</strong></div>
              <div className="stack">
                {projectPlans.length === 0 && <EmptyWorkbench />}
                {projectPlans.map((plan, index) => <PlanCard item={plan} index={index} key={plan.id} editable />)}
              </div>
            </div>
          </section>
        )}
      </main>
    );
  }

  function renderCover() {
    return (
      <main className="main">
        <section className="intro">
          <p className="eyebrow">cover studio</p>
          <h1>封面生成</h1>
          <p className="introText">选择一个已有剪辑方案，修改封面标题并重新渲染封面图和预览。</p>
        </section>
        <section className="panel generatorPanel">
          <div className="panelTitle"><span>封面设置</span><strong>04</strong></div>
          <label className="field">
            <span className="label">选择方案</span>
            <select
              className="select"
              value={selectedCoverPlan?.id ?? ""}
              onChange={(event) => {
                const next = allPlans.find((item) => item.id === event.target.value);
                setSelectedCoverPlanId(event.target.value);
                setCoverTitle(String(next?.plan.title ?? next?.plan.cover?.title ?? ""));
              }}
            >
              {allPlans.map((item) => <option value={item.id} key={item.id}>{String(item.plan.title ?? item.id)}</option>)}
            </select>
          </label>
          <label className="field">
            <span className="label">封面标题</span>
            <input className="input" value={coverTitle} onChange={(event) => setCoverTitle(event.target.value)} />
          </label>
          <button className="button" disabled={!selectedCoverPlan || editingId === selectedCoverPlan.id} onClick={() => void regenerateCover()}>
            {editingId === selectedCoverPlan?.id ? "生成中..." : "重新生成封面"}
          </button>
          {editError && <p className="muted">{editError}</p>}
        </section>
        <section className="panel resultsPanel">
          <div className="panelTitle"><span>封面预览</span><strong>{selectedCoverPlan ? "可编辑" : "暂无"}</strong></div>
          {!selectedCoverPlan && <p className="muted">先生成一个剪辑方案，或刷新作品后选择历史方案。</p>}
          {selectedCoverPlan && <PlanCard item={selectedCoverPlan} index={0} />}
        </section>
      </main>
    );
  }

  function ProjectFormFields() {
    return (
      <>
        <label className="field"><span className="label">项目名称</span><input className="input" value={projectName} onChange={(event) => setProjectName(event.target.value)} /></label>
        <label className="field">
          <span className="label">主视频素材（可多选）</span>
          <input className="input" type="file" accept="video/*" multiple onChange={(event) => {
            const nextFiles = Array.from(event.target.files ?? []);
            setFiles(nextFiles);
            setFile(nextFiles[0] ?? null);
          }} />
        </label>
        {files.length > 0 && <p className="muted">已选择 {files.length} 个主视频：{files.map((item) => item.name).join(" / ")}</p>}
        <label className="field">
          <span className="label">辅助素材（B-roll / BGM / 音效）</span>
          <input className="input" type="file" accept="video/*,audio/*,image/*" onChange={(event) => setSupplementalFile(event.target.files?.[0] ?? null)} />
        </label>
        <button className="secondaryButton fullButton" disabled={!supplementalFile || ["creating", "uploading", "generating"].includes(step)} type="button" onClick={() => void uploadSupplementalAsset()}>
          上传到当前项目素材库
        </button>
        <label className="field">
          <span className="label">指定 BGM</span>
          <select className="select" value={selectedBgmAssetId} onChange={(event) => setSelectedBgmAssetId(event.target.value)}>
            <option value="">AI 自动匹配 BGM</option>
            {currentProjectAudioAssets.map((item) => <option key={item.id} value={item.id}>{item.filename}</option>)}
          </select>
        </label>
        {currentProjectAudioAssets.length === 0 && <p className="muted">可先上传音频或在素材库导入本地音乐，再手动指定 BGM。</p>}
        <label className="field"><span className="label">目标平台</span><PlatformSelect /></label>
        <label className="field"><span className="label">画面比例</span><RatioSelect /></label>
        <label className="field"><span className="label">效果基调</span><ToneSelect /></label>
        <label className="field"><span className="label">剪辑模板</span><TemplateSelect /></label>
        <label className="field"><span className="label">AI 模型</span><ModelSelect /></label>
        <label className="field"><span className="label">文字想法成片</span><textarea className="textarea" value={ideaText} onChange={(event) => setIdeaText(event.target.value)} placeholder="例如：做一条喜庆开业活动短视频，要热闹、有烟花、适合抖音发布。" /></label>
        <label className="field"><span className="label">生成目标</span><textarea className="textarea" value={userGoal} onChange={(event) => setUserGoal(event.target.value)} /></label>
      </>
    );
  }

  function PlatformSelect() {
    return (
      <select className="select" value={targetPlatform} onChange={(event) => setTargetPlatform(event.target.value)}>
        <option value="douyin">抖音</option>
        <option value="xiaohongshu">小红书</option>
        <option value="bilibili">B 站</option>
        <option value="kuaishou">快手</option>
        <option value="tiktok">TikTok</option>
        <option value="youtube_shorts">YouTube Shorts</option>
      </select>
    );
  }

  function RatioSelect() {
    return (
      <select className="select" value={aspectRatio} onChange={(event) => setAspectRatio(event.target.value)}>
        <option value="9:16">9:16 竖屏</option>
        <option value="1:1">1:1 方形</option>
        <option value="16:9">16:9 横屏</option>
      </select>
    );
  }

  function ToneSelect() {
    return (
      <select className="select" value={creativeTone} onChange={(event) => setCreativeTone(event.target.value)}>
        <option value="auto">AI 自动三风格</option>
        <option value="festival">喜庆 / 动漫 / 季节三风格</option>
        <option value="cinematic">电影风</option>
        <option value="anime">动漫风</option>
        <option value="high_energy">高能卡点</option>
        <option value="clean_product">干净产品风</option>
      </select>
    );
  }

  function TemplateSelect() {
    return (
      <select className="select" value={selectedTemplateId} onChange={(event) => selectTemplate(event.target.value)}>
        <option value="">AI 自动套模板</option>
        {templatePresets.map((item) => (
          <option key={item.id} value={item.id}>{item.name}</option>
        ))}
      </select>
    );
  }

  function ModelSelect() {
    return (
      <select className="select" value={aiProvider} onChange={(event) => setAiProvider(event.target.value)}>
        <option value="doubao">豆包 / 火山方舟（默认）</option>
        <option value="openai">OpenAI 官方模型</option>
        <option value="gemini">Gemini Flash 免费层（推荐视频理解）</option>
        <option value="openrouter_free">OpenRouter 免费路由（备选）</option>
        <option value="ollama">本地 Ollama 多模态（无云端费用）</option>
        <option value="bailian">百炼普通 API（非 Coding Plan）</option>
      </select>
    );
  }

  function StatusBlock() {
    return (
      <>
        {step !== "idle" && <p className="muted">当前状态：<span className={step === "done" ? "status" : ""}>{stepLabel(step)}</span></p>}
        {error && <p className="muted">{error}</p>}
      </>
    );
  }

  function PlanCard({ item, index, editable = false }: { item: EditPlan; index: number; editable?: boolean }) {
    const isRendering = editingId === item.id;
    return (
      <article className="result">
        <div className="mediaPair">
          {typeof item.plan.cover_url === "string" && (
            <div className="coverFrame"><img className="coverImage" src={String(item.plan.cover_url)} alt={`方案 ${index + 1} 封面`} /><span className="mediaBadge">Cover</span></div>
          )}
          {typeof item.plan.preview_url === "string" && (
            <div className="previewFrame"><video className="previewVideo" controls preload="metadata" src={buildPreviewUrl(item.plan)} /><span className="durationBadge">{item.duration_seconds ?? item.plan.duration ?? "-"}s</span></div>
          )}
        </div>
        <h3>方案 {index + 1}：{String(item.plan.title ?? "未命名方案")}</h3>
        <p>{String(item.plan.hook ?? "暂无钩子文案")}</p>
        <p className="muted">时长：{item.duration_seconds ?? item.plan.duration ?? "-"} 秒</p>
        <p><span className="pill">{item.target_platform}</span><span className="pill">{item.aspect_ratio}</span><span className="pill">{["rendered_clip", "text_rendered_clip"].includes(String(item.plan.preview_type)) ? "已渲染预览" : item.status}</span></p>
        {item.plan.ai_trace && <p className="muted">AI 来源：{aiTraceLabel(item.plan.ai_trace)}</p>}
        <p className="muted">AI 风格：{String(item.plan.visual_style ?? "-")} / {String(item.plan.effect_style ?? "-")} / {String(item.plan.bgm?.style ?? "-")}</p>
        {item.plan.analysis_summary && <p className="muted">素材理解：{String(item.plan.analysis_summary)}</p>}
        {item.plan.strategy_note && <p className="muted">策略：{String(item.plan.strategy_note)}</p>}
        {item.plan.timeline_summary && <p className="muted">时间线：{String(item.plan.timeline_summary)}</p>}
        {item.plan.broll_asset && <p className="muted">叠加画面素材：{String(item.plan.broll_asset.filename ?? "-")}</p>}
        {item.plan.sfx_asset && <p className="muted">混入音频素材：{String(item.plan.sfx_asset.filename ?? "-")}{item.plan.sfx_asset.match_reason ? ` · ${String(item.plan.sfx_asset.match_reason)}` : ""}</p>}
        {item.plan.image_asset && <p className="muted">图片贴片素材：{String(item.plan.image_asset.filename ?? "-")}</p>}
        {Array.isArray(item.plan.music_lyric_lines) && item.plan.music_lyric_lines.length > 0 && <p className="muted">已识别本地歌词时间轴：{item.plan.music_lyric_lines.length} 行预览</p>}
        {Array.isArray(item.plan.render_features) && item.plan.render_features.length > 0 && (
          <p className="featureTags">{item.plan.render_features.map((feature: string) => <span key={feature}>{renderFeatureLabel(feature)}</span>)}</p>
        )}
        {item.plan.primary_assets && <p className="muted">多主素材：{(item.plan.primary_assets as Array<Record<string, any>>).map((primary) => String(primary.filename ?? "")).filter(Boolean).join(" / ")}</p>}
        {item.plan.render_error && <p className="muted">渲染错误：{String(item.plan.render_error)}</p>}
        <p className="muted">{String(item.plan.publish_copy?.caption ?? "")}</p>
        <PlatformExports plan={item.plan} />
        <div className="downloadRow">
          {typeof item.plan.preview_url === "string" && <a className="downloadButton" href={editPlanDownloadUrl(item.id)}>下载成片</a>}
          {typeof item.plan.cover_url === "string" && <a className="secondaryButton" href={editPlanCoverDownloadUrl(item.id)}>下载封面</a>}
        </div>
        <div className="feedbackBar">
          <button className="miniButton" disabled={feedbackSavingId === `${item.id}:like`} onClick={() => void sendPlanFeedback(item, "like")} type="button">喜欢</button>
          <button className="miniButton" disabled={feedbackSavingId === `${item.id}:use`} onClick={() => void sendPlanFeedback(item, "use")} type="button">采用</button>
          <button className="miniButton" disabled={feedbackSavingId === `${item.id}:dislike`} onClick={() => void sendPlanFeedback(item, "dislike")} type="button">不喜欢</button>
          <button className="miniButton" disabled={isRendering} onClick={() => void retryPlanRender(item)} type="button">{isRendering ? "渲染中..." : item.status === "render_failed" || item.plan.render_error ? "失败重试" : "重新渲染预览"}</button>
        </div>
        {editable && <PlanEditor item={item} />}
      </article>
    );
  }

  function PlanEditor({ item }: { item: EditPlan }) {
    return (
      <div className="editBox">
        <label className="field"><span className="label">标题修改</span><input className="input" value={String(item.plan.title ?? "")} onChange={(event) => updateLocalPlan(item.id, (plan) => ({ ...plan, title: event.target.value, cover: { ...(typeof plan.cover === "object" ? plan.cover : {}), title: event.target.value } }))} /></label>
        <label className="field"><span className="label">字幕轻量编辑</span><textarea className="textarea" value={normalizeCaptionLines(item.plan.caption_lines).join("\n")} onChange={(event) => updateLocalPlan(item.id, (plan) => ({ ...plan, caption_lines: event.target.value.split("\n") }))} /></label>
        <label className="field">
          <span className="label">逐句字幕时间轴（开始-结束 文案）</span>
          <textarea
            className="textarea"
            value={formatCaptionSegments(item.plan.caption_segments, item.plan.caption_lines)}
            onChange={(event) => updateLocalPlan(item.id, (plan) => ({ ...plan, caption_segments: parseCaptionSegments(event.target.value) }))}
            placeholder={"0.0-2.4 第一屏字幕\n2.4-5.0 第二屏字幕"}
          />
        </label>
        <div className="editGrid">
          <label className="field"><span className="label">模板选择</span><select className="select" value={String(item.plan.visual_style ?? "vivid_pain_point")} onChange={(event) => updateLocalPlan(item.id, (plan) => ({ ...plan, visual_style: event.target.value }))}>{visualOptions()}</select></label>
          <label className="field"><span className="label">BGM 配置</span><select className="select" value={String(item.plan.bgm?.style ?? "tech_pulse")} onChange={(event) => updateLocalPlan(item.id, (plan) => ({ ...plan, bgm: { ...(plan.bgm ?? {}), style: event.target.value } }))}>{bgmOptions()}</select></label>
        </div>
        <label className="field"><span className="label">BGM 音量：{Number(item.plan.bgm?.volume ?? 0.34).toFixed(2)}</span><input type="range" min="0" max="0.8" step="0.01" value={Number(item.plan.bgm?.volume ?? 0.34)} onChange={(event) => updateLocalPlan(item.id, (plan) => ({ ...plan, bgm: { ...(plan.bgm ?? {}), volume: Number(event.target.value) } }))} /></label>
        <button className="button" type="button" disabled={editingId === item.id} onClick={() => void applyPlanEdit(item)}>{editingId === item.id ? "重渲染中..." : "应用并重渲染"}</button>
        {editError && <p className="muted">{editError}</p>}
      </div>
    );
  }

  function ConfigStrip() {
    const aiReady = configStatus ? Object.entries(configStatus.providers).filter(([, ready]) => ready).map(([name]) => name) : [];
    const sourceReady = configStatus ? Object.entries(configStatus.asset_sources).filter(([, ready]) => ready).map(([name]) => name) : [];
    return (
      <div className="configStrip">
        <span>AI：{aiReady.length ? aiReady.join(" / ") : "本地兜底"}</span>
        <span>ASR：{configStatus?.asr.openai_whisper || configStatus?.asr.paraformer_public_callback || configStatus?.asr.local_faster_whisper ? "可用" : "未配置"}</span>
        <span>素材源：{sourceReady.length ? sourceReady.join(" / ") : "需配置 Key"}</span>
        <button className="miniButton" type="button" disabled={aiTesting} onClick={() => void runAiTest()}>{aiTesting ? "AI 自检中..." : "测试当前 AI"}</button>
        {aiTest && <span>自检：{aiTest.status === "succeeded" ? `成功 · ${aiTest.ai_provider}/${aiTest.ai_model ?? "-"}` : `失败 · ${aiTest.error ?? aiTest.status}`}</span>}
        <button className="miniButton" type="button" disabled={visionTesting} onClick={() => void runVisionTest()}>{visionTesting ? "视觉自检中..." : "测试视觉 AI"}</button>
        {visionTest && <span>视觉：{visionTest.status === "succeeded" ? `成功 · ${visionTest.ai_provider}/${visionTest.ai_model ?? "-"}` : `失败 · ${visionTest.error ?? visionTest.status}`}</span>}
        <button className="miniButton" type="button" disabled={asrTesting} onClick={() => void runAsrTest()}>{asrTesting ? "ASR 自检中..." : "测试 ASR"}</button>
        {asrTest && <span>ASR：{asrTest.status === "succeeded" ? `成功 · ${asrTest.provider ?? "-"} / ${asrTest.model ?? "-"}` : `${asrTest.status} · ${asrTest.note ?? asrTest.error ?? "-"}`}</span>}
      </div>
    );
  }
}

function ProjectSummary({ project, asset }: { project: Project; asset: Asset | null }) {
  return (
    <div className="result">
      <h3>{project.name}</h3>
      <p className="muted">项目 ID：{project.id}</p>
      {asset && <p className="muted">素材：{asset.filename} · {asset.duration_seconds ?? "-"}s</p>}
    </div>
  );
}

function EmptyWorkbench() {
  return (
    <div className="emptyWorkbench">
      <div className="timelineHeader">
        <strong>等待素材</strong>
        <span>上传后这里会生成 3 条不同风格的可预览短片</span>
      </div>
      <div className="mockPreviewRow">
        <div className="mockPhone"><span>素材匹配风</span></div>
        <div className="mockPhone"><span>动漫热血风</span></div>
        <div className="mockPhone"><span>季节氛围风</span></div>
      </div>
      <div className="timelineTracks">
        <span />
        <span />
        <span />
      </div>
    </div>
  );
}

function InfoRow({ label, value, wide = false }: { label: string; value: string; wide?: boolean }) {
  return <div className={wide ? "infoRow wide" : "infoRow"}><span>{label}</span><strong>{value}</strong></div>;
}

function analysisAudioText(audio: unknown) {
  if (!audio || typeof audio !== "object") {
    return "暂无识别字幕。";
  }
  const value = audio as Record<string, any>;
  const text = String(value.text ?? "").trim();
  if (text) {
    return text.slice(0, 220);
  }
  const note = String(value.note ?? value.error ?? "").trim();
  return note || "暂无识别字幕。";
}

function analysisAudioInfo(info: unknown) {
  if (!info || typeof info !== "object") {
    return "未提取到音频。";
  }
  const value = info as Record<string, any>;
  if (value.available === false) {
    return "未提取到音频。";
  }
  const duration = value.duration_seconds ? `${Number(value.duration_seconds).toFixed(1)}s` : "未知时长";
  const sampleRate = value.sample_rate ? `${value.sample_rate}Hz` : "未知采样率";
  const channels = value.channels ? `${value.channels} 声道` : "未知声道";
  const codec = value.codec ? String(value.codec) : "未知编码";
  return `${duration} · ${sampleRate} · ${channels} · ${codec}`;
}

function analysisScenes(vision: unknown) {
  if (!vision || typeof vision !== "object") {
    return [];
  }
  const scenes = (vision as Record<string, any>).scenes;
  if (!Array.isArray(scenes)) {
    return [];
  }
  return scenes
    .map((scene) => {
      if (typeof scene === "string") return scene;
      if (scene && typeof scene === "object") {
        const value = scene as Record<string, any>;
        return String(value.description ?? value.summary ?? value.label ?? "").trim();
      }
      return "";
    })
    .filter(Boolean)
    .slice(0, 6);
}

function analysisToneLabel(value: string) {
  const labels: Record<string, string> = {
    clean_product: "干净产品风",
    festival: "喜庆活动风",
    high_energy: "高能卡点风",
    cinematic: "电影风",
    anime: "动漫风",
    winter_snow: "季节氛围风",
  };
  return labels[value] ?? value;
}

function MiniPreview({
  plan,
  isRendering = false,
  onOpen,
  onRetry,
}: {
  plan: EditPlan;
  isRendering?: boolean;
  onOpen?: () => void;
  onRetry?: () => void;
}) {
  return (
    <div className="miniPreview">
      {typeof plan.plan.cover_url === "string" ? (
        <img src={String(plan.plan.cover_url)} alt={String(plan.plan.title ?? "作品封面")} />
      ) : (
        <div className="miniPreviewFallback">无封面</div>
      )}
      <strong>{String(plan.plan.title ?? "未命名方案")}</strong>
      <span>{plan.status === "render_failed" ? "渲染失败" : ["rendered_clip", "text_rendered_clip"].includes(String(plan.plan.preview_type)) ? "可预览" : plan.status}</span>
      {(onOpen || onRetry) && (
        <div className="miniPreviewActions">
          {onOpen && <button className="miniButton" type="button" onClick={onOpen}>打开</button>}
          {onRetry && <button className="miniButton" type="button" disabled={isRendering} onClick={onRetry}>{isRendering ? "渲染中..." : "重试"}</button>}
        </div>
      )}
    </div>
  );
}

function PlatformExports({ plan }: { plan: Record<string, any> }) {
  const exports = plan.platform_exports;
  if (!exports || typeof exports !== "object") {
    return null;
  }
  const order = ["douyin", "xiaohongshu", "bilibili", "tiktok"];
  return (
    <div className="platformExports">
      {order.map((platform) => {
        const item = (exports as Record<string, any>)[platform];
        if (!item || typeof item !== "object") {
          return null;
        }
        const tags: unknown[] = Array.isArray(item.tags) ? item.tags : [];
        return (
          <div key={platform} className="platformCopy">
            <strong>{platformLabel(platform)}</strong>
            <span>{String(item.title ?? "")}</span>
            <small>{String(item.caption ?? "")}</small>
            <em>{tags.map((tag) => `#${String(tag).replace("#", "")}`).join(" ")}</em>
          </div>
        );
      })}
    </div>
  );
}

function visualOptions() {
  return (
    <>
      <option value="vivid_pain_point">痛点大字版</option>
      <option value="fast_impact">高能卡点版</option>
      <option value="clean_product">干净产品版</option>
      <option value="festival_bright">喜庆烟花版</option>
      <option value="cinematic_warm">电影质感版</option>
      <option value="anime_pixel">动漫像素热血版</option>
      <option value="winter_snow">季节雪景氛围版</option>
      <option value="anime_pop">动漫弹出版</option>
    </>
  );
}

function bgmOptions() {
  return (
    <>
      <option value="tech_pulse">科技律动</option>
      <option value="upbeat_drive">高能节奏</option>
      <option value="warm_brand">温暖品牌</option>
      <option value="festival_pulse">喜庆热闹</option>
      <option value="hot_blood">动漫热血</option>
      <option value="sad_piano">季节钢琴</option>
      <option value="cinematic_rise">电影铺垫</option>
      <option value="anime_upbeat">动漫活力</option>
    </>
  );
}

function renderJobLabel(job: RenderJob) {
  if (job.status === "succeeded") return "完成";
  if (job.status === "failed") return "失败";
  if (job.status === "running") return "进行中";
  if (job.status === "queued") return "排队中";
  return job.status;
}

function renderFeatureLabel(value: string) {
  const labels: Record<string, string> = {
    mute_source_audio: "已去原声",
    source_audio_muted: "已去原声",
    multi_clip_timeline: "多片段拼接",
    smart_trim: "智能裁切",
    resize: "比例适配",
    generated_bgm: "自动 BGM",
    auto_bgm_mix: "BGM 混音",
    caption_overlay: "字幕叠加",
    title_overlay: "标题叠加",
    style_effects: "风格特效",
    cover_image: "封面生成",
    broll_overlay: "B-roll 叠加",
    external_audio_mix: "外部音乐混入",
    image_overlay: "图片贴片",
    text_to_video: "文字成片",
    script_cards: "脚本卡片",
    motion_background: "动态背景",
  };
  return labels[value] ?? value;
}

function navClass(active: boolean) {
  return active ? "navItem active" : "navItem";
}

function subnavClass(active: boolean) {
  return active ? "subnavItem active" : "subnavItem";
}

function platformLabel(value: string) {
  const labels: Record<string, string> = {
    douyin: "抖音",
    xiaohongshu: "小红书",
    bilibili: "B 站",
    kuaishou: "快手",
    tiktok: "TikTok",
    youtube_shorts: "YouTube Shorts",
  };
  return labels[value] ?? value;
}

function isVideoAsset(value: Asset) {
  return value.type === "video" || value.type === "source_video";
}

function assetTypeLabel(value: string) {
  const labels: Record<string, string> = {
    video: "主视频",
    source_video: "B-roll",
    audio: "音频",
    source_audio: "音效",
    image: "图片",
    source_image: "图片",
  };
  return labels[value] ?? value;
}

function aiTraceLabel(value: Record<string, any>) {
  if (value.mode === "model") {
    return `真实模型 · ${String(value.provider ?? "-")} / ${String(value.model ?? "-")}`;
  }
  const error = value.error ? ` · ${String(value.error).slice(0, 80)}` : "";
  if (value.status === "partial_fallback") {
    return `部分本地兜底${error}`;
  }
  return `本地兜底${error}`;
}

function normalizeCaptionLines(value: unknown) {
  if (Array.isArray(value)) {
    return value.map((line) => String(line)).filter(Boolean);
  }
  return [];
}

function normalizeCaptionSegments(value: unknown) {
  if (!Array.isArray(value)) {
    return [];
  }
  return value
    .map((segment) => {
      if (!segment || typeof segment !== "object") return null;
      const item = segment as Record<string, any>;
      const start = Number(item.start ?? 0);
      const end = Number(item.end ?? start + 2.2);
      const text = String(item.text ?? "").trim();
      if (!Number.isFinite(start) || !Number.isFinite(end) || !text) return null;
      return { start: Math.max(start, 0), end: Math.max(end, start + 0.4), text };
    })
    .filter(Boolean) as Array<Record<string, any>>;
}

function formatCaptionSegments(value: unknown, fallbackLines: unknown) {
  const segments = normalizeCaptionSegments(value);
  if (segments.length) {
    return segments.map((item) => `${Number(item.start).toFixed(1)}-${Number(item.end).toFixed(1)} ${String(item.text)}`).join("\n");
  }
  const lines = normalizeCaptionLines(fallbackLines);
  return lines.map((line, index) => `${(index * 2.8).toFixed(1)}-${((index + 1) * 2.8).toFixed(1)} ${line}`).join("\n");
}

function parseCaptionSegments(value: string) {
  return value
    .split("\n")
    .map((line) => {
      const match = line.trim().match(/^(\d+(?:\.\d+)?)\s*[-~]\s*(\d+(?:\.\d+)?)\s+(.+)$/);
      if (!match) return null;
      const start = Number(match[1]);
      const end = Number(match[2]);
      const text = match[3].trim();
      if (!Number.isFinite(start) || !Number.isFinite(end) || !text) return null;
      return { start, end: Math.max(end, start + 0.4), text };
    })
    .filter(Boolean) as Array<Record<string, any>>;
}

function stepLabel(step: Step) {
  const labels: Record<Step, string> = {
    idle: "等待开始",
    creating: "创建项目",
    uploading: "上传素材",
    generating: "AI 生成与素材理解",
    done: "完成",
    error: "失败",
  };
  return labels[step];
}

function buildPreviewUrl(plan: Record<string, any>) {
  const url = String(plan.preview_url ?? "");
  if (!url || url.startsWith("http")) {
    return url;
  }
  return `http://localhost:8000${url}`;
}
