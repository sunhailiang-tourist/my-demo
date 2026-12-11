import { useState, useEffect } from "react";
import axLogo from "@/imports/image-068be1a0-670b-44f8-a89c-c2287759b285.png";

// Lucide icons — login page uses: Eye EyeOff ArrowRight UserRound Lock Building2
// Inner app keeps a subset for content-specific icons
import {
  Eye, EyeOff, ArrowRight, UserRound, Lock, Building2,
  Check, X, Plus, AlertTriangle, CheckCircle2, Info,
  Shield, Clock, GitBranch, Activity, Upload, RefreshCw,
  Plug, ScanSearch, Shuffle, FileSignature, Snowflake,
  Bell, BellRing, Search, ArrowUpRight,
  ClipboardList, Banknote, Package, ShieldCheck, Link2,
  Layers, CheckSquare, AlertCircle, Target,
  Database,
} from "lucide-react";

// MUI — full adoption for inner app
import { ThemeProvider, createTheme } from "@mui/material/styles";
import {
  Box, Paper, Typography, Drawer, ListItemButton,
  ListItemIcon, ListItemText, Collapse, Divider,
  AppBar, Toolbar, IconButton, Badge,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Dialog, DialogTitle, DialogContent, DialogActions,
  Button, TextField, Select, MenuItem, InputLabel, FormControl,
  Chip, LinearProgress, Tabs, Tab,
} from "@mui/material";
import ExpandLess from "@mui/icons-material/ExpandLess";
import ExpandMore from "@mui/icons-material/ExpandMore";
import DashboardRounded from "@mui/icons-material/DashboardRounded";
import HubRounded from "@mui/icons-material/HubRounded";
import PeopleRounded from "@mui/icons-material/PeopleRounded";
import IntegrationInstructionsRounded from "@mui/icons-material/IntegrationInstructionsRounded";
import AccountTreeRounded from "@mui/icons-material/AccountTreeRounded";
import AssignmentRounded from "@mui/icons-material/AssignmentRounded";
import AccountBalanceRounded from "@mui/icons-material/AccountBalanceRounded";
import InventoryRounded from "@mui/icons-material/InventoryRounded";
import CableRounded from "@mui/icons-material/CableRounded";
import VisibilityRounded from "@mui/icons-material/VisibilityRounded";
import TimelineRounded from "@mui/icons-material/TimelineRounded";
import SecurityRounded from "@mui/icons-material/SecurityRounded";
import NotificationsRounded from "@mui/icons-material/NotificationsRounded";
import AddRounded from "@mui/icons-material/AddRounded";
import CloseRounded from "@mui/icons-material/CloseRounded";
import FactoryRounded from "@mui/icons-material/FactoryRounded";

// ECharts — strict on-demand tree-shaking via echarts/core
import * as echarts from "echarts/core";
import { LineChart, BarChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import ReactECharts from "echarts-for-react/lib/core";
echarts.use([LineChart, BarChart, GridComponent, TooltipComponent, CanvasRenderer]);

// ─── Types ─────────────────────────────────────────────────────────────────
type View =
  | "login" | "overview"
  | "tenants" | "integration" | "graph"
  | "workorders" | "finance"
  | "packs" | "connectors"
  | "shadow" | "implementation";

type Role = "admin" | "finance" | "workshop" | "ops" | "pm";

// ─── RBAC ──────────────────────────────────────────────────────────────────
const ROLE_META: Record<Role, { label: string; avatar: string; color: string }> = {
  admin:    { label: "系统管理员", avatar: "管", color: "#3b82f6" },
  finance:  { label: "财务专员",   avatar: "财", color: "#10b981" },
  workshop: { label: "车间主管",   avatar: "车", color: "#f59e0b" },
  ops:      { label: "运营专员",   avatar: "运", color: "#8b5cf6" },
  pm:       { label: "项目经理",   avatar: "项", color: "#ec4899" },
};

const ROLE_PERMISSIONS: Record<Role, View[]> = {
  admin:    ["overview", "tenants", "integration", "graph", "workorders", "finance", "packs", "connectors", "shadow", "implementation"],
  finance:  ["overview", "finance", "shadow"],
  workshop: ["overview", "workorders", "shadow"],
  ops:      ["overview", "integration", "graph", "workorders", "shadow"],
  pm:       ["overview", "integration", "graph", "workorders", "packs", "shadow", "implementation"],
};

const MOCK_ACCOUNTS: Record<string, Role> = {
  admin: "admin", finance: "finance", workshop: "workshop", ops: "ops", pm: "pm",
};
function resolveRole(account: string): Role {
  return MOCK_ACCOUNTS[account.trim().toLowerCase()] ?? "admin";
}

// ─── Design tokens (preserved for login page compat) ───────────────────────
const glass = {
  background: "rgba(30, 41, 59, 0.7)",
  backdropFilter: "blur(10px)",
  border: "1px solid rgba(51, 65, 85, 0.5)",
} as const;

// Shared glass sx for MUI Paper
const GLASS = {
  background: "rgba(30,41,59,0.7)",
  backdropFilter: "blur(10px)",
  border: "1px solid rgba(51,65,85,0.5)",
};

const mainBg = "#020617";
const sidebarBg = "rgba(15, 23, 42, 0.97)";

// ─── 2-level nav structure ─────────────────────────────────────────────────
type NavItem = { id: View; label: string; Icon: React.ElementType };
type NavGroup = { id: string; label?: string; Icon?: React.ElementType; items: NavItem[] };

const NAV_GROUPS: NavGroup[] = [
  {
    id: "main",
    items: [{ id: "overview", label: "制造全景", Icon: DashboardRounded }],
  },
  {
    id: "onboarding",
    label: "接入管理",
    Icon: HubRounded,
    items: [
      { id: "tenants",     label: "租户管理", Icon: PeopleRounded },
      { id: "integration", label: "项目接入", Icon: IntegrationInstructionsRounded },
      { id: "graph",       label: "业务图谱", Icon: AccountTreeRounded },
    ],
  },
  {
    id: "operations",
    label: "生产运营",
    Icon: FactoryRounded,
    items: [
      { id: "workorders", label: "工单管理", Icon: AssignmentRounded },
      { id: "finance",    label: "财务对账", Icon: AccountBalanceRounded },
    ],
  },
  {
    id: "assets",
    label: "资产体系",
    Icon: InventoryRounded,
    items: [
      { id: "packs",      label: "Pack管理",  Icon: InventoryRounded },
      { id: "connectors", label: "连接器生态", Icon: CableRounded },
    ],
  },
  {
    id: "compliance",
    label: "合规治理",
    Icon: SecurityRounded,
    items: [
      { id: "shadow",         label: "Shadow监控", Icon: VisibilityRounded },
      { id: "implementation", label: "实施进度",   Icon: TimelineRounded },
    ],
  },
];

const PAGE_TITLE: Record<View, string> = {
  login:          "",
  overview:       "制造全景",
  tenants:        "租户管理",
  integration:    "项目接入 / Integration Studio",
  graph:          "业务图谱",
  workorders:     "工单管理",
  finance:        "财务对账",
  packs:          "Pack管理",
  connectors:     "连接器生态",
  shadow:         "Shadow监控",
  implementation: "实施进度",
};

// ─── Static data ────────────────────────────────────────────────────────────
const SYSTEMS = [
  { id: "ERP", angle: -90,  color: "#3b82f6", status: "online",   lat: "12ms" },
  { id: "MES", angle: -18,  color: "#10b981", status: "online",   lat: "8ms"  },
  { id: "WMS", angle: 54,   color: "#f59e0b", status: "online",   lat: "15ms" },
  { id: "PLM", angle: 126,  color: "#8b5cf6", status: "degraded", lat: "48ms" },
  { id: "OA",  angle: 198,  color: "#ec4899", status: "online",   lat: "6ms"  },
];

const chartData = [
  { h: "08:00", v: 120 }, { h: "09:00", v: 200 }, { h: "10:00", v: 150 },
  { h: "11:00", v: 80  }, { h: "12:00", v: 70  }, { h: "13:00", v: 110 },
  { h: "14:00", v: 130 }, { h: "15:00", v: 180 }, { h: "16:00", v: 220 },
  { h: "17:00", v: 190 },
];

const EVENTS = [
  { time: "14:30", text: "哈森灯塔 · 报工 120 件 — 工单 #WO-2026-00888 执行成功", dot: "#10b981", tags: ["金蝶ERP ✅ 对账一致", "ExecutionEvidence-OK"] },
  { time: "13:00", text: "先锋电子 · 接入完成 — Connect + Discover 阶段完成，自动进入 Shadow 模式", dot: "#06b6d4", tags: ["Shadow 模式开启"] },
  { time: "11:00", text: "明光机械 · Package 导出 — 沉淀行业通用 Pack skill-report-v1.0，可用于快速复制", dot: "#8b5cf6", tags: ["Pack 注册成功"] },
];

const IMPL_PHASES = [
  { icon: CheckCircle2, color: "#10b981", title: "Gate 0 · 战略对齐",    sub: "已完成 2026-06-16", done: true  },
  { icon: CheckCircle2, color: "#10b981", title: "Phase 1a · API 接入",  sub: "已打通核心写接口",  done: true  },
  { icon: Clock,        color: "#06b6d4", title: "Phase 1b · Studio UI", sub: "开发中 (85%)",      done: false, active: true },
  { icon: Lock,         color: "#475569", title: "灯塔项目全面结案",      sub: "预计 Y1 Q4",        done: false },
];

const STU_RULES = [
  { code: "R1", title: "配置只经 Studio 发布", desc: "tenant_profiles、connector_instances 写入仅经 Studio UI → /v1/registry/*，违反则不算 D1 交付完成。" },
  { code: "R2", title: "无需改仓库 onboard",   desc: "实施顾问无需 clone 仓库、改 YAML、提 PR。配置变更全在 Studio 内完成。" },
  { code: "R3", title: "人审 Gate 不得跳过",   desc: "G-FREEZE、G-WRITE-APPROVE 等人审 Gate 不得跳过，禁止通过 API 或 CLI 绕过。" },
  { code: "R4", title: "CLI 仅调试禁止 publish", desc: "CLI 仅用于本地开发调试，所有配置发布必须通过 Studio UI。" },
  { code: "R5", title: "OverrideDocument 经 Studio 生效", desc: "禁止手改 Pack JSON 或 Git YAML 覆盖配置，必须经 Studio 编辑、审核、发布后生效。" },
];

const STUDIO_STEPS = [
  { n: 1, label: "Connect",  sub: "接入配置",   Icon: Plug,          done: true,  active: false },
  { n: 2, label: "Discover", sub: "业务发现",   Icon: ScanSearch,    done: true,  active: false },
  { n: 3, label: "Map",      sub: "字段映射",   Icon: Shuffle,       done: true,  active: false },
  { n: 4, label: "Prove",    sub: "双签验证",   Icon: FileSignature, done: false, active: true  },
  { n: 5, label: "Freeze",   sub: "图谱冻结",   Icon: Snowflake,     done: false, active: false },
  { n: 6, label: "Export",   sub: "Package 导出", Icon: Upload,      done: false, active: false },
];

const CONNECTORS_ACTIVE = [
  { name: "金蝶 ERP (Kingdee)", type: "ERP", packR: "conn-erp-kingdee-read", packW: "conn-erp-kingdee-write", phase: "Path A 灯塔", color: "#10b981", on: true },
  { name: "Acme MES (占位)",    type: "MES", packR: "conn-mes-acme-read",    packW: "conn-mes-acme-write",    phase: "Path B 占位", color: "#64748b", on: false },
  { name: "MES Builtin (B-Lite)", type: "MES", packR: "conn-mes-builtin-read", packW: "conn-mes-builtin-write", phase: "Path C 内置", color: "#f59e0b", on: true },
];

const CONNECTORS_PHASE2 = [
  { name: "WMS (仓储管理)", sys: "wms", scope: "仓储发料、库存管理",          phase: "Phase 2+" },
  { name: "OA (办公自动化)", sys: "oa",  scope: "审批协同、流程对接",          phase: "Phase 2+" },
  { name: "CRM (客户关系)",  sys: "crm", scope: "销售管理、客户管理、商机追踪", phase: "Phase 2+" },
];

const SHADOW_LOG = [
  { time: "14:00", execId: "EXE-2024-00888", sys: "金蝶ERP", result: "ok",    detail: "120件" },
  { time: "13:00", execId: "EXE-2024-00887", sys: "金蝶ERP", result: "ok",    detail: "85件"  },
  { time: "12:00", execId: "EXE-2024-00886", sys: "金蝶ERP", result: "drift", detail: "已处理" },
  { time: "11:00", execId: "EXE-2024-00885", sys: "金蝶ERP", result: "ok",    detail: "200件" },
  { time: "10:00", execId: "EXE-2024-00884", sys: "金蝶ERP", result: "ok",    detail: "50件"  },
];

const IMPL_STEPS = [
  { n: "0", color: "#475569", borderColor: "#334155", title: "售前/准入评估",          dur: "1-3天",  desc: "系统清单收集、准入分级 (S/A/B/C)、数据完整性 Checklist。",               done: false },
  { n: "1", color: "#3b82f6", borderColor: "#3b82f6", title: "环境接入与摸底",          dur: "只读",   desc: "Connector 读接口/结构化摸底，完成 L2 业务缓存配置。",                  done: true  },
  { n: "2", color: "#3b82f6", borderColor: "#3b82f6", title: "业务链路发现与 Graph 冻结", dur: "核心",  desc: "业务发现出 Graph Draft (L3) → 工作坊人工 Freeze (L4)。核心资产化起点。", done: true  },
  { n: "3", color: "#475569", borderColor: "#334155", title: "规则与 DSL 绑定",         dur: "",      desc: "绑定权限规则、RuleSet 版本与 Graph 版本强制绑定。",                    done: false },
  { n: "4", color: "#f59e0b", borderColor: "#f59e0b", title: "沙箱 / 影子运行",         dur: "≥14天", desc: "Simulated ExecutionRecord 模式，记录 ExecutionEvidence 但不写入真实 Legacy 系统。", done: false, active: true },
  { n: "5", color: "#10b981", borderColor: "#10b981", title: "试点产线 UAT (Go-Live)",  dur: "上线",  desc: "1 条真实产线跑通 Graph + Agent + ERP Overlay 闭环。",                 done: false },
  { n: "6", color: "#475569", borderColor: "#334155", title: "运维移交与资产 Export",    dur: "交付",  desc: "D1/D2 结案，Export Package 进入飞轮循环。",                          done: false },
];

const WRITE_PATHS = [
  { path: "Path A", def: "ERP 写路径",      flow: "Agent → DSL → Rule Engine → Connector → ERP API", scene: "哈森灯塔：无MES，报工直写金蝶ERP" },
  { path: "Path B", def: "MES写 + ERP读",  flow: "MES 负责写入，Connector 读取 ERP 用于对账/追溯",    scene: "通用MES厂：MES写入+ERP读取 (Acme占位，当前 blocked)" },
  { path: "Path C", def: "Builtin 内置账本", flow: "Agent → DSL → Rule Engine → builtin_ledger (PostgreSQL)", scene: "B-Lite：无ERP无MES，内置账本实现D1报工闭环" },
];

const DEPLOY_MODELS = [
  { model: "Pool",   desc: "SaaS多租户池，单VPC·RDS·tenant_id+RLS逻辑隔离",     scene: "哈森灯塔（首期SaaS部署）" },
  { model: "Bridge", desc: "schema-per-tenant 隔离，同库不同schema，非私网桥接", scene: "通用MES厂（需要schema级隔离）" },
  { model: "Silo",   desc: "独立部署，内置账本独立运行",                          scene: "B-Lite（无ERP无MES）" },
];

const TENANTS = [
  { id: "T-001", name: "哈森制造", type: "灯塔", path: "A", mode: "Pool",   status: "live",       created: "2026-07" },
  { id: "T-002", name: "先锋电子", type: "标准", path: "B", mode: "Bridge", status: "onboarding", created: "2026-08" },
  { id: "T-003", name: "明光机械", type: "Lite", path: "C", mode: "Silo",   status: "live",       created: "2026-09" },
];

const GRAPH_TYPES = [
  { name: "System Graph",     phase: "D1 现网",       color: "#64748b", desc: "系统对接、接口映射" },
  { name: "Business Graph",   phase: "D1 现网 ✅",    color: "#10b981", desc: "订单→报工流程，当前核心交付", highlight: true },
  { name: "Knowledge Graph",  phase: "Stage 2+",      color: "#64748b", desc: "SOP、工艺文档知识化" },
  { name: "Experience Graph", phase: "Stage 3+ 战略", color: "#f59e0b", desc: "老师傅隐性经验沉淀（终极壁垒）" },
  { name: "Decision Graph",   phase: "Stage 4+",      color: "#64748b", desc: "融合数据生成经营决策方案" },
];

const WORK_ORDERS = [
  { id: "WO-2026-00890", tenant: "哈森制造", product: "连衣裙·红·XL",   qty: 200, done: 126, path: "A", status: "in_progress", line: "A线",    created: "2026-07-27 08:00", due: "2026-07-27 18:00" },
  { id: "WO-2026-00889", tenant: "哈森制造", product: "休闲裤·黑·M",    qty: 150, done: 150, path: "A", status: "verified",    line: "B线",    created: "2026-07-26 07:30", due: "2026-07-26 18:00" },
  { id: "WO-2026-00888", tenant: "哈森制造", product: "T恤·白·S",       qty: 120, done: 120, path: "A", status: "completed",   line: "C线",    created: "2026-07-27 07:00", due: "2026-07-27 17:00" },
  { id: "WO-2026-00887", tenant: "先锋电子", product: "PCB主板·V2",     qty:  80, done:  40, path: "B", status: "in_progress", line: "SMT1",   created: "2026-07-27 09:00", due: "2026-07-28 12:00" },
  { id: "WO-2026-00886", tenant: "先锋电子", product: "显示模组·5寸",   qty:  60, done:   0, path: "B", status: "issued",      line: "SMT2",   created: "2026-07-27 10:00", due: "2026-07-28 18:00" },
  { id: "WO-2026-00885", tenant: "明光机械", product: "精密齿轮组·A型", qty:  30, done:  30, path: "C", status: "drift",       line: "机加工1", created: "2026-07-26 14:00", due: "2026-07-27 14:00" },
  { id: "WO-2026-00884", tenant: "哈森制造", product: "外套·藏蓝·L",    qty:  80, done:   0, path: "A", status: "issued",      line: "A线",    created: "2026-07-27 11:00", due: "2026-07-28 10:00" },
];

const WO_STATUS_CFG = {
  issued:      { label: "已下发", color: "#3b82f6", bg: "rgba(59,130,246,0.12)"  },
  in_progress: { label: "执行中", color: "#f59e0b", bg: "rgba(245,158,11,0.12)"  },
  completed:   { label: "完工",   color: "#06b6d4", bg: "rgba(6,182,212,0.12)"   },
  verified:    { label: "已对账", color: "#10b981", bg: "rgba(16,185,129,0.12)"  },
  drift:       { label: "⚠ Drift",color: "#ef4444", bg: "rgba(239,68,68,0.12)"  },
} as const;

const PACKS = [
  { id: "pk-001", name: "Foundation Pack",         type: "L1", version: "v2.1.0", tenants: 3, status: "published", desc: "标准制造基础流程包，含报工、质检、发料 Graph" },
  { id: "pk-002", name: "Textile Industry Pack",   type: "L1", version: "v1.3.2", tenants: 1, status: "published", desc: "纺织服装行业专用 Graph，含工序拆解、尺码管理" },
  { id: "pk-003", name: "Voice Report Capability", type: "L2", version: "v1.0.1", tenants: 2, status: "published", desc: "语音转 DSL 报工能力包，支持方言识别" },
  { id: "pk-004", name: "Audit & Revert Plus",     type: "L2", version: "v2.0.0", tenants: 3, status: "published", desc: "增强审计与操作回滚能力" },
  { id: "pk-005", name: "Kingdee Cloud Connector", type: "L3", version: "v1.2.4", tenants: 1, status: "published", desc: "金蝶 Cloud ERP 读写连接器" },
  { id: "pk-006", name: "MES Builtin Ledger",      type: "L3", version: "v0.9.5", tenants: 1, status: "beta",      desc: "内置账本连接器，适用于无 ERP 环境" },
  { id: "pk-007", name: "Electronics MFG Pack",    type: "L1", version: "v0.5.0", tenants: 0, status: "draft",     desc: "电子制造行业 Pack，含 SMT 工艺流程（开发中）" },
];

const FINANCE_RECORDS = [
  { id: "RC-2026-0885", woId: "WO-2026-00885", tenant: "明光机械", product: "精密齿轮组·A型", osQty: 30, erpQty:  0, diff: 30, amount: 9000, status: "pending",  time: "2026-07-27 14:30", handler: "" },
  { id: "RC-2026-0881", woId: "WO-2026-00881", tenant: "哈森制造", product: "T恤·白·S",       osQty: 80, erpQty: 75, diff:  5, amount: 1500, status: "resolved", time: "2026-07-26 11:00", handler: "财务专员" },
  { id: "RC-2026-0877", woId: "WO-2026-00877", tenant: "先锋电子", product: "PCB主板·V1",     osQty: 50, erpQty: 50, diff:  0, amount:    0, status: "ok",       time: "2026-07-25 16:00", handler: "" },
  { id: "RC-2026-0873", woId: "WO-2026-00873", tenant: "哈森制造", product: "连衣裙·红·XL",   osQty:120, erpQty:120, diff:  0, amount:    0, status: "ok",       time: "2026-07-24 17:30", handler: "" },
  { id: "RC-2026-0869", woId: "WO-2026-00869", tenant: "明光机械", product: "精密齿轮·B型",   osQty: 20, erpQty: 18, diff:  2, amount:  600, status: "resolved", time: "2026-07-23 10:00", handler: "财务专员" },
];

const NOTIFS_DATA = [
  { id: 1, type: "alert",   title: "Drift 告警",    desc: "WO-2026-00885 对账差异 30 件，待财务处理",  time: "14:30", read: false, urgent: true  },
  { id: 2, type: "todo",    title: "双签待办",       desc: "先锋电子 Prove 阶段需要您确认签字",          time: "13:00", read: false, urgent: true  },
  { id: 3, type: "info",    title: "接入完成",       desc: "先锋电子 Connect + Discover 阶段完成",       time: "11:00", read: true,  urgent: false },
  { id: 4, type: "success", title: "Pack 注册成功",  desc: "skill-report-v1.0 已发布到 Pack 市场",       time: "09:30", read: true,  urgent: false },
  { id: 5, type: "warning", title: "连接器延迟告警", desc: "PLM 连接器响应 48ms，超过阈值 40ms",         time: "08:00", read: true,  urgent: false },
];

// ─── MUI Dark Theme ─────────────────────────────────────────────────────────
const muiTheme = createTheme({
  palette: {
    mode: "dark",
    primary:    { main: "#3b82f6", dark: "#2563eb" },
    secondary:  { main: "#10b981" },
    error:      { main: "#ef4444" },
    warning:    { main: "#f59e0b" },
    info:       { main: "#06b6d4" },
    success:    { main: "#10b981" },
    background: { default: "#020617", paper: "#0f172a" },
    text:       { primary: "#e2e8f0", secondary: "#94a3b8" },
    divider:    "rgba(51,65,85,0.5)",
  },
  typography: { fontFamily: "'Inter', 'Noto Sans SC', sans-serif" },
  shape: { borderRadius: 8 },
  components: {
    MuiPaper: {
      styleOverrides: { root: { backgroundImage: "none" } },
    },
    MuiDialog: {
      styleOverrides: {
        paper: {
          backgroundImage: "none",
          backgroundColor: "rgba(15,23,42,0.98)",
          border: "1px solid rgba(51,65,85,0.6)",
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: { borderColor: "rgba(51,65,85,0.4)", padding: "10px 14px" },
        head: {
          backgroundColor: "rgba(30,41,59,0.7)",
          fontSize: "0.62rem",
          fontWeight: 700,
          textTransform: "uppercase",
          letterSpacing: "0.08em",
          color: "#64748b",
        },
      },
    },
    MuiButton: { styleOverrides: { root: { textTransform: "none" } } },
    MuiTab:    { styleOverrides: { root: { textTransform: "none", minHeight: 42 } } },
    MuiChip:   { styleOverrides: { root: { borderRadius: 6 } } },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          "&.Mui-selected": {
            backgroundColor: "rgba(59,130,246,0.13)",
            "&:hover": { backgroundColor: "rgba(59,130,246,0.2)" },
          },
          "&:hover": { backgroundColor: "rgba(255,255,255,0.04)" },
        },
      },
    },
    MuiDrawer: {
      styleOverrides: { paper: { backgroundImage: "none" } },
    },
  },
});

// ─── Per-system sci-fi node icons + AI brain hub ────────────────────────────
function ScifiNode({ name, x, y }: { name: string; x: number; y: number }) {
  const icons: Record<string, React.ReactNode> = {

    // ERP: hub-and-spoke showing integrated business modules
    ERP: (
      <g>
        {/* Spoke lines with traveling data packets */}
        {([0,72,144,216,288] as number[]).map((a, i) => {
          const rad = a * Math.PI / 180;
          const x1 = Math.cos(rad)*18, y1 = Math.sin(rad)*18 - 14;
          const x2 = Math.cos(rad)*46, y2 = Math.sin(rad)*46 - 14;
          return (
            <g key={a}>
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#38bdf8" strokeWidth="1.3" opacity=".75"/>
              <circle r="2.8" fill="#88ffff" filter="url(#pGlow)" opacity=".9">
                <animateMotion path={`M${x1} ${y1} L${x2} ${y2}`}
                  dur={`${1.1+i*0.15}s`} repeatCount="indefinite" begin={`${-i*0.22}s`} calcMode="linear"/>
              </circle>
            </g>
          );
        })}
        {/* Central hub */}
        <circle cx="0" cy="-14" r="18" fill="#031840" stroke="#38d2ff" strokeWidth="1.8"/>
        <circle cx="0" cy="-14" r="11" fill="#0a4fa0" stroke="#60d8ff" strokeWidth="1.2">
          <animate attributeName="opacity" values=".55;1;.55" dur="2s" repeatCount="indefinite"/>
        </circle>
        {/* 5 department module nodes */}
        {([
          [0,   "FIN"],
          [72,  "HR"],
          [144, "SCM"],
          [216, "CRM"],
          [288, "MFG"],
        ] as [number,string][]).map(([a, lbl]) => {
          const rad = a * Math.PI / 180;
          const mx = Math.cos(rad)*46, my = Math.sin(rad)*46 - 14;
          return (
            <g key={a}>
              <rect x={mx-11} y={my-10} width="22" height="20" rx="3"
                fill="#021130" stroke="#1572c0" strokeWidth="1"/>
              <text x={mx} y={my+4} textAnchor="middle" fill="#5cc4ff"
                fontSize="7.5" fontWeight="700" fontFamily="Exo 2">{lbl}</text>
            </g>
          );
        })}
      </g>
    ),

    // MES: factory silhouette with gear and conveyor belt
    MES: (
      <g>
        {/* Factory body */}
        <rect x="-42" y="-10" width="84" height="42" rx="2" fill="#021130" stroke="#1572c0" strokeWidth="1"/>
        {/* Sawtooth factory roof (skylights) */}
        <path d="M-42,-10 L-28,-35 L-14,-10 L0,-35 L14,-10 L28,-35 L42,-10"
          fill="#031848" stroke="#38bdf8" strokeWidth="1.3"/>
        {/* Chimney */}
        <rect x="30" y="-68" width="14" height="60" rx="1.5" fill="#021130" stroke="#1572c0" strokeWidth="1"/>
        {/* Data stream from chimney */}
        <circle cx="37" cy="-72" r="6" fill="#38bdf8" opacity=".35">
          <animate attributeName="cy"      values="-72;-90;-72" dur="2.2s" repeatCount="indefinite"/>
          <animate attributeName="r"       values="5;12;5"      dur="2.2s" repeatCount="indefinite"/>
          <animate attributeName="opacity" values=".35;0;.35"   dur="2.2s" repeatCount="indefinite"/>
        </circle>
        {/* Large gear */}
        <circle cx="-10" cy="15" r="17" fill="#031848" stroke="#1572c0" strokeWidth="1"/>
        <circle cx="-10" cy="15" r="9" fill="#0a4080" stroke="#60d8ff" strokeWidth="1.3">
          <animateTransform attributeName="transform" type="rotate"
            from="0 -10 15" to="360 -10 15" dur="5s" repeatCount="indefinite"/>
        </circle>
        {([0,30,60,90,120,150,180,210,240,270,300,330] as number[]).map(ga => {
          const r = ga * Math.PI / 180;
          return (
            <line key={ga}
              x1={-10 + Math.cos(r)*17} y1={15 + Math.sin(r)*17}
              x2={-10 + Math.cos(r)*22} y2={15 + Math.sin(r)*22}
              stroke="#38d2ff" strokeWidth="3.5" strokeLinecap="round"/>
          );
        })}
        {/* Factory windows */}
        <rect x="-38" y="-8"  width="14" height="14" rx="1" fill="#041050" stroke="#1068b8" strokeWidth=".8"/>
        <rect x="-20" y="-8"  width="14" height="14" rx="1" fill="#041050" stroke="#1068b8" strokeWidth=".8"/>
        <line x1="-38" y1="-1" x2="-24" y2="-1" stroke="#38bdf8" strokeWidth=".5" opacity=".6"/>
        <line x1="-20" y1="-1" x2="-6"  y2="-1" stroke="#38bdf8" strokeWidth=".5" opacity=".6"/>
        {/* Conveyor belt */}
        <rect x="-42" y="30" width="84" height="6" rx="3" fill="#031848" stroke="#1572c0" strokeWidth=".8"/>
        {[0,1].map(i => (
          <rect key={i} y="29" width="14" height="8" rx="2" fill="#0a4080" stroke="#38bdf8" strokeWidth=".8">
            <animateMotion path="M-42,0 L42,0" dur="2s" repeatCount="indefinite" begin={`${-i*1}s`} calcMode="linear"/>
          </rect>
        ))}
      </g>
    ),

    // WMS: warehouse racking with stacked pallets
    WMS: (
      <g>
        {/* Vertical rack uprights */}
        <line x1="-46" y1="-65" x2="-46" y2="30" stroke="#1572c0" strokeWidth="4"/>
        <line x1="46"  y1="-65" x2="46"  y2="30" stroke="#1572c0" strokeWidth="4"/>
        <line x1="0"   y1="-65" x2="0"   y2="30" stroke="#0d5090" strokeWidth="2.5"/>
        {/* 3 shelf rails */}
        {([-60,-22,16] as number[]).map(sy => (
          <line key={sy} x1="-46" y1={sy} x2="46" y2={sy} stroke="#1e8fd6" strokeWidth="2.5"/>
        ))}
        {/* Top shelf: 4 small boxes */}
        {([-44,-22,0,22] as number[]).map(bx => (
          <rect key={bx} x={bx} y={-59} width="18" height="38" rx="2"
            fill="#031848" stroke="#38bdf8" strokeWidth=".9"/>
        ))}
        {/* Mid shelf: 3 taller boxes */}
        {([-44,-16,12] as number[]).map(bx => (
          <rect key={bx} x={bx} y={-21} width="22" height="38" rx="2"
            fill="#021130" stroke="#1572c0" strokeWidth=".9"/>
        ))}
        {/* Bottom shelf: 2 wide boxes */}
        <rect x="-44" y="17" width="38" height="12" rx="2" fill="#031848" stroke="#38bdf8" strokeWidth=".9"/>
        <rect x="6"   y="17" width="38" height="12" rx="2" fill="#021130" stroke="#1572c0" strokeWidth=".9"/>
        {/* Scanning beam */}
        <line x1="-44" x2="44" stroke="#38d2ff" strokeWidth="3" strokeLinecap="round" opacity=".85" y1="-60" y2="-60">
          <animate attributeName="y1" values="-60;28;-60" dur="2.4s" repeatCount="indefinite" calcMode="linear"/>
          <animate attributeName="y2" values="-60;28;-60" dur="2.4s" repeatCount="indefinite" calcMode="linear"/>
          <animate attributeName="opacity" values=".9;.2;.9" dur="2.4s" repeatCount="indefinite"/>
        </line>
        {/* LED status */}
        <circle cx="42" cy="-60" r="3" fill="#38d2ff">
          <animate attributeName="opacity" values=".4;1;.4" dur="1.6s" repeatCount="indefinite"/>
        </circle>
        <circle cx="42" cy="-22" r="3" fill="#38bdf8">
          <animate attributeName="opacity" values=".4;1;.4" dur="2.1s" repeatCount="indefinite" begin=".5s"/>
        </circle>
      </g>
    ),

    // PLM: 3D product cube with 4-stage lifecycle ring
    PLM: (
      <g>
        {/* Lifecycle ring (dashed, rotating) */}
        <circle cx="0" cy="-12" r="52" fill="none" stroke="#38bdf8" strokeWidth="1" strokeDasharray="6 12" opacity=".45">
          <animateTransform attributeName="transform" type="rotate"
            from="0 0 -12" to="360 0 -12" dur="14s" repeatCount="indefinite"/>
        </circle>
        {/* 4 lifecycle stage nodes */}
        {([
          {a:-90, lbl:"设计", col:"#38d2ff"},
          {a:0,   lbl:"制造", col:"#38bdf8"},
          {a:90,  lbl:"维护", col:"#1890d4"},
          {a:180, lbl:"退役", col:"#0d5090"},
        ] as {a:number;lbl:string;col:string}[]).map(({a, lbl, col}) => {
          const rad = a * Math.PI / 180;
          const nx = Math.cos(rad)*52, ny = Math.sin(rad)*52 - 12;
          const px = Math.cos(rad)*18, py = Math.sin(rad)*18 - 12;
          return (
            <g key={a}>
              <line x1={px} y1={py} x2={nx} y2={ny} stroke="#38bdf8" strokeWidth=".8" opacity=".5" strokeDasharray="3 5"/>
              <circle cx={nx} cy={ny} r="10" fill="#021130" stroke={col} strokeWidth="1.3"/>
              <text x={nx} y={ny+4} textAnchor="middle" fontSize="7" fill={col}
                fontWeight="700" fontFamily="Exo 2">{lbl}</text>
            </g>
          );
        })}
        {/* 3D isometric box at center */}
        {/* Front face */}
        <rect x="-18" y="-28" width="36" height="32" rx="1.5" fill="#021130" stroke="#38d2ff" strokeWidth="1.4"/>
        {/* Top face */}
        <path d="M-18,-28 L0,-40 L36,-40 L18,-28" fill="#031848" stroke="#38bdf8" strokeWidth="1.1"/>
        {/* Right face */}
        <path d="M18,-28 L36,-40 L36,4 L18,4" fill="#021740" stroke="#1572c0" strokeWidth="1"/>
        {/* Internal grid lines */}
        <line x1="-18" y1="-12" x2="18" y2="-12" stroke="#1572c0" strokeWidth=".7" opacity=".6"/>
        <line x1="0"   y1="-28" x2="0"  y2="4"   stroke="#1572c0" strokeWidth=".7" opacity=".6"/>
        {/* Top face lines */}
        <line x1="0" y1="-40" x2="18" y2="-28" stroke="#1572c0" strokeWidth=".6" opacity=".5"/>
      </g>
    ),

    // OA: office workflow — 3 connected people+document nodes
    OA: (
      <g>
        {/* Node A: top-left */}
        <g transform="translate(-32,-38)">
          <circle cx="0" cy="-18" r="9" fill="#031848" stroke="#38d2ff" strokeWidth="1.2"/>
          <path d="M-9,-10 Q0,-6 9,-10" fill="#031848" stroke="#38d2ff" strokeWidth="1"/>
          <rect x="-12" y="-4" width="24" height="26" rx="2.5" fill="#021130" stroke="#38d2ff" strokeWidth="1.2"/>
          <line x1="-8" y1="3"  x2="8"  y2="3"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="9"  x2="8"  y2="9"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="15" x2="2"  y2="15" stroke="#38bdf8" strokeWidth=".9"/>
        </g>
        {/* Node B: top-right */}
        <g transform="translate(32,-38)">
          <circle cx="0" cy="-18" r="9" fill="#031848" stroke="#38bdf8" strokeWidth="1.2"/>
          <path d="M-9,-10 Q0,-6 9,-10" fill="#031848" stroke="#38bdf8" strokeWidth="1"/>
          <rect x="-12" y="-4" width="24" height="26" rx="2.5" fill="#021130" stroke="#38bdf8" strokeWidth="1.2"/>
          <line x1="-8" y1="3"  x2="8"  y2="3"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="9"  x2="8"  y2="9"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="15" x2="2"  y2="15" stroke="#38bdf8" strokeWidth=".9"/>
        </g>
        {/* Node C: bottom-center */}
        <g transform="translate(0,16)">
          <circle cx="0" cy="-18" r="9" fill="#031848" stroke="#1572c0" strokeWidth="1.2"/>
          <path d="M-9,-10 Q0,-6 9,-10" fill="#031848" stroke="#1572c0" strokeWidth="1"/>
          <rect x="-12" y="-4" width="24" height="26" rx="2.5" fill="#021130" stroke="#1572c0" strokeWidth="1.2"/>
          <line x1="-8" y1="3"  x2="8"  y2="3"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="9"  x2="8"  y2="9"  stroke="#38bdf8" strokeWidth=".9"/>
          {/* Checkmark = completed */}
          <path d="M-5,17 L-1,21 L7,13" fill="none" stroke="#38d2ff" strokeWidth="1.8" strokeLinecap="round"/>
        </g>
        {/* Connection A→B */}
        <line x1="-18,-38" x2="18,-38" stroke="#38bdf8" strokeWidth="1.3" strokeDasharray="3 5" opacity=".7" y1="-38" y2="-38"/>
        <circle r="3" fill="#88ffff" filter="url(#pGlow)" opacity=".9">
          <animateMotion path="M-18,-38 L18,-38" dur="1.4s" repeatCount="indefinite" calcMode="linear"/>
        </circle>
        {/* Connection B→C */}
        <line x1="20" y1="-20" x2="8" y2="-4" stroke="#38bdf8" strokeWidth="1.3" strokeDasharray="3 5" opacity=".7"/>
        <circle r="3" fill="#88ffff" filter="url(#pGlow)" opacity=".9">
          <animateMotion path="M20,-20 L8,-4" dur="1.3s" repeatCount="indefinite" begin="-0.4s" calcMode="linear"/>
        </circle>
        {/* Connection C→A */}
        <line x1="-8" y1="-4" x2="-20" y2="-20" stroke="#38bdf8" strokeWidth="1.3" strokeDasharray="3 5" opacity=".7"/>
        <circle r="3" fill="#88ffff" filter="url(#pGlow)" opacity=".9">
          <animateMotion path="M-8,-4 L-20,-20" dur="1.5s" repeatCount="indefinite" begin="-0.7s" calcMode="linear"/>
        </circle>
      </g>
    ),
  };

  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cy="58" rx="72" ry="24" fill="#0284c7" opacity=".18" filter="url(#sBlur)">
        <animate attributeName="opacity" values=".12;.25;.12" dur="3.5s" repeatCount="indefinite"/>
      </ellipse>
      <ellipse cy="52" rx="54" ry="15" fill="#011628" stroke="#1e8fd6" strokeWidth="1.2"/>
      <ellipse cy="52" rx="42" ry="10" fill="none" stroke="#4dc8f5" strokeWidth=".85" opacity=".72"/>
      <ellipse cy="52" rx="60" ry="18" fill="none" stroke="#0a4a80" strokeWidth=".65" strokeDasharray="5 8" opacity=".45"/>
      {icons[name]}
      <text y="76" textAnchor="middle" fill="#cdf2ff" fontSize="22" fontWeight="700"
        letterSpacing=".6" fontFamily="Exo 2, sans-serif" filter="url(#tGlow)">{name}</text>
    </g>
  );
}

function HubDiagram() {
  const cx = 424, cy = 330;
  const nodes = [
    { name: "ERP", x: 423, y: 110 },
    { name: "MES", x: 800, y: 302 },
    { name: "WMS", x: 666, y: 525 },
    { name: "PLM", x: 190, y: 525 },
    { name: "OA",  x:  65, y: 327 },
  ] as const;

  // Circuit trace segments inside the intelligence sphere (local coords 0,0)
  const circuitTraces = [
    "M -60,-62 H -24 V -38 H 34",
    "M 58,-55 H 22 V -28 H -36",
    "M -85,0 H -48 V 18 H 80",
    "M -68,42 H -28 V 60 H 18",
    "M 62,50 H 28 V 34 H -18",
    "M 44,-72 V -32 H 72 V 2",
    "M -48,-70 V -46 H -76 V -16",
  ] as string[];

  const circuitNodes = [
    [-24,-62],[-24,-38],[34,-38],
    [22,-55],[22,-28],[-36,-28],
    [-48,0],[-48,18],[80,18],
    [-28,42],[-28,60],[18,60],
    [28,50],[28,34],[-18,34],
    [44,-32],[72,-32],[72,2],
    [-48,-46],[-76,-46],[-76,-16],
  ] as [number,number][];

  return (
    <svg viewBox="0 0 940 760" className="h-full w-full" aria-label="Ax OS intelligence hub" role="img">
      <defs>
        <radialGradient id="bgAura" cx="45%" cy="43%" r="56%">
          <stop offset="0"   stopColor="#0a2460" stopOpacity=".85"/>
          <stop offset=".55" stopColor="#041230" stopOpacity=".45"/>
          <stop offset="1"   stopColor="#00081a" stopOpacity="0"/>
        </radialGradient>
        <radialGradient id="sphereG" cx="32%" cy="24%" r="72%">
          <stop offset="0"   stopColor="#d4f6ff" stopOpacity=".92"/>
          <stop offset=".1"  stopColor="#52d0f2" stopOpacity=".88"/>
          <stop offset=".35" stopColor="#0a58b0" stopOpacity=".94"/>
          <stop offset=".7"  stopColor="#052660" stopOpacity=".97"/>
          <stop offset="1"   stopColor="#021035"/>
        </radialGradient>
        <radialGradient id="orbHalo" cx="50%" cy="50%" r="50%">
          <stop offset="0"  stopColor="#38bdf8" stopOpacity=".7"/>
          <stop offset=".6" stopColor="#0284c7" stopOpacity=".2"/>
          <stop offset="1"  stopColor="#0284c7" stopOpacity="0"/>
        </radialGradient>
        <radialGradient id="scanSweep" cx="0%" cy="50%" r="100%">
          <stop offset="0"  stopColor="#a0f0ff" stopOpacity="0"/>
          <stop offset=".6" stopColor="#40d8ff" stopOpacity=".1"/>
          <stop offset="1"  stopColor="#40d8ff" stopOpacity=".28"/>
        </radialGradient>
        <filter id="sBlur" x="-100%" y="-100%" width="300%" height="300%">
          <feGaussianBlur stdDeviation="16"/>
        </filter>
        <filter id="bBlur" x="-60%" y="-60%" width="220%" height="220%">
          <feGaussianBlur stdDeviation="5"/>
        </filter>
        <filter id="tGlow" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur in="SourceGraphic" stdDeviation="2.5" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <filter id="pGlow" x="-250%" y="-250%" width="600%" height="600%">
          <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <filter id="orbGF" x="-70%" y="-70%" width="240%" height="240%">
          <feGaussianBlur in="SourceGraphic" stdDeviation="22" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <pattern id="hexBg" width="38" height="33" patternUnits="userSpaceOnUse">
          <path d="M9 1H28L36 16.5L28 32H9L1 16.5Z" fill="none" stroke="#09274e" strokeWidth=".65" opacity=".5"/>
        </pattern>
        <pattern id="dotG" width="22" height="22" patternUnits="userSpaceOnUse">
          <circle cx="11" cy="11" r=".9" fill="#071e40" opacity=".55"/>
        </pattern>
        <clipPath id="sphereClip" transform={`translate(${cx} ${cy})`}>
          <circle r="92"/>
        </clipPath>
      </defs>

      <ellipse cx={cx} cy={cy} rx="430" ry="285" fill="url(#bgAura)" opacity=".95"/>

      {/* ── Four-corner value-prop cards (rendered before orbit ring so ring passes over them) ── */}
      {([
        {
          cx: 18, cy: 16,   // top-left
          bracketX: 18, bracketY: 16, bDx: 1,  bDy: 1,
          label: "打破孤岛",   num: "01", accent: "#38d2ff", sub: "系统互联 · 数据畅通",
        },
        {
          cx: 727, cy: 16,  // top-right
          bracketX: 922, bracketY: 16, bDx: -1, bDy: 1,
          label: "执行可管",   num: "02", accent: "#4aaeff", sub: "流程闭环 · 实时管控",
        },
        {
          cx: 18, cy: 672,  // bottom-left
          bracketX: 18, bracketY: 744, bDx: 1,  bDy: -1,
          label: "决策可追",   num: "03", accent: "#2dd4bf", sub: "链路留痕 · 全程溯源",
        },
        {
          cx: 740, cy: 672, // bottom-right
          bracketX: 935, bracketY: 744, bDx: -1, bDy: -1,
          label: "AI 降复杂度", num: "04", accent: "#a78bfa", sub: "智能协同 · 降本提效",
        },
      ]).map(({ cx: cardX, cy: cardY, bracketX, bracketY, bDx, bDy, label, num, accent, sub }) => (
        <g key={label}>
          <g transform={`translate(${cardX} ${cardY})`}>
            <rect x="0" y="0" width="195" height="72" rx="8"
              fill="#030c1e" fillOpacity=".88"
              stroke={accent} strokeWidth=".75" strokeOpacity=".3"/>
            <rect x="0" y="8" width="4" height="56" rx="2" fill={accent} opacity=".9"/>
            <rect x="14" y="12" width="26" height="16" rx="3"
              fill={accent} fillOpacity=".1" stroke={accent} strokeWidth=".7" strokeOpacity=".5"/>
            <text x="27" y="24" textAnchor="middle" fill={accent}
              fontSize="10" fontWeight="700" fontFamily="Exo 2, sans-serif" letterSpacing=".5">{num}</text>
            <text x="48" y="30" fill="white" fontSize="18" fontWeight="800"
              fontFamily="Noto Sans SC, sans-serif">{label}</text>
            <text x="14" y="56" fill={accent} fontSize="10.5" opacity=".6"
              fontFamily="Noto Sans SC, sans-serif" letterSpacing=".8">{sub}</text>
          </g>
          <path
            d={`M${bracketX + bDx*18},${bracketY} L${bracketX},${bracketY} L${bracketX},${bracketY + bDy*18}`}
            fill="none" stroke={accent} strokeWidth="2" strokeLinecap="round" opacity=".7"/>
        </g>
      ))}

      {/* Outer orbit rings */}
      <ellipse cx={cx} cy={cy} rx="426" ry="268" fill="none" stroke="#063d6a" strokeWidth=".8" opacity=".38"/>
      <ellipse cx={cx} cy={cy} rx="410" ry="255" fill="none" stroke="#0a5a9a" strokeWidth=".5" opacity=".28"/>
      <ellipse cx={cx} cy={cy} rx="398" ry="247" fill="none" stroke="#1a90d4"
        strokeWidth="1.2" strokeDasharray="10 18" opacity=".6">
        <animateTransform attributeName="transform" type="rotate"
          from={`0 ${cx} ${cy}`} to={`360 ${cx} ${cy}`} dur="80s" repeatCount="indefinite"/>
      </ellipse>

      {/* Energy beams + bidirectional data packets */}
      {nodes.map((node, i) => {
        const dx = node.x - cx, dy = node.y - cy;
        const len = Math.hypot(dx, dy), nx = dx/len, ny = dy/len;
        const x1 = cx + nx*96,  y1 = cy + ny*96;
        const x2 = node.x - nx*64, y2 = node.y - ny*64;
        const pOut = `M${x1} ${y1} L${x2} ${y2}`;
        const pIn  = `M${x2} ${y2} L${x1} ${y1}`;
        const d1 = 1.9 + i*0.14, d2 = 2.6 + i*0.11;
        return (
          <g key={node.name}>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#0ea5e9" strokeWidth="24" opacity=".07" filter="url(#bBlur)"/>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#38bdf8" strokeWidth="6"  opacity=".2"/>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#7ee8ff" strokeWidth="2"  opacity=".8"/>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#f0fdff" strokeWidth=".8" opacity=".65"/>
            {([0, 0.38, 0.72] as number[]).map((off, di) => (
              <circle key={`o${di}`} r="5" fill="#88ffff" filter="url(#pGlow)" opacity=".95">
                <animateMotion dur={`${d1}s`} repeatCount="indefinite" begin={`${-off*d1}s`} path={pOut} calcMode="linear"/>
              </circle>
            ))}
            {([0.18, 0.56] as number[]).map((off, di) => (
              <circle key={`i${di}`} r="3.5" fill="#38bdf8" filter="url(#pGlow)" opacity=".7">
                <animateMotion dur={`${d2}s`} repeatCount="indefinite" begin={`${-off*d2}s`} path={pIn} calcMode="linear"/>
              </circle>
            ))}
          </g>
        );
      })}

      {/* ── Intelligence Sphere Center ── */}
      <g transform={`translate(${cx} ${cy})`}>
        {/* Ambient halo */}
        <circle r="210" fill="url(#orbHalo)" opacity=".45" filter="url(#orbGF)"/>

        {/* Pulsing rings */}
        <circle r="112" fill="none" stroke="#1890d4" strokeWidth=".8" opacity=".28">
          <animate attributeName="r"       values="108;118;108" dur="3s"   repeatCount="indefinite"/>
          <animate attributeName="opacity" values=".18;.42;.18" dur="3s"   repeatCount="indefinite"/>
        </circle>
        <circle r="100" fill="none" stroke="#38bdf8" strokeWidth=".7" opacity=".32">
          <animate attributeName="r"       values="97;105;97"   dur="2.4s" repeatCount="indefinite"/>
          <animate attributeName="opacity" values=".22;.46;.22" dur="2.4s" repeatCount="indefinite"/>
        </circle>

        {/* Rotating orbital rings */}
        <ellipse rx="96" ry="36" fill="none" stroke="#38d2ff" strokeWidth="1" opacity=".55">
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="12s" repeatCount="indefinite"/>
        </ellipse>
        <ellipse rx="96" ry="30" fill="none" stroke="#0ea5e9" strokeWidth=".75" opacity=".36">
          <animateTransform attributeName="transform" type="rotate" from="60" to="420" dur="18s" repeatCount="indefinite"/>
        </ellipse>
        <ellipse rx="96" ry="26" fill="none" stroke="#7dd3fc" strokeWidth=".55" opacity=".26">
          <animateTransform attributeName="transform" type="rotate" from="-42" to="-402" dur="22s" repeatCount="indefinite"/>
        </ellipse>

        {/* Circuit traces + nodes inside sphere (clipped) */}
        <g clipPath="url(#sphereClip)">
          {circuitTraces.map((d, i) => (
            <path key={i} d={d} fill="none" stroke="#38bdf8" strokeWidth="1.2" opacity=".38"/>
          ))}
          {circuitNodes.map(([nx2, ny2], i) => (
            <rect key={i} x={nx2-3} y={ny2-3} width="6" height="6" rx="1"
              fill="#60d8ff" opacity=".55"/>
          ))}
          {/* Animated data pulses along traces */}
          {([
            {path:"M -60,-62 H -24 V -38 H 34", dur:"2.2s", delay:"0s"},
            {path:"M 58,-55 H 22 V -28 H -36",  dur:"2s",   delay:"0.4s"},
            {path:"M -85,0 H -48 V 18 H 80",    dur:"2.4s", delay:"0.8s"},
            {path:"M -68,42 H -28 V 60 H 18",   dur:"2s",   delay:"0.2s"},
            {path:"M 44,-72 V -32 H 72 V 2",    dur:"1.8s", delay:"0.6s"},
          ] as {path:string;dur:string;delay:string}[]).map(({path,dur,delay},i) => (
            <circle key={i} r="3.5" fill="#a0ffff" opacity=".9" filter="url(#pGlow)">
              <animateMotion dur={dur} repeatCount="indefinite" begin={delay} path={path} calcMode="linear"/>
            </circle>
          ))}
          {/* Rotating scan sweep */}
          <path d="M 0,0 L 200,0 A 200 200 0 0 0 170,-105 Z" fill="url(#scanSweep)" opacity=".6">
            <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="5s" repeatCount="indefinite"/>
          </path>
        </g>

        {/* Sphere surface */}
        <circle r="92" fill="url(#sphereG)" stroke="#60d8ff" strokeWidth="1.5"/>

        {/* Latitude lines (globe feel) */}
        {([-44,-22,0,22,44] as number[]).map(ry => {
          const rx2 = Math.sqrt(Math.max(0, 92*92 - ry*ry));
          return <ellipse key={ry} cx="0" cy={ry} rx={rx2*.97} ry={Math.abs(ry)*.3+5}
            fill="none" stroke="#90e4ff" strokeWidth=".5" opacity=".3"/>;
        })}
        {/* Longitude lines */}
        {([0,36,72,108,144] as number[]).map(a => (
          <ellipse key={a} rx="18" ry="92" fill="none" stroke="#60c8ff"
            strokeWidth=".45" opacity=".25" transform={`rotate(${a})`}/>
        ))}

        {/* Specular highlight */}
        <ellipse cx="-22" cy="-26" rx="24" ry="17" fill="white" opacity=".13"/>
        <ellipse cx="-14" cy="-20" rx="10" ry="7"  fill="white" opacity=".3"/>

        {/* Ax OS label */}
        <text y="9"  textAnchor="middle" fill="#f0fdff" fontSize="38" fontWeight="600"
          letterSpacing="1.5" fontFamily="Exo 2, sans-serif" filter="url(#tGlow)">Ax OS</text>
        <text y="27" textAnchor="middle" fill="#38d2ff" fontSize="9.5" fontWeight="700"
          letterSpacing="3.5" fontFamily="Exo 2, sans-serif" opacity=".85">DATA  HUB</text>
      </g>

      {/* Sci-fi nodes */}
      {nodes.map(node => <ScifiNode key={node.name} {...node}/>)}

    </svg>
  );
}

function AxMark() {
  return (
    <img
      src={axLogo}
      alt="Ax OS logo"
      className="h-16 w-auto object-contain"
    />
  );
}

function LoginField({ icon, label, value, onChange, placeholder, type = "text", onToggle }: { icon: React.ReactNode; label: string; value: string; onChange: (value: string) => void; placeholder: string; type?: "text" | "password"; onToggle?: () => void }) {
  return <label className="block"><span className="sr-only">{label}</span><div className="flex h-12 items-center rounded-md border border-[#526178] bg-[#061226]/75 px-4 transition focus-within:border-[#40c9ff] focus-within:shadow-[0_0_20px_rgba(26,180,255,.12)]"><span className="mr-3 text-[#a7b4c8]">{icon}</span><input aria-label={label} value={value} onChange={(event) => onChange(event.target.value)} type={type} placeholder={placeholder} className="h-full min-w-0 flex-1 bg-transparent text-[15px] tracking-[.08em] text-white placeholder:text-[#8390a5] focus:outline-none" />{onToggle && <button type="button" aria-label="显示或隐藏密码" onClick={onToggle} className="ml-3 text-[#a7b4c8] transition hover:text-white">{type === "password" ? <EyeOff size={18} strokeWidth={1.7}/> : <Eye size={18} strokeWidth={1.7}/>}</button>}</div></label>;
}

function LoginFormCard({ onLogin }: { onLogin: (account: string) => void }) {
  const [account, setAccount] = useState("");
  const [password, setPassword] = useState("");
  const [tenant, setTenant] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const submit = (e: React.FormEvent) => { e.preventDefault(); onLogin(account); };

  return (
    <div
      className="w-full rounded-2xl px-9 py-8 flex flex-col"
      style={{
        background: "linear-gradient(160deg, rgba(6,16,40,0.92) 0%, rgba(3,10,28,0.96) 100%)",
        border: "1px solid rgba(30,100,220,0.28)",
        boxShadow: "0 0 80px rgba(8,80,220,0.12), 0 0 0 1px rgba(80,160,255,0.04), inset 0 1px 0 rgba(100,180,255,0.07)",
      }}
    >
      {/* Logo + 品牌区域 */}
      <div className="flex flex-col items-center mb-7 text-center">
        <div className="mb-3"><AxMark /></div>
        <p className="text-[22px] font-bold text-white leading-none tracking-[0.18em] mb-3"
          style={{ fontFamily: "'Exo 2', sans-serif" }}>Ax OS</p>
        <h1 className="text-[28px] font-black text-white leading-tight mb-2"
          style={{ fontFamily: "'Noto Sans SC', sans-serif" }}>智能中枢系统</h1>
        <p className="text-[13px] text-[#6ab4e8] tracking-[0.06em] mb-1.5">
          AI 时代 · 全域连接 · 全程可追
        </p>
        <p className="text-[11px] text-[#3d607a] tracking-[0.12em] italic">
          The Axis of Modern Manufacturing
        </p>
      </div>

      <div className="h-px bg-gradient-to-r from-transparent via-[#1c4080] to-transparent mb-5" />

      <form onSubmit={submit} className="flex flex-col gap-3.5">
        <div className="h-[46px] flex items-center rounded-lg border border-[#1c3555] bg-[#061226]/85 px-4 gap-3 transition-all focus-within:border-[#2a85e8] focus-within:shadow-[0_0_0_2px_rgba(42,133,232,0.15),0_0_18px_rgba(20,100,220,0.12)]">
          <UserRound className="w-[17px] h-[17px] text-[#445d7a] shrink-0" strokeWidth={1.9} />
          <input value={account} onChange={e => setAccount(e.target.value)}
            placeholder="企业账号" autoComplete="username"
            className="flex-1 bg-transparent text-[13.5px] text-white placeholder:text-[#445d7a] outline-none tracking-wide" />
        </div>

        <div className="h-[46px] flex items-center rounded-lg border border-[#1c3555] bg-[#061226]/85 px-4 gap-3 transition-all focus-within:border-[#2a85e8] focus-within:shadow-[0_0_0_2px_rgba(42,133,232,0.15),0_0_18px_rgba(20,100,220,0.12)]">
          <Lock className="w-[17px] h-[17px] text-[#445d7a] shrink-0" strokeWidth={1.9} />
          <input type={showPassword ? "text" : "password"} value={password}
            onChange={e => setPassword(e.target.value)} placeholder="密码"
            autoComplete="current-password"
            className="flex-1 bg-transparent text-[13.5px] text-white placeholder:text-[#445d7a] outline-none tracking-wide" />
          <button type="button" onClick={() => setShowPassword(p => !p)}
            className="text-[#445d7a] hover:text-[#94b4d4] transition-colors shrink-0">
            {showPassword ? <Eye className="w-[15px] h-[15px]" /> : <EyeOff className="w-[15px] h-[15px]" />}
          </button>
        </div>

        <div className="h-[46px] flex items-center rounded-lg border border-[#1c3555] bg-[#061226]/85 px-4 gap-3 transition-all focus-within:border-[#2a85e8] focus-within:shadow-[0_0_0_2px_rgba(42,133,232,0.15),0_0_18px_rgba(20,100,220,0.12)]">
          <Building2 className="w-[17px] h-[17px] text-[#445d7a] shrink-0" strokeWidth={1.9} />
          <input value={tenant} onChange={e => setTenant(e.target.value)}
            placeholder="租户 ID" autoComplete="organization"
            className="flex-1 bg-transparent text-[13.5px] text-white placeholder:text-[#445d7a] outline-none tracking-wide" />
        </div>

        <button type="submit"
          className="mt-2 h-[48px] w-full rounded-lg text-white font-bold text-[14.5px] tracking-[0.18em] flex items-center justify-center gap-2 transition-all hover:brightness-110 group"
          style={{
            background: "linear-gradient(180deg, #1a6ed4 0%, #0c3d93 100%)",
            border: "1px solid rgba(40,120,230,0.55)",
            boxShadow: "0 4px 28px rgba(14,80,210,0.4), inset 0 1px 0 rgba(255,255,255,0.18)",
          }}>
          登 录
          <ArrowRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" strokeWidth={2.5} />
        </button>
      </form>

      <p className="mt-5 text-center text-[11px] text-[#3a5070] leading-relaxed">
        登录即同意{" "}
        <span className="text-[#3a78c4] cursor-pointer hover:text-[#5a9ae0] transition-colors">服务条款</span>
        {" "}与{" "}
        <span className="text-[#3a78c4] cursor-pointer hover:text-[#5a9ae0] transition-colors">隐私政策</span>
      </p>
    </div>
  );
}

function PageLogin({ onLogin }: { onLogin: (account: string) => void }) {
  const [scale, setScale] = useState(1);
  const [mobile, setMobile] = useState(false);

  useEffect(() => {
    const compute = () => {
      const vw = window.innerWidth;
      const vh = window.innerHeight;
      setMobile(vw < 768);
      // Proportionally scale the 3:2 design canvas (reference: 1440×960) to fit viewport
      const s = Math.min(1, vw / 1440, vh / 960);
      setScale(Math.max(0.5, s));
    };
    compute();
    window.addEventListener("resize", compute);
    return () => window.removeEventListener("resize", compute);
  }, []);

  const ambientGlow = (
    <div className="absolute inset-0 pointer-events-none overflow-hidden">
      <div className="absolute top-[40%] left-[30%] -translate-x-1/2 -translate-y-1/2 w-[800px] h-[500px] rounded-full bg-[#0b2d7a] opacity-25 blur-[160px]" />
      <div className="absolute top-[50%] right-[15%] -translate-y-1/2 w-[560px] h-[560px] rounded-full bg-[#0552b3] opacity-20 blur-[120px]" />
      <div className="absolute bottom-[10%] left-[10%] w-[300px] h-[300px] rounded-full bg-[#031840] opacity-40 blur-[80px]" />
    </div>
  );

  /* ── Mobile: form only, centered ── */
  if (mobile) {
    return (
      <main className="min-h-screen w-screen bg-[#010510] flex items-center justify-center overflow-y-auto py-8 px-5 relative" aria-label="Ax OS 登录">
        {ambientGlow}
        <div className="relative z-10 w-full max-w-[360px]">
          <LoginFormCard onLogin={onLogin} />
        </div>
      </main>
    );
  }

  /* ── Desktop / Tablet: proportionally scaled 3:2 canvas ── */
  return (
    <main className="h-screen w-screen bg-[#010510] flex items-center justify-center overflow-hidden relative" aria-label="Ax OS 登录">
      {ambientGlow}

      {/* 主内容区：3:2 比例，整体等比缩放 */}
      <div
        className="relative w-[88vw] max-w-[1440px] aspect-[3/2] flex shrink-0 origin-center"
        style={{ transform: `scale(${scale})` }}
      >
        {/* ── 左侧：登录卡片 ── */}
        <div className="w-[37%] flex items-center justify-center -translate-x-[18%]">
          <div className="w-full max-w-[340px] scale-[1.32] origin-center">
            <LoginFormCard onLogin={onLogin} />
          </div>
        </div>

        {/* ── 右侧：3D 拓扑图 ── */}
        <div className="flex-1 flex items-center justify-center translate-x-[18%] scale-[1.15] origin-center">
          <HubDiagram />
        </div>
      </div>
    </main>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// MUI SIDEBAR — 2-level collapsible navigation
// ═══════════════════════════════════════════════════════════════════════════
const SIDEBAR_W = 240;

function Sidebar({ view, setView, role }: { view: View; setView: (v: View) => void; role: Role }) {
  const meta = ROLE_META[role];
  const allowed = ROLE_PERMISSIONS[role];
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    onboarding: true, operations: true, assets: true, compliance: true,
  });
  const toggle = (id: string) => setOpenGroups(g => ({ ...g, [id]: !g[id] }));

  return (
    <Drawer
      variant="permanent"
      sx={{
        width: SIDEBAR_W,
        flexShrink: 0,
        "& .MuiDrawer-paper": {
          width: SIDEBAR_W,
          boxSizing: "border-box",
          bgcolor: "rgba(15,23,42,0.97)",
          borderRight: "1px solid rgba(51,65,85,0.5)",
          display: "flex",
          flexDirection: "column",
        },
      }}
    >
      {/* Logo */}
      <Box sx={{ p: 2.5, borderBottom: "1px solid rgba(51,65,85,0.5)", display: "flex", alignItems: "center", gap: 1.5 }}>
        <img src={axLogo} alt="Ax OS" style={{ height: 26, width: "auto", objectFit: "contain" }} />
        <Box>
          <Typography sx={{ fontSize: 15, fontWeight: 900, color: "white", lineHeight: 1, fontFamily: "'Exo 2', sans-serif" }}>Ax OS</Typography>
          <Typography sx={{ fontSize: 9, color: "#3b82f6", fontWeight: 700, textTransform: "uppercase", letterSpacing: 2.5, mt: 0.4 }}>智能中枢系统</Typography>
        </Box>
      </Box>

      {/* Nav */}
      <Box sx={{ flex: 1, overflowY: "auto", py: 1 }}>
        {NAV_GROUPS.map(group => {
          const visibleItems = group.items.filter(item => allowed.includes(item.id));
          if (visibleItems.length === 0) return null;

          if (!group.label) {
            // Standalone items (制造全景)
            return visibleItems.map(item => {
              const active = view === item.id;
              return (
                <ListItemButton key={item.id} selected={active} onClick={() => setView(item.id)}
                  sx={{ mx: 1, mb: 0.5, borderRadius: 1.5, px: 1.5, py: 1 }}>
                  <ListItemIcon sx={{ minWidth: 34 }}>
                    <item.Icon sx={{ fontSize: 18, color: active ? "#3b82f6" : "#64748b" }} />
                  </ListItemIcon>
                  <ListItemText primaryTypographyProps={{
                    fontSize: 13.5, fontWeight: active ? 700 : 400,
                    color: active ? "#e2e8f0" : "#94a3b8",
                  }}>{item.label}</ListItemText>
                  {active && <Box sx={{ width: 3, height: 18, bgcolor: "#3b82f6", borderRadius: 2 }} />}
                </ListItemButton>
              );
            });
          }

          // Group with collapsible header
          const isOpen = openGroups[group.id] ?? true;
          const groupActive = visibleItems.some(i => view === i.id);

          return (
            <Box key={group.id}>
              <Divider sx={{ my: 0.5, mx: 1.5, borderColor: "rgba(51,65,85,0.35)" }} />
              <ListItemButton onClick={() => toggle(group.id)}
                sx={{ px: 2, py: 0.75, "&:hover": { bgcolor: "rgba(255,255,255,0.03)" } }}>
                <ListItemIcon sx={{ minWidth: 28 }}>
                  {group.Icon && <group.Icon sx={{ fontSize: 14, color: groupActive ? "#3b82f6" : "#475569" }} />}
                </ListItemIcon>
                <ListItemText primaryTypographyProps={{
                  fontSize: 10, fontWeight: 700,
                  textTransform: "uppercase", letterSpacing: 1.5,
                  color: groupActive ? "#3b82f6" : "#475569",
                }}>{group.label}</ListItemText>
                {isOpen
                  ? <ExpandLess sx={{ fontSize: 15, color: "#475569" }} />
                  : <ExpandMore sx={{ fontSize: 15, color: "#475569" }} />}
              </ListItemButton>

              <Collapse in={isOpen} timeout="auto" unmountOnExit>
                {visibleItems.map(item => {
                  const active = view === item.id;
                  return (
                    <ListItemButton key={item.id} selected={active} onClick={() => setView(item.id)}
                      sx={{
                        pl: 4.5, pr: 1.5, py: 0.85,
                        ...(active && { borderRight: "3px solid #3b82f6" }),
                      }}>
                      <ListItemIcon sx={{ minWidth: 30 }}>
                        <item.Icon sx={{ fontSize: 16, color: active ? "#3b82f6" : "#64748b" }} />
                      </ListItemIcon>
                      <ListItemText primaryTypographyProps={{
                        fontSize: 13, fontWeight: active ? 600 : 400,
                        color: active ? "#e2e8f0" : "#94a3b8",
                      }}>{item.label}</ListItemText>
                    </ListItemButton>
                  );
                })}
              </Collapse>
            </Box>
          );
        })}
      </Box>

      {/* User info */}
      <Box sx={{ p: 1.5, borderTop: "1px solid rgba(51,65,85,0.5)" }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, p: 1.5, borderRadius: 1.5, bgcolor: "rgba(30,41,59,0.6)" }}>
          <Box sx={{ width: 30, height: 30, borderRadius: "50%", bgcolor: meta.color, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 12, fontWeight: 700, color: "white", flexShrink: 0 }}>
            {meta.avatar}
          </Box>
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Typography sx={{ fontSize: 11, fontWeight: 700, color: "white", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>哈森灯塔项目组</Typography>
            <Typography sx={{ fontSize: 10, color: "#475569" }}>{meta.label} · v1.0.0</Typography>
          </Box>
        </Box>
      </Box>
    </Drawer>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// MUI TOPBAR
// ═══════════════════════════════════════════════════════════════════════════
function Topbar({ title, onBell, unread }: { title: string; onBell: () => void; unread: number }) {
  const [t, setT] = useState(new Date().toLocaleTimeString("zh-CN", { hour12: false }));
  useEffect(() => {
    const id = setInterval(() => setT(new Date().toLocaleTimeString("zh-CN", { hour12: false })), 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <AppBar position="static" elevation={0}
      sx={{ bgcolor: "rgba(15,23,42,0.7)", borderBottom: "1px solid rgba(51,65,85,0.5)" }}>
      <Toolbar variant="dense" sx={{ minHeight: 54, px: 3 }}>
        <Typography sx={{ fontSize: 14, fontWeight: 600, color: "white", flex: 1 }}>{title}</Typography>
        <Box sx={{ display: "flex", alignItems: "center", gap: 3 }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <Box sx={{
              width: 8, height: 8, borderRadius: "50%", bgcolor: "#10b981",
              "@keyframes pulse": { "0%,100%": { opacity: 1 }, "50%": { opacity: 0.4 } },
              animation: "pulse 2s infinite",
            }} />
            <Typography sx={{ fontSize: 11, color: "#94a3b8" }}>系统正常运行</Typography>
          </Box>
          <Typography sx={{ fontSize: 10, color: "#475569", fontFamily: "monospace" }}>{t}</Typography>
          <IconButton size="small" sx={{ color: "#64748b", "&:hover": { color: "white" } }}>
            <Search size={16} />
          </IconButton>
          <IconButton size="small" sx={{ color: "#64748b", "&:hover": { color: "white" } }} onClick={onBell}>
            <Badge badgeContent={unread} color="error"
              sx={{ "& .MuiBadge-badge": { fontSize: 9, minWidth: 16, height: 16 } }}>
              <NotificationsRounded sx={{ fontSize: 19 }} />
            </Badge>
          </IconButton>
        </Box>
      </Toolbar>
    </AppBar>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// MUI NOTIFICATION PANEL
// ═══════════════════════════════════════════════════════════════════════════
function NotificationPanel({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [notifs, setNotifs] = useState(NOTIFS_DATA.map(n => ({ ...n })));
  const unread = notifs.filter(n => !n.read).length;
  const markAll = () => setNotifs(ns => ns.map(n => ({ ...n, read: true })));
  const iconFor = (type: string) => {
    if (type === "alert")   return <AlertTriangle size={14} color="#f87171" />;
    if (type === "todo")    return <CheckSquare   size={14} color="#fbbf24" />;
    if (type === "success") return <CheckCircle2  size={14} color="#34d399" />;
    return <Info size={14} color="#60a5fa" />;
  };

  return (
    <Drawer anchor="right" open={open} onClose={onClose}
      sx={{ "& .MuiDrawer-paper": { width: 360, bgcolor: "rgba(10,15,30,0.98)", borderLeft: "1px solid rgba(51,65,85,0.6)" } }}>
      <Box sx={{ display: "flex", flexDirection: "column", height: "100%" }}>
        <Box sx={{ p: 2, borderBottom: "1px solid rgba(51,65,85,0.5)", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <BellRing size={15} color="#3b82f6" />
            <Typography sx={{ fontWeight: 700, color: "white", fontSize: 13 }}>通知中心</Typography>
            {unread > 0 && <Chip label={unread} size="small" color="error" sx={{ height: 18, fontSize: 9 }} />}
          </Box>
          <Box sx={{ display: "flex", gap: 0.5, alignItems: "center" }}>
            {unread > 0 && <Button size="small" onClick={markAll} sx={{ fontSize: 11, color: "#3b82f6", minWidth: 0 }}>全部已读</Button>}
            <IconButton size="small" onClick={onClose} sx={{ color: "#64748b" }}><CloseRounded sx={{ fontSize: 17 }} /></IconButton>
          </Box>
        </Box>
        <Box sx={{ flex: 1, overflowY: "auto" }}>
          {notifs.map(n => (
            <Box key={n.id}
              onClick={() => setNotifs(ns => ns.map(x => x.id === n.id ? { ...x, read: true } : x))}
              sx={{ p: 2, cursor: "pointer", borderBottom: "1px solid rgba(51,65,85,0.3)", opacity: n.read ? 0.6 : 1, "&:hover": { bgcolor: "rgba(30,41,59,0.4)" }, display: "flex", gap: 1.5 }}>
              <Box sx={{ mt: 0.5, flexShrink: 0 }}>{iconFor(n.type)}</Box>
              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Box sx={{ display: "flex", justifyContent: "space-between", mb: 0.5 }}>
                  <Typography sx={{ fontSize: 12, fontWeight: n.read ? 500 : 700, color: n.read ? "#94a3b8" : "white" }}>{n.title}</Typography>
                  <Typography sx={{ fontSize: 10, color: "#475569", flexShrink: 0, ml: 1 }}>{n.time}</Typography>
                </Box>
                <Typography sx={{ fontSize: 11, color: "#64748b", lineHeight: 1.5 }}>{n.desc}</Typography>
                {n.urgent && !n.read && <Chip label="紧急" size="small" color="error" sx={{ mt: 0.75, height: 16, fontSize: 9 }} />}
              </Box>
              {!n.read && <Box sx={{ width: 6, height: 6, borderRadius: "50%", bgcolor: "#3b82f6", mt: 1, flexShrink: 0 }} />}
            </Box>
          ))}
        </Box>
      </Box>
    </Drawer>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: 制造全景 (Overview)
// ═══════════════════════════════════════════════════════════════════════════
function PageOverview({ setView, role }: { setView: (v: View) => void; role: Role }) {
  const isAdmin   = role === "admin" || role === "pm" || role === "ops";
  const isFinance = role === "finance";
  const isWorkshop = role === "workshop";

  const adminKpis = [
    { label: "活跃租户",     val: "3",     trend: "+1本月", up: true,  color: "#3b82f6" },
    { label: "今日执行工单", val: "7",     trend: "↑2vs昨", up: true,  color: "#10b981" },
    { label: "对账一致率",   val: "96.4%", trend: "1条Drift", up: null, color: "#06b6d4" },
    { label: "已发布 Pack",  val: "6",     trend: "稳定",   up: null,  color: "#8b5cf6" },
  ];
  const financeKpis = [
    { label: "今日执行笔数", val: "7",   trend: "↑2",    up: true,  color: "#3b82f6" },
    { label: "待处理 Drift", val: "1",   trend: "需处理", up: false, color: "#ef4444" },
    { label: "本周对账一致", val: "6",   trend: "6/7笔",  up: true,  color: "#10b981" },
    { label: "Drift 差额",   val: "¥9K", trend: "待确认", up: false, color: "#f59e0b" },
  ];
  const workshopKpis = [
    { label: "今日在产工单", val: "2",   trend: "↑1",    up: true,  color: "#3b82f6" },
    { label: "今日完工",     val: "2",   trend: "已对账1",up: true,  color: "#10b981" },
    { label: "产量(今日)",   val: "270", trend: "件",     up: null,  color: "#06b6d4" },
    { label: "异常工单",     val: "1",   trend: "待处置", up: false, color: "#ef4444" },
  ];
  const kpis = isFinance ? financeKpis : isWorkshop ? workshopKpis : adminKpis;

  const pendingTodos = [
    { label: "先锋电子 Prove 双签待确认",   link: "integration", urgent: true  },
    { label: "WO-2026-00885 Drift 待处置", link: "finance",     urgent: true  },
    { label: "明光机械 Pack Export 待执行", link: "packs",       urgent: false },
  ].filter(t => {
    if (role === "finance")  return t.link === "finance";
    if (role === "workshop") return false;
    return true;
  });

  const lineOption = {
    backgroundColor: "transparent",
    grid: { left: 4, right: 4, top: 8, bottom: 20, containLabel: true },
    xAxis: {
      type: "category", data: chartData.map(d => d.h),
      axisLine: { lineStyle: { color: "#334155" } },
      axisLabel: { color: "#475569", fontSize: 9 },
      splitLine: { show: false },
    },
    yAxis: {
      type: "value",
      axisLine: { show: false },
      splitLine: { lineStyle: { color: "rgba(51,65,85,0.3)" } },
      axisLabel: { color: "#475569", fontSize: 9 },
    },
    series: [{
      type: "line", data: chartData.map(d => d.v),
      smooth: true, symbol: "none",
      lineStyle: { color: "#06b6d4", width: 2 },
      areaStyle: {
        color: { type: "linear", x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [{ offset: 0, color: "rgba(6,182,212,0.35)" }, { offset: 1, color: "rgba(6,182,212,0)" }] },
      },
    }],
    tooltip: { trigger: "axis", backgroundColor: "#0f172a", borderColor: "#334155", textStyle: { color: "#e2e8f0", fontSize: 11 } },
  };

  return (
    <Box sx={{ flex: 1, overflowY: "auto", p: 3, bgcolor: "#020617" }}>
      {/* KPI cards */}
      <Box sx={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 2, mb: 3 }}>
        {kpis.map(k => (
          <Paper key={k.label} sx={{ p: 2.5, background: "linear-gradient(135deg,#1e293b,#0f172a)", border: "1px solid rgba(255,255,255,0.05)", borderLeft: `4px solid ${k.color}` }}>
            <Typography sx={{ fontSize: 10, color: "#475569", textTransform: "uppercase", fontWeight: 700, letterSpacing: 1, mb: 1 }}>{k.label}</Typography>
            <Box sx={{ display: "flex", alignItems: "baseline", gap: 1.5 }}>
              <Typography sx={{ fontSize: 28, fontWeight: 700, color: "white", lineHeight: 1 }}>{k.val}</Typography>
              <Typography sx={{ fontSize: 11, color: k.up === true ? "#10b981" : k.up === false ? "#ef4444" : "#06b6d4", fontWeight: 500 }}>{k.trend}</Typography>
            </Box>
          </Paper>
        ))}
      </Box>

      <Box sx={{ display: "grid", gridTemplateColumns: pendingTodos.length > 0 ? "1fr 2fr" : "1fr", gap: 2.5, mb: 3 }}>
        {pendingTodos.length > 0 && (
          <Paper sx={{ p: 2.5, ...GLASS }}>
            <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
              <Target size={14} color="#f59e0b" />待办事项
            </Typography>
            <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
              {pendingTodos.map((t, i) => (
                <Button key={i} fullWidth onClick={() => setView(t.link as View)}
                  sx={{ justifyContent: "flex-start", textTransform: "none", p: 1.5, borderRadius: 1, bgcolor: "rgba(255,255,255,0.03)", "&:hover": { bgcolor: "rgba(255,255,255,0.08)" }, gap: 1.5, color: "#cbd5e1" }}>
                  <Box sx={{ width: 7, height: 7, borderRadius: "50%", bgcolor: t.urgent ? "#ef4444" : "#3b82f6", flexShrink: 0,
                    ...(t.urgent && { "@keyframes p": { "0%,100%": { opacity: 1 }, "50%": { opacity: 0.3 } }, animation: "p 2s infinite" }) }} />
                  <Typography sx={{ fontSize: 12, flex: 1, textAlign: "left", color: "#cbd5e1" }}>{t.label}</Typography>
                  <ArrowUpRight size={12} color="#64748b" />
                </Button>
              ))}
            </Box>
          </Paper>
        )}
        <Paper sx={{ p: 2.5, ...GLASS }}>
          <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
            <Clock size={14} color="#06b6d4" />近期活动
          </Typography>
          <Box sx={{ display: "flex", flexDirection: "column", gap: 1.5 }}>
            {EVENTS.map((e, i) => (
              <Box key={i} sx={{ display: "flex", gap: 2 }}>
                <Box sx={{ display: "flex", flexDirection: "column", alignItems: "center", flexShrink: 0 }}>
                  <Box sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: e.dot, mt: 0.5 }} />
                  {i < EVENTS.length - 1 && <Box sx={{ width: 1, flex: 1, bgcolor: "rgba(51,65,85,0.5)", mt: 0.5, minHeight: 28 }} />}
                </Box>
                <Box sx={{ flex: 1, pb: 1.5, borderBottom: i < EVENTS.length - 1 ? "1px solid rgba(255,255,255,0.04)" : "none" }}>
                  <Box sx={{ display: "flex", justifyContent: "space-between", mb: 0.5 }}>
                    <Typography sx={{ fontSize: 12, fontWeight: 700, color: "white" }}>{e.text.split(" — ")[0]}</Typography>
                    <Typography sx={{ fontSize: 10, color: "#475569", flexShrink: 0, ml: 1 }}>{e.time}</Typography>
                  </Box>
                  <Typography sx={{ fontSize: 11, color: "#94a3b8", mb: 1 }}>{e.text.split(" — ")[1]}</Typography>
                  <Box sx={{ display: "flex", gap: 0.75, flexWrap: "wrap" }}>
                    {e.tags.map(tag => (
                      <Chip key={tag} label={tag} size="small"
                        sx={{ height: 18, fontSize: 9, bgcolor: "rgba(30,41,59,0.9)", color: "#94a3b8", border: "1px solid rgba(51,65,85,0.5)" }} />
                    ))}
                  </Box>
                </Box>
              </Box>
            ))}
          </Box>
        </Paper>
      </Box>

      {isAdmin && (
        <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2.5 }}>
          <Paper sx={{ p: 2.5, ...GLASS }}>
            <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 1.5, display: "flex", alignItems: "center", gap: 1 }}>
              <Activity size={14} color="#3b82f6" />本周报工趋势
            </Typography>
            <ReactECharts echarts={echarts} option={lineOption} style={{ height: 130 }} />
          </Paper>
          <Paper sx={{ p: 2.5, ...GLASS }}>
            <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
              <Layers size={14} color="#3b82f6" />实施阶段
            </Typography>
            <Box sx={{ display: "flex", flexDirection: "column", gap: 1.5 }}>
              {IMPL_PHASES.map((p, i) => (
                <Box key={i} sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
                  <Box sx={{ width: 20, height: 20, borderRadius: "50%", bgcolor: p.done ? p.color : p.active ? "#164e63" : "#1e293b", border: `2px solid ${p.active ? p.color : p.done ? p.color : "#334155"}`, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                    <p.icon size={10} style={{ color: p.done || p.active ? p.color : "#64748b" }} />
                  </Box>
                  <Box>
                    <Typography sx={{ fontSize: 12, fontWeight: 700, color: p.active ? "white" : p.done ? "#cbd5e1" : "#64748b" }}>{p.title}</Typography>
                    <Typography sx={{ fontSize: 10, color: p.color }}>{p.sub}</Typography>
                  </Box>
                </Box>
              ))}
            </Box>
          </Paper>
        </Box>
      )}

      {isFinance && (
        <Paper sx={{ p: 2.5, ...GLASS, borderLeft: "4px solid #ef4444" }}>
          <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
            <AlertTriangle size={14} color="#f87171" />Drift 待处置
          </Typography>
          {FINANCE_RECORDS.filter(r => r.status === "pending").map(r => (
            <Box key={r.id} sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", p: 1.5, borderRadius: 1.5, border: "1px solid rgba(239,68,68,0.2)", bgcolor: "rgba(239,68,68,0.04)", mb: 1.5 }}>
              <Box>
                <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white" }}>{r.woId} · {r.product}</Typography>
                <Typography sx={{ fontSize: 11, color: "#94a3b8" }}>{r.tenant} · OS {r.osQty}件 vs ERP {r.erpQty}件 · 差额 ¥{r.amount.toLocaleString()}</Typography>
              </Box>
              <Chip label="待处置" size="small" sx={{ bgcolor: "rgba(239,68,68,0.1)", color: "#f87171", fontWeight: 700 }} />
            </Box>
          ))}
        </Paper>
      )}

      {isWorkshop && (
        <Paper sx={{ p: 2.5, ...GLASS }}>
          <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
            <ClipboardList size={14} color="#3b82f6" />今日工单概览
          </Typography>
          <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
            {WORK_ORDERS.filter(w => w.tenant === "哈森制造").map(w => {
              const cfg = WO_STATUS_CFG[w.status as keyof typeof WO_STATUS_CFG];
              const pct = w.qty > 0 ? (w.done / w.qty) * 100 : 0;
              return (
                <Box key={w.id} sx={{ display: "flex", alignItems: "center", gap: 2, p: 1.5, borderRadius: 1, border: "1px solid rgba(51,65,85,0.4)", bgcolor: "rgba(30,41,59,0.3)" }}>
                  <Box sx={{ flex: 1 }}>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 0.75 }}>
                      <Typography sx={{ fontSize: 12, fontWeight: 700, color: "white" }}>{w.id}</Typography>
                      <Typography sx={{ fontSize: 11, color: "#94a3b8" }}>{w.product}</Typography>
                      <Chip label={cfg.label} size="small" sx={{ height: 16, fontSize: 9, bgcolor: cfg.bg, color: cfg.color, fontWeight: 700 }} />
                    </Box>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                      <LinearProgress variant="determinate" value={pct}
                        sx={{ flex: 1, height: 5, borderRadius: 3, bgcolor: "rgba(51,65,85,0.5)", "& .MuiLinearProgress-bar": { bgcolor: cfg.color } }} />
                      <Typography sx={{ fontSize: 10, color: "#94a3b8", flexShrink: 0 }}>{w.done}/{w.qty}</Typography>
                    </Box>
                  </Box>
                  <Typography sx={{ fontSize: 11, color: "#64748b", flexShrink: 0 }}>{w.line}</Typography>
                </Box>
              );
            })}
          </Box>
        </Paper>
      )}
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: 租户管理 (Tenant Management)
// ═══════════════════════════════════════════════════════════════════════════
function PageTenants() {
  const [tenants, setTenants] = useState(TENANTS.map(t => ({ ...t })));
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<(typeof TENANTS)[0] | null>(null);
  const [showNew, setShowNew] = useState(false);
  const [newTenant, setNewTenant] = useState({ name: "", admin: "", email: "", mode: "Pool" as "Pool"|"Bridge"|"Silo", path: "A" as "A"|"B"|"C" });

  const filtered = tenants.filter(t => t.name.toLowerCase().includes(search.toLowerCase()) || t.id.includes(search));
  const statusLabel: Record<string, string> = { live: "运行中", onboarding: "接入中" };
  const statusColor: Record<string, string> = { live: "#10b981", onboarding: "#f59e0b" };

  const submitNew = () => {
    if (!newTenant.name.trim()) return;
    const id = `T-${String(tenants.length + 1).padStart(3, "0")}`;
    const typeMap = { Pool: "标准", Bridge: "标准", Silo: "Lite" } as const;
    setTenants(ts => [...ts, { id, name: newTenant.name, type: typeMap[newTenant.mode], path: newTenant.path, mode: newTenant.mode, status: "onboarding", created: new Date().toISOString().slice(0, 7) }]);
    setNewTenant({ name: "", admin: "", email: "", mode: "Pool", path: "A" });
    setShowNew(false);
  };

  return (
    <Box sx={{ flex: 1, overflow: "hidden", display: "flex", flexDirection: "column", bgcolor: "#020617" }}>
      {/* Header */}
      <Box sx={{ px: 3, py: 1.5, borderBottom: "1px solid rgba(51,65,85,0.5)", display: "flex", alignItems: "center", justifyContent: "space-between", bgcolor: "rgba(15,23,42,0.6)" }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
          <Typography sx={{ fontSize: 14, fontWeight: 700, color: "white" }}>租户管理</Typography>
          <Chip label={`${tenants.length} 个租户`} size="small" sx={{ bgcolor: "rgba(59,130,246,0.1)", color: "#60a5fa", fontWeight: 700, fontSize: 10 }} />
        </Box>
        <Box sx={{ display: "flex", gap: 1.5, alignItems: "center" }}>
          <TextField size="small" value={search} onChange={e => setSearch(e.target.value)} placeholder="搜索租户…"
            InputProps={{ startAdornment: <Search size={14} color="#64748b" style={{ marginRight: 8 }} /> }}
            sx={{ width: 200, "& .MuiOutlinedInput-root": { fontSize: 12, bgcolor: "rgba(15,23,42,0.8)", "& fieldset": { borderColor: "rgba(51,65,85,0.7)" } } }} />
          <Button variant="contained" size="small" startIcon={<AddRounded />} onClick={() => setShowNew(true)} sx={{ fontSize: 12 }}>新增租户</Button>
        </Box>
      </Box>

      <Box sx={{ p: 3, overflowY: "auto", flex: 1 }}>
        {/* Stats */}
        <Box sx={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 2, mb: 3 }}>
          {[
            { label: "总租户数", val: tenants.length,                                    color: "#3b82f6" },
            { label: "运行中",   val: tenants.filter(t => t.status === "live").length,        color: "#10b981" },
            { label: "接入中",   val: tenants.filter(t => t.status === "onboarding").length,  color: "#f59e0b" },
            { label: "告警租户", val: 0,                                                  color: "#ef4444" },
          ].map(s => (
            <Paper key={s.label} sx={{ p: 2.5, ...GLASS, borderLeft: `4px solid ${s.color}` }}>
              <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.75 }}>{s.label}</Typography>
              <Typography sx={{ fontSize: 28, fontWeight: 700, color: "white" }}>{s.val}</Typography>
            </Paper>
          ))}
        </Box>

        {/* Table */}
        <TableContainer component={Paper} sx={{ ...GLASS, borderRadius: 2 }}>
          <Table size="small">
            <TableHead>
              <TableRow>
                {["租户ID","名称","类型","写入路径","部署模式","状态","创建时间","操作"].map(h => (
                  <TableCell key={h}>{h}</TableCell>
                ))}
              </TableRow>
            </TableHead>
            <TableBody>
              {filtered.map(t => (
                <TableRow key={t.id} hover sx={{ cursor: "pointer" }} onClick={() => setSelected(t)}>
                  <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 12, color: "#60a5fa" }}>{t.id}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontSize: 13, fontWeight: 700, color: "white" }}>{t.name}</Typography></TableCell>
                  <TableCell><Chip label={t.type} size="small" sx={{ fontSize: 10, bgcolor: "rgba(59,130,246,0.1)", color: "#93c5fd" }} /></TableCell>
                  <TableCell>
                    <Typography sx={{ fontFamily: "monospace", fontSize: 12, fontWeight: 700, color: t.path === "A" ? "#f59e0b" : t.path === "B" ? "#3b82f6" : "#8b5cf6" }}>
                      Path {t.path}
                    </Typography>
                  </TableCell>
                  <TableCell><Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{t.mode}</Typography></TableCell>
                  <TableCell>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                      <Box sx={{ width: 7, height: 7, borderRadius: "50%", bgcolor: statusColor[t.status] }} />
                      <Typography sx={{ fontSize: 12, fontWeight: 600, color: statusColor[t.status] }}>{statusLabel[t.status]}</Typography>
                    </Box>
                  </TableCell>
                  <TableCell><Typography sx={{ fontSize: 12, color: "#64748b" }}>{t.created}</Typography></TableCell>
                  <TableCell>
                    <Button size="small" sx={{ fontSize: 11, color: "#60a5fa", minWidth: 0 }} onClick={e => { e.stopPropagation(); setSelected(t); }}>查看</Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Box>

      {/* Detail dialog */}
      <Dialog open={!!selected} onClose={() => setSelected(null)} maxWidth="sm" fullWidth>
        {selected && (<>
          <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", pb: 1 }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
              <Box sx={{ width: 40, height: 40, borderRadius: 1.5, bgcolor: "#2563eb", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 18, fontWeight: 700, color: "white" }}>{selected.name[0]}</Box>
              <Box>
                <Typography sx={{ fontWeight: 700, color: "white", fontSize: 15 }}>{selected.name} ({selected.id})</Typography>
                <Typography sx={{ fontSize: 11, color: "#64748b" }}>创建于 {selected.created}</Typography>
              </Box>
            </Box>
            <IconButton onClick={() => setSelected(null)} size="small"><CloseRounded sx={{ fontSize: 18, color: "#64748b" }} /></IconButton>
          </DialogTitle>
          <DialogContent dividers sx={{ borderColor: "rgba(51,65,85,0.5)" }}>
            <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 2, mb: 2.5 }}>
              {[["写入路径", `Path ${selected.path}`, "#f59e0b"], ["部署模式", selected.mode, "#94a3b8"], ["运行状态", statusLabel[selected.status], statusColor[selected.status]]].map(([l, v, c]) => (
                <Box key={l as string}>
                  <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.5 }}>{l as string}</Typography>
                  <Typography sx={{ fontSize: 13, fontWeight: 700, color: c as string }}>{v as string}</Typography>
                </Box>
              ))}
            </Box>
            <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 1, display: "flex", alignItems: "center", gap: 0.5 }}>
              <Link2 size={12} />接入配置
            </Typography>
            <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 1.5, mb: 2.5 }}>
              {[{ name: "Kingdee Cloud ERP", tag: "Read/Write", color: "#10b981" }, { name: "DingTalk Gateway", tag: "Event", color: "#3b82f6" }].map(c => (
                <Paper key={c.name} sx={{ p: 1.5, bgcolor: "rgba(15,23,42,0.7)", border: "1px solid rgba(51,65,85,0.5)" }}>
                  <Box sx={{ display: "flex", justifyContent: "space-between", mb: 0.5 }}>
                    <Typography sx={{ fontSize: 12, fontWeight: 700, color: "white" }}>{c.name}</Typography>
                    <Chip label={c.tag} size="small" sx={{ height: 16, fontSize: 9, color: c.color, bgcolor: `${c.color}18` }} />
                  </Box>
                </Paper>
              ))}
            </Box>
            <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2, p: 2, borderRadius: 1.5, bgcolor: "rgba(15,23,42,0.5)", border: "1px solid rgba(51,65,85,0.4)" }}>
              <Box sx={{ textAlign: "center" }}>
                <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.5 }}>Shadow 对账率</Typography>
                <Typography sx={{ fontSize: 22, fontFamily: "monospace", fontWeight: 700, color: "#10b981" }}>99.98%</Typography>
              </Box>
              <Box sx={{ textAlign: "center" }}>
                <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.5 }}>未结 Drift</Typography>
                <Typography sx={{ fontSize: 22, fontFamily: "monospace", fontWeight: 700, color: "#10b981" }}>0</Typography>
              </Box>
            </Box>
          </DialogContent>
          <DialogActions sx={{ borderTop: "1px solid rgba(51,65,85,0.5)", px: 2.5, py: 1.5 }}>
            <Button onClick={() => setSelected(null)} sx={{ color: "#94a3b8" }}>关闭</Button>
            <Button variant="contained" size="small">管理配置</Button>
          </DialogActions>
        </>)}
      </Dialog>

      {/* New tenant dialog */}
      <Dialog open={showNew} onClose={() => setShowNew(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Typography sx={{ fontWeight: 700, color: "white" }}>新增租户</Typography>
          <IconButton onClick={() => setShowNew(false)} size="small"><CloseRounded sx={{ fontSize: 18, color: "#64748b" }} /></IconButton>
        </DialogTitle>
        <DialogContent dividers sx={{ borderColor: "rgba(51,65,85,0.5)", display: "flex", flexDirection: "column", gap: 2.5 }}>
          <TextField label="企业名称" required fullWidth size="small" value={newTenant.name} onChange={e => setNewTenant(f => ({ ...f, name: e.target.value }))} placeholder="请输入企业全称" />
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2 }}>
            <TextField label="管理员账号" fullWidth size="small" value={newTenant.admin} onChange={e => setNewTenant(f => ({ ...f, admin: e.target.value }))} />
            <TextField label="联系邮箱" type="email" fullWidth size="small" value={newTenant.email} onChange={e => setNewTenant(f => ({ ...f, email: e.target.value }))} />
          </Box>
          <Box>
            <Typography sx={{ fontSize: 12, color: "#94a3b8", mb: 1, fontWeight: 600 }}>部署模型</Typography>
            <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 1 }}>
              {(["Pool", "Bridge", "Silo"] as const).map(m => (
                <Button key={m} variant={newTenant.mode === m ? "contained" : "outlined"} size="small" onClick={() => setNewTenant(f => ({ ...f, mode: m }))}
                  sx={{ fontSize: 12, py: 1 }}>{m}</Button>
              ))}
            </Box>
          </Box>
          <Box>
            <Typography sx={{ fontSize: 12, color: "#94a3b8", mb: 1, fontWeight: 600 }}>写入路径</Typography>
            <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 1 }}>
              {(["A", "B", "C"] as const).map(p => (
                <Button key={p} variant={newTenant.path === p ? "contained" : "outlined"} size="small" onClick={() => setNewTenant(f => ({ ...f, path: p }))}
                  sx={{ fontSize: 12, py: 1 }}>Path {p}</Button>
              ))}
            </Box>
          </Box>
        </DialogContent>
        <DialogActions sx={{ borderTop: "1px solid rgba(51,65,85,0.5)", px: 2.5, py: 1.5 }}>
          <Button onClick={() => setShowNew(false)} sx={{ color: "#94a3b8" }}>取消</Button>
          <Button variant="contained" disabled={!newTenant.name.trim()} onClick={submitNew}>创建租户</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: 项目接入 / Integration Studio
// ═══════════════════════════════════════════════════════════════════════════
function PageIntegration() {
  const [activeStep, setActiveStep] = useState(4);

  return (
    <Box sx={{ flex: 1, overflowY: "auto", p: 3, bgcolor: "#020617" }}>
      <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", mb: 3 }}>
        <Box>
          <Typography sx={{ fontSize: 20, fontWeight: 900, color: "white", fontFamily: "'Exo 2',sans-serif" }}>Integration Studio</Typography>
          <Typography sx={{ fontSize: 12, color: "#94a3b8", mt: 0.5 }}>6步完整接入流程 · Platform-L1 连接层</Typography>
        </Box>
        <Chip label="GIP v1.0.0-Beta" icon={<Shield size={12} />}
          sx={{ bgcolor: "rgba(16,185,129,0.1)", color: "#10b981", border: "1px solid rgba(16,185,129,0.25)", fontWeight: 700 }} />
      </Box>

      {/* 6-step wizard */}
      <Paper sx={{ p: 3, ...GLASS, mb: 3 }}>
        {/* Step bar */}
        <Box sx={{ position: "relative", display: "flex", alignItems: "flex-start", justifyContent: "space-between", mb: 4 }}>
          <Box sx={{ position: "absolute", top: 20, left: 0, right: 0, height: 1, bgcolor: "rgba(51,65,85,0.6)", zIndex: 0 }} />
          {STUDIO_STEPS.map(s => {
            const isCurrent = activeStep === s.n;
            const isDone = s.n < activeStep;
            return (
              <Box key={s.n} onClick={() => setActiveStep(s.n)} sx={{ position: "relative", zIndex: 1, display: "flex", flexDirection: "column", alignItems: "center", gap: 1, cursor: "pointer" }}>
                <Box sx={{
                  width: 40, height: 40, borderRadius: "50%",
                  border: "4px solid #020617",
                  bgcolor: isDone ? "#10b981" : isCurrent ? "#f59e0b" : "#1e293b",
                  display: "flex", alignItems: "center", justifyContent: "center",
                  ...(isCurrent && { boxShadow: "0 0 16px rgba(245,158,11,0.5)" }),
                  transition: "all 0.2s",
                }}>
                  {isDone ? <Check size={16} color="white" /> : <s.Icon size={14} color={isCurrent ? "white" : "#64748b"} />}
                </Box>
                <Typography sx={{ fontSize: 11, fontWeight: 700, color: isCurrent ? "#fbbf24" : isDone ? "#34d399" : "#64748b" }}>{s.label}</Typography>
                <Typography sx={{ fontSize: 9, color: "#475569" }}>{s.sub}</Typography>
              </Box>
            );
          })}
        </Box>

        {/* Step content */}
        {activeStep === 1 && (
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2.5 }}>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(59,130,246,0.05)", border: "1px solid rgba(59,130,246,0.2)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#60a5fa", mb: 2, display: "flex", alignItems: "center", gap: 1 }}><Plug size={13} />Connect · 接入配置</Typography>
              <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
                {[["连接器类型","ERP / MES / 内置账本"],["端点 URL","已配置 · Kingdee Cloud"],["认证方式","OAuth 2.0 Client Credentials"],["读权限测试","✅ 通过"]].map(([k,v]) => (
                  <Box key={k} sx={{ display: "flex", justifyContent: "space-between", pb: 1, borderBottom: "1px solid rgba(51,65,85,0.4)" }}>
                    <Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{k}</Typography>
                    <Typography sx={{ fontSize: 12, color: "white", fontWeight: 600 }}>{v}</Typography>
                  </Box>
                ))}
              </Box>
            </Paper>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(30,41,59,0.5)", border: "1px solid rgba(51,65,85,0.4)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#94a3b8", mb: 2, display: "flex", alignItems: "center", gap: 1 }}><CheckCircle2 size={13} color="#34d399" />接入完成条件</Typography>
              <Box sx={{ display: "flex", flexDirection: "column", gap: 1.5 }}>
                {[["读接口联通", true],["结构化字段摸底", true],["L2 业务缓存配置", true],["租户 profile 注册", true]].map(([l, ok]) => (
                  <Box key={l as string} sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                    {ok ? <CheckCircle2 size={13} color="#34d399" /> : <Clock size={13} color="#64748b" />}
                    <Typography sx={{ fontSize: 12, color: ok ? "#cbd5e1" : "#64748b" }}>{l as string}</Typography>
                  </Box>
                ))}
              </Box>
            </Paper>
          </Box>
        )}
        {activeStep === 2 && (
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2.5 }}>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(16,185,129,0.05)", border: "1px solid rgba(16,185,129,0.2)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#34d399", mb: 2, display: "flex", alignItems: "center", gap: 1 }}><ScanSearch size={13} />Discover · 业务发现</Typography>
              <Typography sx={{ fontSize: 12, color: "#94a3b8", mb: 2, lineHeight: 1.7 }}>AI 自动扫描 ERP 接口结构，生成 Business Graph Draft。人工工作坊确认后进入 Freeze。</Typography>
              {[["Business Graph Draft","已生成 · 待确认"],["核心流程节点","订单→工单→报工→结账 (11节点)"],["数据源覆盖","金蝶 ERP · 8张核心表"]].map(([k,v]) => (
                <Box key={k} sx={{ display: "flex", justifyContent: "space-between", pb: 1, borderBottom: "1px solid rgba(51,65,85,0.4)", mb: 1 }}>
                  <Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{k}</Typography>
                  <Typography sx={{ fontSize: 12, color: "#06b6d4", fontWeight: 600 }}>{v}</Typography>
                </Box>
              ))}
            </Paper>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(30,41,59,0.5)", border: "1px solid rgba(51,65,85,0.4)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#94a3b8", mb: 2 }}>Graph 节点预览</Typography>
              <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
                {["订单接收","工单创建","工序分配","报工录入","完工确认","ERP对账","入库记录"].map((n, i) => (
                  <Box key={n} sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                    <Box sx={{ width: 20, height: 20, borderRadius: "50%", bgcolor: "rgba(51,65,85,0.6)", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                      <Typography sx={{ fontSize: 10, color: "#94a3b8" }}>{i+1}</Typography>
                    </Box>
                    <Typography sx={{ fontSize: 12, color: "#cbd5e1" }}>{n}</Typography>
                  </Box>
                ))}
              </Box>
            </Paper>
          </Box>
        )}
        {activeStep === 3 && (
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2.5 }}>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(59,130,246,0.05)", border: "1px solid rgba(59,130,246,0.2)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#60a5fa", mb: 2, display: "flex", alignItems: "center", gap: 1 }}><Shuffle size={13} />Map · 字段映射</Typography>
              <TableContainer>
                <Table size="small">
                  <TableHead><TableRow><TableCell>OS 字段</TableCell><TableCell>ERP 字段</TableCell><TableCell>状态</TableCell></TableRow></TableHead>
                  <TableBody>
                    {[["work_order_id","bill_no","✅"],["qty_reported","actual_qty","✅"],["worker_id","emp_code","✅"],["line_code","dept_code","✅"],["timestamp","create_time","✅"]].map(([a,b,s]) => (
                      <TableRow key={a}><TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 11, color: "#06b6d4" }}>{a}</Typography></TableCell><TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 11, color: "#fbbf24" }}>{b}</Typography></TableCell><TableCell><Typography sx={{ color: "#34d399", fontSize: 12 }}>{s}</Typography></TableCell></TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </Paper>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(30,41,59,0.5)", border: "1px solid rgba(51,65,85,0.4)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#94a3b8", mb: 2 }}>映射规则摘要</Typography>
              <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
                {["5/5 核心字段映射完成，无缺失字段","timestamp 自动补 UTC+8 时区转换","worker_id 支持员工工号/扫码枪双入口","Override 规则绑定 Foundation Pack v2.1"].map(t => (
                  <Typography key={t} sx={{ fontSize: 12, color: "#94a3b8", lineHeight: 1.6 }}>• {t}</Typography>
                ))}
              </Box>
            </Paper>
          </Box>
        )}
        {activeStep === 4 && (
          <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 2.5 }}>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(245,158,11,0.05)", border: "1px solid rgba(245,158,11,0.2)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#fbbf24", mb: 1.5, display: "flex", alignItems: "center", gap: 1 }}><FileSignature size={13} />Prove 双签验证</Typography>
              <Typography sx={{ fontSize: 11, color: "#94a3b8", mb: 2, lineHeight: 1.7 }}>Prove 阶段需实施方 + 客户方双签确认。在 Shadow Mode 验证通过后方可开启生产写权限。</Typography>
              <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
                {[["实施方影子期签字", true], ["客户方业务对账双签", false]].map(([l, done]) => (
                  <Box key={l as string} sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", p: 1.25, borderRadius: 1, bgcolor: "rgba(30,41,59,0.6)", border: "1px solid rgba(51,65,85,0.5)" }}>
                    <Typography sx={{ fontSize: 11, color: "#94a3b8" }}>{l as string}</Typography>
                    {done ? <CheckCircle2 size={14} color="#34d399" /> : <Chip label="待签字" size="small" color="primary" sx={{ height: 18, fontSize: 9 }} />}
                  </Box>
                ))}
              </Box>
            </Paper>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(59,130,246,0.05)", border: "1px solid rgba(59,130,246,0.2)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#60a5fa", mb: 1.5, display: "flex", alignItems: "center", gap: 1 }}><Database size={13} />Studio 与 MCP 关系</Typography>
              <Typography sx={{ fontSize: 12, color: "#94a3b8", lineHeight: 1.7 }}>Studio 负责静态 Blueprint 配置与映射；MCP Gateway 负责运行时动态转换。MCP Y1 末内部 GA，Y2 逐步对外开放。</Typography>
            </Paper>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(30,41,59,0.5)", border: "1px solid rgba(51,65,85,0.4)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#94a3b8", mb: 1.5, display: "flex", alignItems: "center", gap: 1 }}><RefreshCw size={13} />数据回灌策略</Typography>
              <Typography sx={{ fontSize: 12, color: "#64748b", lineHeight: 1.7 }}>支持将历史 Execution Evidence 反向回灌至 Data Lake (L3)，用于流程优化建议。</Typography>
            </Paper>
          </Box>
        )}
        {activeStep === 5 && (
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2.5 }}>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(6,182,212,0.05)", border: "1px solid rgba(6,182,212,0.2)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#06b6d4", mb: 2, display: "flex", alignItems: "center", gap: 1 }}><Snowflake size={13} />Freeze · 图谱冻结</Typography>
              <Typography sx={{ fontSize: 12, color: "#94a3b8", mb: 2, lineHeight: 1.7 }}>Business Graph 冻结后版本锁定，变更需走 Change Request 并重新双签。</Typography>
              {[["冻结版本","Business Graph v1.0.0"],["变更流程","CR → 重走 Prove → 重新 Freeze"],["版本锁定","启用后自动锁定"]].map(([k,v]) => (
                <Box key={k} sx={{ display: "flex", justifyContent: "space-between", pb: 1, borderBottom: "1px solid rgba(51,65,85,0.4)", mb: 1 }}>
                  <Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{k}</Typography>
                  <Typography sx={{ fontSize: 12, color: "#06b6d4", fontWeight: 600 }}>{v}</Typography>
                </Box>
              ))}
            </Paper>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(30,41,59,0.5)", border: "1px solid rgba(51,65,85,0.4)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#94a3b8", mb: 2 }}>冻结前检查清单</Typography>
              {[["Shadow 运行 ≥14 天","待完成"],["对账通过率 ≥99%","待完成"],["Prove 双签完成","待签字"],["无未关闭 Drift","待清零"]].map(([l,v]) => (
                <Box key={l} sx={{ display: "flex", justifyContent: "space-between", mb: 1.5 }}>
                  <Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{l}</Typography>
                  <Typography sx={{ fontSize: 12, color: "#f59e0b", fontWeight: 600 }}>{v}</Typography>
                </Box>
              ))}
            </Paper>
          </Box>
        )}
        {activeStep === 6 && (
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2.5 }}>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(139,92,246,0.05)", border: "1px solid rgba(139,92,246,0.2)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#a78bfa", mb: 2, display: "flex", alignItems: "center", gap: 1 }}><Upload size={13} />Export · Package 导出</Typography>
              <Typography sx={{ fontSize: 12, color: "#94a3b8", mb: 2, lineHeight: 1.7 }}>将已验证的 Graph + RuleSet + Connector Config 打包为行业 Pack，注册至 Pack 市场供快速复制部署。</Typography>
              {[["导出目标","Pack 市场 / 私有仓库"],["包含资产","Business Graph + RuleSet + Connectors"],["版本策略","SemVer · Changelog 自动生成"]].map(([k,v]) => (
                <Box key={k} sx={{ display: "flex", justifyContent: "space-between", pb: 1, borderBottom: "1px solid rgba(51,65,85,0.4)", mb: 1 }}>
                  <Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{k}</Typography>
                  <Typography sx={{ fontSize: 12, color: "#a78bfa", fontWeight: 600 }}>{v}</Typography>
                </Box>
              ))}
            </Paper>
            <Paper sx={{ p: 2.5, bgcolor: "rgba(30,41,59,0.5)", border: "1px solid rgba(51,65,85,0.4)" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#94a3b8", mb: 2 }}>飞轮效应</Typography>
              {["每个成功实施的租户都沉淀为可复用 Pack","Pack 复用率提升 → 新客户实施成本↓","更多租户 → 更多场景 Pack → 更强护城河","当前已沉淀：Foundation Pack + Textile Pack"].map(t => (
                <Typography key={t} sx={{ fontSize: 12, color: "#94a3b8", lineHeight: 1.7 }}>• {t}</Typography>
              ))}
            </Paper>
          </Box>
        )}
      </Paper>

      {/* STU Rules */}
      <Box sx={{ mb: 3 }}>
        <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
          <AlertTriangle size={14} color="#ef4444" />STU 铁律自检（不可绕过）
        </Typography>
        <Box sx={{ display: "grid", gridTemplateColumns: "repeat(5,1fr)", gap: 2 }}>
          {STU_RULES.map(r => (
            <Paper key={r.code} sx={{ p: 2, ...GLASS, borderLeft: "4px solid #ef4444" }}>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 1.5 }}>
                <X size={13} color="#f87171" />
                <Typography sx={{ fontSize: 11, fontWeight: 700, color: "#f87171" }}>STU-{r.code}</Typography>
              </Box>
              <Typography sx={{ fontSize: 12, fontWeight: 700, color: "white", mb: 1, lineHeight: 1.4 }}>{r.title}</Typography>
              <Typography sx={{ fontSize: 10, color: "#64748b", lineHeight: 1.6 }}>{r.desc}</Typography>
            </Paper>
          ))}
        </Box>
      </Box>
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: 业务图谱 (Graph)
// ═══════════════════════════════════════════════════════════════════════════
function PageGraph() {
  return (
    <Box sx={{ flex: 1, overflowY: "auto", p: 3, bgcolor: "#020617" }}>
      <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", mb: 3 }}>
        <Box>
          <Typography sx={{ fontSize: 20, fontWeight: 900, color: "white", fontFamily: "'Exo 2',sans-serif" }}>业务图谱</Typography>
          <Typography sx={{ fontSize: 12, color: "#94a3b8", mt: 0.5 }}>Business Graph · 系统业务识别 · 链路资产化</Typography>
        </Box>
        <Chip label="D1 现网交付中" sx={{ bgcolor: "rgba(16,185,129,0.1)", color: "#10b981", border: "1px solid rgba(16,185,129,0.25)", fontWeight: 700 }} />
      </Box>

      {/* Graph types */}
      <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2 }}>图谱体系全览（5层演进路线）</Typography>
      <Box sx={{ display: "flex", flexDirection: "column", gap: 1.5, mb: 4 }}>
        {GRAPH_TYPES.map((g, i) => (
          <Paper key={g.name} sx={{ p: 2.5, ...GLASS, borderLeft: `4px solid ${g.color}`, ...(g.highlight && { boxShadow: `0 0 20px ${g.color}22` }) }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 2 }}>
              <Box sx={{ width: 28, height: 28, borderRadius: "50%", bgcolor: `${g.color}20`, border: `2px solid ${g.color}`, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                <Typography sx={{ fontSize: 10, fontWeight: 700, color: g.color }}>{i+1}</Typography>
              </Box>
              <Box sx={{ flex: 1 }}>
                <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
                  <Typography sx={{ fontSize: 14, fontWeight: 700, color: g.highlight ? "#e2e8f0" : "#94a3b8" }}>{g.name}</Typography>
                  <Chip label={g.phase} size="small" sx={{ height: 18, fontSize: 9, bgcolor: `${g.color}18`, color: g.color, fontWeight: 700 }} />
                  {g.highlight && <Chip label="当前核心交付" size="small" color="success" sx={{ height: 18, fontSize: 9, fontWeight: 700 }} />}
                </Box>
                <Typography sx={{ fontSize: 12, color: "#64748b", mt: 0.5 }}>{g.desc}</Typography>
              </Box>
            </Box>
          </Paper>
        ))}
      </Box>

      {/* Systems connectivity */}
      <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2 }}>已连接系统 · 实时状态</Typography>
      <Box sx={{ display: "grid", gridTemplateColumns: "repeat(5,1fr)", gap: 2 }}>
        {SYSTEMS.map(s => (
          <Paper key={s.id} sx={{ p: 2, ...GLASS, textAlign: "center" }}>
            <Box sx={{ width: 36, height: 36, borderRadius: "50%", bgcolor: `${s.color}18`, border: `2px solid ${s.color}`, display: "flex", alignItems: "center", justifyContent: "center", mx: "auto", mb: 1.5 }}>
              <Typography sx={{ fontSize: 11, fontWeight: 700, color: s.color }}>{s.id}</Typography>
            </Box>
            <Box sx={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 0.75, mb: 0.5 }}>
              <Box sx={{ width: 6, height: 6, borderRadius: "50%", bgcolor: s.status === "online" ? "#10b981" : "#f59e0b" }} />
              <Typography sx={{ fontSize: 10, color: s.status === "online" ? "#10b981" : "#f59e0b" }}>{s.status}</Typography>
            </Box>
            <Typography sx={{ fontSize: 11, color: "#64748b", fontFamily: "monospace" }}>延迟 {s.lat}</Typography>
          </Paper>
        ))}
      </Box>
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: 工单管理 (Work Orders)
// ═══════════════════════════════════════════════════════════════════════════
function PageWorkOrders() {
  const [orders, setOrders] = useState(WORK_ORDERS.map(w => ({ ...w })));
  const [filter, setFilter] = useState<"all"|"issued"|"in_progress"|"completed"|"verified"|"drift">("all");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<typeof orders[0] | null>(null);
  const [showNew, setShowNew] = useState(false);
  const [newForm, setNewForm] = useState({ product: "", qty: "", line: "", tenant: "哈森制造", path: "A" as "A"|"B"|"C" });

  const filtered = orders.filter(w => {
    const matchStatus = filter === "all" || w.status === filter;
    const matchSearch = w.id.includes(search) || w.product.includes(search) || w.tenant.includes(search);
    return matchStatus && matchSearch;
  });

  const counts = {
    all: orders.length,
    issued: orders.filter(w => w.status === "issued").length,
    in_progress: orders.filter(w => w.status === "in_progress").length,
    completed: orders.filter(w => w.status === "completed").length,
    verified: orders.filter(w => w.status === "verified").length,
    drift: orders.filter(w => w.status === "drift").length,
  };

  const updateStatus = (id: string, status: typeof orders[0]["status"]) => {
    setOrders(os => os.map(o => o.id === id ? { ...o, status } : o));
    setSelected(s => s && s.id === id ? { ...s, status } : s);
  };

  const createOrder = () => {
    if (!newForm.product.trim() || !newForm.qty) return;
    const nextId = `WO-2026-${String(parseInt(orders[0].id.split("-")[2]) + 1).padStart(5, "0")}`;
    const now = new Date();
    const fmt = (d: Date) => `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")} ${String(d.getHours()).padStart(2,"0")}:${String(d.getMinutes()).padStart(2,"0")}`;
    const due = new Date(now.getTime() + 8 * 3600 * 1000);
    setOrders(os => [{ id: nextId, tenant: newForm.tenant, product: newForm.product, qty: parseInt(newForm.qty)||0, done: 0, path: newForm.path, status: "issued", line: newForm.line || "待分配", created: fmt(now), due: fmt(due) }, ...os]);
    setNewForm({ product: "", qty: "", line: "", tenant: "哈森制造", path: "A" });
    setShowNew(false);
  };

  const TABS = [["all","全部"],["issued","已下发"],["in_progress","执行中"],["completed","完工"],["verified","已对账"],["drift","Drift"]] as const;

  return (
    <Box sx={{ flex: 1, overflow: "hidden", display: "flex", flexDirection: "column", bgcolor: "#020617" }}>
      {/* Header */}
      <Box sx={{ px: 3, py: 1.5, borderBottom: "1px solid rgba(51,65,85,0.5)", display: "flex", alignItems: "center", justifyContent: "space-between", bgcolor: "rgba(15,23,42,0.6)" }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
          <Typography sx={{ fontSize: 14, fontWeight: 700, color: "white" }}>工单管理</Typography>
          <Chip label={`${orders.length} 条工单`} size="small" sx={{ bgcolor: "rgba(59,130,246,0.1)", color: "#60a5fa", fontWeight: 700, fontSize: 10 }} />
        </Box>
        <Box sx={{ display: "flex", gap: 1.5, alignItems: "center" }}>
          <TextField size="small" value={search} onChange={e => setSearch(e.target.value)} placeholder="搜索工单/产品/租户…"
            InputProps={{ startAdornment: <Search size={14} color="#64748b" style={{ marginRight: 8 }} /> }}
            sx={{ width: 220, "& .MuiOutlinedInput-root": { fontSize: 12, bgcolor: "rgba(15,23,42,0.8)", "& fieldset": { borderColor: "rgba(51,65,85,0.7)" } } }} />
          <Button variant="contained" size="small" startIcon={<AddRounded />} onClick={() => setShowNew(true)} sx={{ fontSize: 12 }}>新建工单</Button>
        </Box>
      </Box>

      {/* Tabs */}
      <Box sx={{ px: 3, borderBottom: "1px solid rgba(51,65,85,0.5)", bgcolor: "rgba(15,23,42,0.4)" }}>
        <Tabs value={filter} onChange={(_, v) => setFilter(v)} sx={{ minHeight: 42, "& .MuiTabs-indicator": { bgcolor: "#3b82f6" } }}>
          {TABS.map(([k, label]) => (
            <Tab key={k} value={k} label={`${label} (${counts[k as keyof typeof counts]})`}
              sx={{ fontSize: 12, color: "#64748b", "&.Mui-selected": { color: "#3b82f6" }, minHeight: 42, px: 2 }} />
          ))}
        </Tabs>
      </Box>

      {/* Table */}
      <Box sx={{ flex: 1, overflowY: "auto", p: 2.5 }}>
        <TableContainer component={Paper} sx={{ ...GLASS, borderRadius: 2 }}>
          <Table size="small">
            <TableHead>
              <TableRow>
                {["工单号","租户","产品","数量/进度","写入路径","产线","状态","截止时间","操作"].map(h => <TableCell key={h}>{h}</TableCell>)}
              </TableRow>
            </TableHead>
            <TableBody>
              {filtered.map(w => {
                const cfg = WO_STATUS_CFG[w.status as keyof typeof WO_STATUS_CFG];
                const pct = w.qty > 0 ? (w.done / w.qty) * 100 : 0;
                return (
                  <TableRow key={w.id} hover>
                    <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 12, color: "#60a5fa" }}>{w.id}</Typography></TableCell>
                    <TableCell><Typography sx={{ fontSize: 12, color: "#cbd5e1" }}>{w.tenant}</Typography></TableCell>
                    <TableCell><Typography sx={{ fontSize: 13, fontWeight: 600, color: "white" }}>{w.product}</Typography></TableCell>
                    <TableCell sx={{ minWidth: 140 }}>
                      <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                        <LinearProgress variant="determinate" value={pct}
                          sx={{ flex: 1, height: 5, borderRadius: 3, bgcolor: "rgba(51,65,85,0.5)", "& .MuiLinearProgress-bar": { bgcolor: cfg.color, transition: "none" } }} />
                        <Typography sx={{ fontSize: 10, color: "#94a3b8", flexShrink: 0 }}>{w.done}/{w.qty}</Typography>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Typography sx={{ fontFamily: "monospace", fontSize: 12, fontWeight: 700, color: w.path === "A" ? "#f59e0b" : w.path === "B" ? "#3b82f6" : "#8b5cf6" }}>Path {w.path}</Typography>
                    </TableCell>
                    <TableCell><Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{w.line}</Typography></TableCell>
                    <TableCell><Chip label={cfg.label} size="small" sx={{ height: 20, fontSize: 10, bgcolor: cfg.bg, color: cfg.color, fontWeight: 700 }} /></TableCell>
                    <TableCell><Typography sx={{ fontSize: 11, color: "#64748b" }}>{w.due}</Typography></TableCell>
                    <TableCell><Button size="small" sx={{ fontSize: 11, color: "#60a5fa", minWidth: 0 }} onClick={() => setSelected(w)}>详情</Button></TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
          {filtered.length === 0 && <Box sx={{ py: 5, textAlign: "center" }}><Typography sx={{ color: "#64748b", fontSize: 13 }}>无匹配工单</Typography></Box>}
        </TableContainer>
      </Box>

      {/* Detail dialog */}
      <Dialog open={!!selected} onClose={() => setSelected(null)} maxWidth="sm" fullWidth>
        {selected && (<>
          <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <Box>
              <Typography sx={{ fontWeight: 700, color: "white" }}>{selected.id}</Typography>
              <Typography sx={{ fontSize: 12, color: "#64748b" }}>{selected.product} · {selected.tenant}</Typography>
            </Box>
            <IconButton onClick={() => setSelected(null)} size="small"><CloseRounded sx={{ fontSize: 18, color: "#64748b" }} /></IconButton>
          </DialogTitle>
          <DialogContent dividers sx={{ borderColor: "rgba(51,65,85,0.5)" }}>
            <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 2, mb: 2.5 }}>
              {[
                ["状态", WO_STATUS_CFG[selected.status as keyof typeof WO_STATUS_CFG].label, WO_STATUS_CFG[selected.status as keyof typeof WO_STATUS_CFG].color],
                ["写入路径", `Path ${selected.path}`, "#f59e0b"],
                ["产线", selected.line, "#94a3b8"],
              ].map(([l,v,c]) => (
                <Box key={l}><Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.5 }}>{l}</Typography><Typography sx={{ fontSize: 13, fontWeight: 700, color: c }}>{v}</Typography></Box>
              ))}
            </Box>
            <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 1 }}>执行进度</Typography>
            <Box sx={{ display: "flex", alignItems: "center", gap: 2, mb: 2.5 }}>
              <LinearProgress variant="determinate" value={selected.qty > 0 ? (selected.done/selected.qty)*100 : 0}
                sx={{ flex: 1, height: 10, borderRadius: 5, bgcolor: "rgba(51,65,85,0.5)", "& .MuiLinearProgress-bar": { bgcolor: WO_STATUS_CFG[selected.status as keyof typeof WO_STATUS_CFG].color } }} />
              <Typography sx={{ fontSize: 14, fontWeight: 700, color: "white", flexShrink: 0 }}>{selected.done}/{selected.qty} 件</Typography>
            </Box>
            <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2, mb: 2 }}>
              <Box><Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.5 }}>创建时间</Typography><Typography sx={{ fontSize: 12, color: "#cbd5e1" }}>{selected.created}</Typography></Box>
              <Box><Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.5 }}>截止时间</Typography><Typography sx={{ fontSize: 12, color: "#cbd5e1" }}>{selected.due}</Typography></Box>
            </Box>
            {selected.status === "drift" && (
              <Paper sx={{ p: 1.5, bgcolor: "rgba(239,68,68,0.06)", border: "1px solid rgba(239,68,68,0.3)", borderRadius: 1.5, mb: 2 }}>
                <Typography sx={{ fontSize: 12, color: "#f87171", fontWeight: 700, display: "flex", alignItems: "center", gap: 1 }}><AlertTriangle size={14} />该工单存在对账差异，请前往财务对账处置</Typography>
              </Paper>
            )}
            <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 1 }}>状态操作</Typography>
            <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
              {selected.status === "issued" && <Button size="small" variant="outlined" color="warning" onClick={() => updateStatus(selected.id, "in_progress")}>▶ 开始执行</Button>}
              {selected.status === "in_progress" && <Button size="small" variant="outlined" color="info" onClick={() => updateStatus(selected.id, "completed")}>✓ 标记完工</Button>}
              {selected.status === "completed" && <Button size="small" variant="outlined" color="success" onClick={() => updateStatus(selected.id, "verified")}>✓✓ 确认对账</Button>}
              {selected.status === "drift" && <Button size="small" variant="outlined" onClick={() => updateStatus(selected.id, "completed")}>重置为完工</Button>}
            </Box>
          </DialogContent>
          <DialogActions sx={{ borderTop: "1px solid rgba(51,65,85,0.5)", px: 2.5, py: 1 }}>
            <Button onClick={() => setSelected(null)} sx={{ color: "#94a3b8" }}>关闭</Button>
          </DialogActions>
        </>)}
      </Dialog>

      {/* New order dialog */}
      <Dialog open={showNew} onClose={() => setShowNew(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Typography sx={{ fontWeight: 700, color: "white" }}>新建工单</Typography>
          <IconButton onClick={() => setShowNew(false)} size="small"><CloseRounded sx={{ fontSize: 18, color: "#64748b" }} /></IconButton>
        </DialogTitle>
        <DialogContent dividers sx={{ borderColor: "rgba(51,65,85,0.5)", display: "flex", flexDirection: "column", gap: 2.5 }}>
          <FormControl size="small" fullWidth>
            <InputLabel>租户</InputLabel>
            <Select value={newForm.tenant} label="租户" onChange={e => setNewForm(f => ({ ...f, tenant: e.target.value }))}>
              {["哈森制造","先锋电子","明光机械"].map(t => <MenuItem key={t} value={t}>{t}</MenuItem>)}
            </Select>
          </FormControl>
          <TextField required fullWidth size="small" label="产品名称" value={newForm.product} onChange={e => setNewForm(f => ({ ...f, product: e.target.value }))} placeholder="例：连衣裙·红·XL" />
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2 }}>
            <TextField required fullWidth size="small" type="number" label="计划数量" value={newForm.qty} onChange={e => setNewForm(f => ({ ...f, qty: e.target.value }))} />
            <TextField fullWidth size="small" label="产线" value={newForm.line} onChange={e => setNewForm(f => ({ ...f, line: e.target.value }))} placeholder="例：A线" />
          </Box>
          <Box>
            <Typography sx={{ fontSize: 12, color: "#94a3b8", mb: 1, fontWeight: 600 }}>写入路径</Typography>
            <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 1 }}>
              {(["A","B","C"] as const).map(p => (
                <Button key={p} variant={newForm.path === p ? "contained" : "outlined"} size="small" onClick={() => setNewForm(f => ({ ...f, path: p }))}
                  sx={{ py: 1.25, fontSize: 12, flexDirection: "column" }}>
                  <span>Path {p}</span>
                  <span style={{ fontSize: 10, opacity: 0.75 }}>{p === "A" ? "ERP写" : p === "B" ? "MES写" : "内置账本"}</span>
                </Button>
              ))}
            </Box>
          </Box>
        </DialogContent>
        <DialogActions sx={{ borderTop: "1px solid rgba(51,65,85,0.5)", px: 2.5, py: 1 }}>
          <Button onClick={() => setShowNew(false)} sx={{ color: "#94a3b8" }}>取消</Button>
          <Button variant="contained" disabled={!newForm.product.trim() || !newForm.qty} onClick={createOrder}>下发工单</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: 财务对账 (Finance)
// ═══════════════════════════════════════════════════════════════════════════
function PageFinance() {
  const [records, setRecords] = useState(FINANCE_RECORDS.map(r => ({ ...r })));
  const [tab, setTab] = useState<"all"|"pending"|"resolved"|"ok">("all");
  const [erpInput, setErpInput] = useState<{ id: string; value: string } | null>(null);

  const filtered = tab === "all" ? records : records.filter(r => r.status === tab);
  const pending = records.filter(r => r.status === "pending");
  const totalDrift = pending.reduce((s, r) => s + r.amount, 0);

  const resolve = (id: string, mode: "confirm"|"void"|"erp") => {
    if (mode === "erp") { setErpInput({ id, value: "" }); return; }
    setRecords(rs => rs.map(r => r.id === id ? { ...r, status: "resolved", handler: "财务专员", diff: mode === "void" ? 0 : r.diff, amount: mode === "void" ? 0 : r.amount } : r));
  };

  const submitErp = () => {
    if (!erpInput) return;
    const qty = parseInt(erpInput.value);
    if (isNaN(qty)) return;
    setRecords(rs => rs.map(r => {
      if (r.id !== erpInput.id) return r;
      const diff = Math.abs(r.osQty - qty);
      return { ...r, erpQty: qty, diff, amount: diff * 300, status: diff === 0 ? "ok" : "resolved", handler: "财务专员" };
    }));
    setErpInput(null);
  };

  const statusCfg = {
    pending:  { label: "待处置", color: "#ef4444", bg: "rgba(239,68,68,0.1)"  },
    resolved: { label: "已处置", color: "#f59e0b", bg: "rgba(245,158,11,0.1)" },
    ok:       { label: "一致",   color: "#10b981", bg: "rgba(16,185,129,0.1)" },
  };

  const barOption = {
    backgroundColor: "transparent",
    grid: { left: 4, right: 4, top: 8, bottom: 20, containLabel: true },
    xAxis: { type: "category", data: records.map(r => r.id.slice(-4)), axisLabel: { color: "#475569", fontSize: 9 }, axisLine: { lineStyle: { color: "#334155" } }, splitLine: { show: false } },
    yAxis: { type: "value", axisLabel: { color: "#475569", fontSize: 9 }, splitLine: { lineStyle: { color: "rgba(51,65,85,0.3)" } } },
    series: [{
      type: "bar", barMaxWidth: 28,
      data: records.map(r => ({ value: r.amount, itemStyle: { color: r.status === "pending" ? "#ef4444" : r.status === "resolved" ? "#f59e0b" : "#10b981" } })),
    }],
    tooltip: { trigger: "axis", backgroundColor: "#0f172a", borderColor: "#334155", textStyle: { color: "#e2e8f0", fontSize: 11 } },
  };

  return (
    <Box sx={{ flex: 1, overflowY: "auto", p: 3, bgcolor: "#020617" }}>
      <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", mb: 3 }}>
        <Box>
          <Typography sx={{ fontSize: 20, fontWeight: 900, color: "white", fontFamily: "'Exo 2',sans-serif" }}>财务对账</Typography>
          <Typography sx={{ fontSize: 12, color: "#94a3b8", mt: 0.5 }}>ExecutionEvidence vs ERP · Drift 处置台</Typography>
        </Box>
        <Button variant="outlined" size="small" startIcon={<Upload size={13} />} sx={{ fontSize: 12, color: "#94a3b8", borderColor: "rgba(51,65,85,0.7)" }}>导出报表</Button>
      </Box>

      {/* Stats + chart */}
      <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr) 1.5fr", gap: 2, mb: 3 }}>
        {[
          { label: "本周执行笔数",   val: String(records.length),           color: "#3b82f6" },
          { label: "待处置 Drift",   val: String(pending.length),           color: "#ef4444" },
          { label: "对账一致率",     val: `${Math.round((records.filter(r=>r.diff===0).length/records.length)*100)}%`, color: "#10b981" },
        ].map(k => (
          <Paper key={k.label} sx={{ p: 2.5, ...GLASS, borderLeft: `4px solid ${k.color}` }}>
            <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.75 }}>{k.label}</Typography>
            <Typography sx={{ fontSize: 28, fontWeight: 700, color: "white" }}>{k.val}</Typography>
          </Paper>
        ))}
        <Paper sx={{ p: 2, ...GLASS }}>
          <Typography sx={{ fontSize: 11, fontWeight: 700, color: "white", mb: 1 }}>差额分布</Typography>
          <ReactECharts echarts={echarts} option={barOption} style={{ height: 70 }} />
        </Paper>
      </Box>

      {/* Drift queue */}
      {pending.length > 0 && (
        <Paper sx={{ p: 2.5, ...GLASS, borderLeft: "4px solid #ef4444", mb: 3 }}>
          <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
            <AlertTriangle size={14} color="#f87171" />待处置 Drift ({pending.length} 条)
          </Typography>
          <Box sx={{ display: "flex", flexDirection: "column", gap: 1.5 }}>
            {pending.map(r => (
              <Box key={r.id} sx={{ display: "flex", alignItems: "center", gap: 2, p: 2, borderRadius: 1.5, border: "1px solid rgba(239,68,68,0.2)", bgcolor: "rgba(239,68,68,0.04)" }}>
                <Box sx={{ flex: 1 }}>
                  <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, mb: 0.5 }}>
                    <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white" }}>{r.woId}</Typography>
                    <Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{r.tenant} · {r.product}</Typography>
                  </Box>
                  <Box sx={{ display: "flex", gap: 3 }}>
                    <Typography sx={{ fontSize: 12, color: "#94a3b8" }}>OS <strong style={{ color: "white" }}>{r.osQty}</strong> 件</Typography>
                    <Typography sx={{ fontSize: 12, color: "#94a3b8" }}>ERP <strong style={{ color: "#f87171" }}>{r.erpQty}</strong> 件</Typography>
                    <Typography sx={{ fontSize: 12, color: "#f87171", fontWeight: 700 }}>差 {r.diff} 件 · ¥{r.amount.toLocaleString()}</Typography>
                  </Box>
                </Box>
                <Box sx={{ display: "flex", gap: 1, flexShrink: 0 }}>
                  <Button size="small" variant="outlined" color="success" onClick={() => resolve(r.id, "confirm")} sx={{ fontSize: 11 }}>确认差异</Button>
                  <Button size="small" variant="outlined" onClick={() => resolve(r.id, "erp")} sx={{ fontSize: 11 }}>补录 ERP</Button>
                  <Button size="small" variant="outlined" color="warning" onClick={() => resolve(r.id, "void")} sx={{ fontSize: 11 }}>发起冲销</Button>
                </Box>
              </Box>
            ))}
          </Box>
        </Paper>
      )}

      {pending.length === 0 && (
        <Paper sx={{ p: 2, ...GLASS, borderLeft: "4px solid #10b981", display: "flex", alignItems: "center", gap: 1.5, mb: 3 }}>
          <CheckCircle2 size={18} color="#10b981" />
          <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#10b981" }}>所有 Drift 已处置完毕，对账一致</Typography>
        </Paper>
      )}

      {/* Table with tabs */}
      <Box sx={{ display: "flex", gap: 1, mb: 2 }}>
        {(["all","pending","resolved","ok"] as const).map(t => (
          <Button key={t} variant={tab === t ? "contained" : "text"} size="small" onClick={() => setTab(t)}
            sx={{ fontSize: 11, bgcolor: tab === t ? "#3b82f6" : "rgba(30,41,59,0.5)", color: tab === t ? "white" : "#64748b" }}>
            {t === "all" ? `全部 (${records.length})` : `${statusCfg[t].label} (${records.filter(r=>r.status===t).length})`}
          </Button>
        ))}
      </Box>

      <TableContainer component={Paper} sx={{ ...GLASS, borderRadius: 2 }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              {["对账单号","工单号","租户","产品","OS数量","ERP数量","差异","差额","状态","时间"].map(h => <TableCell key={h}>{h}</TableCell>)}
            </TableRow>
          </TableHead>
          <TableBody>
            {filtered.map(r => {
              const cfg = statusCfg[r.status as keyof typeof statusCfg];
              return (
                <TableRow key={r.id} hover>
                  <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 11, color: "#60a5fa" }}>{r.id}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 11, color: "#cbd5e1" }}>{r.woId}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontSize: 12 }}>{r.tenant}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontSize: 12 }}>{r.product}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontSize: 12, fontWeight: 600, color: "white" }}>{r.osQty}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontSize: 12, color: r.diff > 0 ? "#f87171" : "#10b981" }}>{r.erpQty}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontSize: 12, fontWeight: 700, color: r.diff > 0 ? "#f87171" : "#10b981" }}>{r.diff > 0 ? `+${r.diff}` : "0"}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontSize: 12, color: r.amount > 0 ? "#f87171" : "#10b981" }}>{r.amount > 0 ? `¥${r.amount.toLocaleString()}` : "—"}</Typography></TableCell>
                  <TableCell><Chip label={cfg.label} size="small" sx={{ height: 20, fontSize: 10, bgcolor: cfg.bg, color: cfg.color, fontWeight: 700 }} /></TableCell>
                  <TableCell><Typography sx={{ fontSize: 11, color: "#64748b" }}>{r.time}</Typography></TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>

      {/* ERP input dialog */}
      <Dialog open={!!erpInput} onClose={() => setErpInput(null)} maxWidth="xs" fullWidth>
        <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Typography sx={{ fontWeight: 700, color: "white" }}>补录 ERP 数量</Typography>
          <IconButton onClick={() => setErpInput(null)} size="small"><CloseRounded sx={{ fontSize: 18, color: "#64748b" }} /></IconButton>
        </DialogTitle>
        <DialogContent sx={{ pt: 2 }}>
          <TextField fullWidth type="number" label="ERP 实际入账件数" autoFocus value={erpInput?.value ?? ""} onChange={e => setErpInput(v => v ? { ...v, value: e.target.value } : v)} />
        </DialogContent>
        <DialogActions sx={{ px: 2.5, py: 1.5 }}>
          <Button onClick={() => setErpInput(null)} sx={{ color: "#94a3b8" }}>取消</Button>
          <Button variant="contained" onClick={submitErp}>确认</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: Pack管理 (Packs)
// ═══════════════════════════════════════════════════════════════════════════
function PagePacks() {
  const [packs, setPacks] = useState(PACKS.map(p => ({ ...p })));
  const [typeFilter, setTypeFilter] = useState<"all"|"L1"|"L2"|"L3">("all");
  const [selectedPack, setSelectedPack] = useState<typeof packs[0] | null>(null);
  const [showNew, setShowNew] = useState(false);
  const [showDeploy, setShowDeploy] = useState<typeof packs[0] | null>(null);
  const [newPack, setNewPack] = useState({ name: "", type: "L1" as "L1"|"L2"|"L3", version: "v1.0.0", desc: "" });
  const [deployTenant, setDeployTenant] = useState("哈森制造");

  const visible = typeFilter === "all" ? packs : packs.filter(p => p.type === typeFilter);
  const statusCfg = {
    published: { label: "已发布", color: "#10b981" },
    beta:      { label: "Beta",   color: "#f59e0b" },
    draft:     { label: "草稿",   color: "#64748b" },
  };
  const typeCfg = { L1: { label: "场景包", color: "#3b82f6" }, L2: { label: "能力包", color: "#10b981" }, L3: { label: "连接器", color: "#f59e0b" } };

  const createPack = () => {
    if (!newPack.name.trim()) return;
    setPacks(ps => [...ps, { id: `pk-${String(ps.length+1).padStart(3,"0")}`, ...newPack, tenants: 0, status: "draft" }]);
    setNewPack({ name: "", type: "L1", version: "v1.0.0", desc: "" });
    setShowNew(false);
  };

  const deployPack = () => {
    if (!showDeploy) return;
    setPacks(ps => ps.map(p => p.id === showDeploy.id ? { ...p, tenants: p.tenants + 1 } : p));
    setShowDeploy(null);
  };

  return (
    <Box sx={{ flex: 1, overflowY: "auto", p: 3, bgcolor: "#020617" }}>
      <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", mb: 3 }}>
        <Box>
          <Typography sx={{ fontSize: 20, fontWeight: 900, color: "white", fontFamily: "'Exo 2',sans-serif" }}>Pack管理</Typography>
          <Typography sx={{ fontSize: 12, color: "#94a3b8", mt: 0.5 }}>Pack 三层模块体系 · 版本管理 · 租户部署</Typography>
        </Box>
        <Button variant="contained" size="small" startIcon={<AddRounded />} onClick={() => setShowNew(true)} sx={{ fontSize: 12 }}>新建 Pack</Button>
      </Box>

      {/* Type stats */}
      <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 2, mb: 3 }}>
        {(["L1","L2","L3"] as const).map(t => {
          const tc = typeCfg[t];
          const ps = packs.filter(p => p.type === t);
          return (
            <Paper key={t} sx={{ p: 2.5, ...GLASS, borderLeft: `4px solid ${tc.color}` }}>
              <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.75 }}>Pack-{t} · {tc.label}</Typography>
              <Box sx={{ display: "flex", alignItems: "baseline", justifyContent: "space-between" }}>
                <Typography sx={{ fontSize: 28, fontWeight: 700, color: "white" }}>{ps.length}</Typography>
                <Typography sx={{ fontSize: 12, color: "#64748b" }}>{ps.filter(p=>p.status==="published").length} 已发布</Typography>
              </Box>
            </Paper>
          );
        })}
      </Box>

      {/* Filter tabs */}
      <Box sx={{ display: "flex", gap: 1, mb: 2 }}>
        {(["all","L1","L2","L3"] as const).map(t => (
          <Button key={t} size="small" variant={typeFilter === t ? "contained" : "outlined"}
            onClick={() => setTypeFilter(t)}
            sx={{ fontSize: 11, borderColor: "rgba(51,65,85,0.7)", color: typeFilter === t ? "white" : "#64748b" }}>
            {t === "all" ? `全部 (${packs.length})` : `Pack-${t} · ${typeCfg[t].label} (${packs.filter(p=>p.type===t).length})`}
          </Button>
        ))}
      </Box>

      <TableContainer component={Paper} sx={{ ...GLASS, borderRadius: 2 }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              {["Pack 名称","类型","版本","已部署租户","状态","描述","操作"].map(h => <TableCell key={h}>{h}</TableCell>)}
            </TableRow>
          </TableHead>
          <TableBody>
            {visible.map(p => {
              const tc = typeCfg[p.type as "L1"|"L2"|"L3"];
              const sc = statusCfg[p.status as keyof typeof statusCfg];
              return (
                <TableRow key={p.id} hover>
                  <TableCell><Typography sx={{ fontSize: 13, fontWeight: 700, color: "white" }}>{p.name}</Typography></TableCell>
                  <TableCell><Chip label={`${p.type} · ${tc.label}`} size="small" sx={{ height: 20, fontSize: 10, bgcolor: `${tc.color}18`, color: tc.color, fontWeight: 700 }} /></TableCell>
                  <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 12, color: "#94a3b8" }}>{p.version}</Typography></TableCell>
                  <TableCell><Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{p.tenants} 个租户</Typography></TableCell>
                  <TableCell><Chip label={sc.label} size="small" sx={{ height: 20, fontSize: 10, bgcolor: `${sc.color}18`, color: sc.color, fontWeight: 700 }} /></TableCell>
                  <TableCell><Typography sx={{ fontSize: 11, color: "#64748b", maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{p.desc}</Typography></TableCell>
                  <TableCell>
                    <Box sx={{ display: "flex", gap: 1 }}>
                      <Button size="small" sx={{ fontSize: 11, color: "#60a5fa", minWidth: 0 }} onClick={() => setSelectedPack(p)}>详情</Button>
                      <Button size="small" sx={{ fontSize: 11, color: "#34d399", minWidth: 0 }} onClick={() => setShowDeploy(p)}>部署</Button>
                    </Box>
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>

      {/* Pack detail dialog */}
      <Dialog open={!!selectedPack} onClose={() => setSelectedPack(null)} maxWidth="sm" fullWidth>
        {selectedPack && (<>
          <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <Box>
              <Typography sx={{ fontWeight: 700, color: "white" }}>{selectedPack.name}</Typography>
              <Typography sx={{ fontSize: 12, color: "#64748b" }}>{selectedPack.version} · Pack-{selectedPack.type}</Typography>
            </Box>
            <IconButton onClick={() => setSelectedPack(null)} size="small"><CloseRounded sx={{ fontSize: 18, color: "#64748b" }} /></IconButton>
          </DialogTitle>
          <DialogContent dividers sx={{ borderColor: "rgba(51,65,85,0.5)" }}>
            <Typography sx={{ fontSize: 13, color: "#cbd5e1", lineHeight: 1.7, mb: 2 }}>{selectedPack.desc}</Typography>
            <Box sx={{ display: "grid", gridTemplateColumns: "repeat(2,1fr)", gap: 2 }}>
              {[["类型", `Pack-${selectedPack.type} · ${typeCfg[selectedPack.type as "L1"|"L2"|"L3"].label}`, typeCfg[selectedPack.type as "L1"|"L2"|"L3"].color],
                ["状态", statusCfg[selectedPack.status as keyof typeof statusCfg].label, statusCfg[selectedPack.status as keyof typeof statusCfg].color],
                ["已部署", `${selectedPack.tenants} 个租户`, "#94a3b8"],
                ["版本", selectedPack.version, "#06b6d4"]].map(([l,v,c]) => (
                <Box key={l}><Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.5 }}>{l}</Typography><Typography sx={{ fontSize: 13, fontWeight: 700, color: c }}>{v}</Typography></Box>
              ))}
            </Box>
          </DialogContent>
          <DialogActions sx={{ borderTop: "1px solid rgba(51,65,85,0.5)", px: 2.5, py: 1 }}>
            <Button onClick={() => setSelectedPack(null)} sx={{ color: "#94a3b8" }}>关闭</Button>
            <Button variant="contained" onClick={() => { setShowDeploy(selectedPack); setSelectedPack(null); }}>部署到租户</Button>
          </DialogActions>
        </>)}
      </Dialog>

      {/* New pack dialog */}
      <Dialog open={showNew} onClose={() => setShowNew(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Typography sx={{ fontWeight: 700, color: "white" }}>新建 Pack</Typography>
          <IconButton onClick={() => setShowNew(false)} size="small"><CloseRounded sx={{ fontSize: 18, color: "#64748b" }} /></IconButton>
        </DialogTitle>
        <DialogContent dividers sx={{ borderColor: "rgba(51,65,85,0.5)", display: "flex", flexDirection: "column", gap: 2.5 }}>
          <TextField required fullWidth label="Pack 名称" value={newPack.name} onChange={e => setNewPack(f => ({ ...f, name: e.target.value }))} placeholder="例：Voice Report Capability" />
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 2 }}>
            <Box>
              <Typography sx={{ fontSize: 12, color: "#94a3b8", mb: 1, fontWeight: 600 }}>Pack 层级</Typography>
              <Box sx={{ display: "flex", gap: 1 }}>
                {(["L1","L2","L3"] as const).map(t => (
                  <Button key={t} variant={newPack.type === t ? "contained" : "outlined"} size="small" onClick={() => setNewPack(f => ({ ...f, type: t }))} sx={{ flex: 1, fontSize: 12 }}>{t}</Button>
                ))}
              </Box>
            </Box>
            <TextField label="版本号" value={newPack.version} onChange={e => setNewPack(f => ({ ...f, version: e.target.value }))} placeholder="v1.0.0" />
          </Box>
          <TextField multiline rows={2} fullWidth label="描述" value={newPack.desc} onChange={e => setNewPack(f => ({ ...f, desc: e.target.value }))} placeholder="简述 Pack 功能与适用场景" />
        </DialogContent>
        <DialogActions sx={{ borderTop: "1px solid rgba(51,65,85,0.5)", px: 2.5, py: 1 }}>
          <Button onClick={() => setShowNew(false)} sx={{ color: "#94a3b8" }}>取消</Button>
          <Button variant="contained" disabled={!newPack.name.trim()} onClick={createPack}>创建草稿</Button>
        </DialogActions>
      </Dialog>

      {/* Deploy dialog */}
      <Dialog open={!!showDeploy} onClose={() => setShowDeploy(null)} maxWidth="xs" fullWidth>
        <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Box>
            <Typography sx={{ fontWeight: 700, color: "white" }}>部署 Pack 到租户</Typography>
            {showDeploy && <Typography sx={{ fontSize: 12, color: "#64748b" }}>{showDeploy.name}</Typography>}
          </Box>
          <IconButton onClick={() => setShowDeploy(null)} size="small"><CloseRounded sx={{ fontSize: 18, color: "#64748b" }} /></IconButton>
        </DialogTitle>
        <DialogContent sx={{ pt: 2, display: "flex", flexDirection: "column", gap: 1 }}>
          {["哈森制造","先锋电子","明光机械"].map(t => (
            <Button key={t} fullWidth variant={deployTenant === t ? "outlined" : "text"} onClick={() => setDeployTenant(t)}
              sx={{ justifyContent: "space-between", px: 2, py: 1.25, color: deployTenant === t ? "#3b82f6" : "#94a3b8", borderColor: deployTenant === t ? "#3b82f6" : "transparent", bgcolor: deployTenant === t ? "rgba(59,130,246,0.08)" : "transparent" }}>
              {t}
              {deployTenant === t && <CheckCircle2 size={16} color="#3b82f6" />}
            </Button>
          ))}
        </DialogContent>
        <DialogActions sx={{ px: 2.5, py: 1 }}>
          <Button onClick={() => setShowDeploy(null)} sx={{ color: "#94a3b8" }}>取消</Button>
          <Button variant="contained" color="success" onClick={deployPack}>确认部署</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: 连接器生态 (Connectors)
// ═══════════════════════════════════════════════════════════════════════════
function PageConnectors() {
  return (
    <Box sx={{ flex: 1, overflowY: "auto", p: 3, bgcolor: "#020617" }}>
      <Box sx={{ mb: 3 }}>
        <Typography sx={{ fontSize: 20, fontWeight: 900, color: "white", fontFamily: "'Exo 2',sans-serif" }}>连接器生态</Typography>
        <Typography sx={{ fontSize: 12, color: "#94a3b8", mt: 0.5 }}>Connector Ecosystem · 多厂商连接器管理</Typography>
      </Box>

      <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2 }}>当前活跃连接器</Typography>
      <TableContainer component={Paper} sx={{ ...GLASS, borderRadius: 2, mb: 4 }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              {["连接器名称","系统类型","Pack-R","Pack-W","接入阶段","场景说明"].map(h => <TableCell key={h}>{h}</TableCell>)}
            </TableRow>
          </TableHead>
          <TableBody>
            {CONNECTORS_ACTIVE.map(c => (
              <TableRow key={c.name} hover>
                <TableCell>
                  <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                    {c.on ? <CheckCircle2 size={13} color="#34d399" /> : <Clock size={13} color="#64748b" />}
                    <Typography sx={{ fontSize: 13, fontWeight: 700, color: c.on ? "white" : "#64748b" }}>{c.name}</Typography>
                  </Box>
                </TableCell>
                <TableCell><Chip label={c.type} size="small" sx={{ height: 18, fontSize: 9, bgcolor: "rgba(51,65,85,0.5)", color: "#94a3b8" }} /></TableCell>
                <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 10, color: "#64748b" }}>{c.packR}</Typography></TableCell>
                <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 10, color: "#64748b" }}>{c.packW}</Typography></TableCell>
                <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 12, fontWeight: 700, color: c.color }}>{c.phase}</Typography></TableCell>
                <TableCell><Typography sx={{ fontSize: 11, color: "#64748b" }}>{c.name.includes("Kingdee") ? "哈森灯塔: 无 MES 直接报工落账" : c.name.includes("Acme") ? "临时占位，MES 写 + ERP 读" : "无 ERP 环境，读写内置 RDS 账本"}</Typography></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#64748b", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
        <Clock size={13} />预留连接器（Phase 2+）
      </Typography>
      <TableContainer component={Paper} sx={{ ...GLASS, borderRadius: 2, opacity: 0.65 }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              {["连接器","系统","业务范围","当前状态","启用阶段"].map(h => <TableCell key={h}>{h}</TableCell>)}
            </TableRow>
          </TableHead>
          <TableBody>
            {CONNECTORS_PHASE2.map(c => (
              <TableRow key={c.name}>
                <TableCell><Typography sx={{ fontSize: 13, fontWeight: 700, color: "#64748b" }}>{c.name}</Typography></TableCell>
                <TableCell><Typography sx={{ fontSize: 12, color: "#475569" }}>{c.sys}</Typography></TableCell>
                <TableCell><Typography sx={{ fontSize: 12, color: "#475569" }}>{c.scope}</Typography></TableCell>
                <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 11, color: "#475569" }}>stub 预埋</Typography></TableCell>
                <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 11, color: "#3b82f6" }}>{c.phase}</Typography></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <Box sx={{ px: 2, py: 1.5, borderTop: "1px solid rgba(51,65,85,0.4)" }}>
          <Typography sx={{ fontSize: 10, color: "#475569", fontStyle: "italic" }}>以上连接器已预留接口结构，待 Phase 2+ 按需启用，遵循 conn-&#123;system&#125;-&#123;vendor&#125;-read/write 命名规范。</Typography>
        </Box>
      </TableContainer>
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: Shadow监控 (Shadow)
// ═══════════════════════════════════════════════════════════════════════════
function PageShadow() {
  const [shadowRecs, setShadowRecs] = useState(FINANCE_RECORDS.map(r => ({ ...r })));

  return (
    <Box sx={{ flex: 1, overflowY: "auto", p: 3, bgcolor: "#020617" }}>
      <Box sx={{ mb: 3 }}>
        <Typography sx={{ fontSize: 20, fontWeight: 900, color: "white", fontFamily: "'Exo 2',sans-serif" }}>Shadow监控</Typography>
        <Typography sx={{ fontSize: 12, color: "#94a3b8", mt: 0.5 }}>Shadow Mode 管控 · 生产写权限控制</Typography>
      </Box>

      {/* Status card */}
      <Paper sx={{ p: 3, ...GLASS, borderLeft: "4px solid #10b981", mb: 3 }}>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 3 }}>
          <Box>
            <Typography sx={{ fontSize: 11, color: "#94a3b8", mb: 0.5 }}>Shadow Mode 状态</Typography>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
              <Box sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: "#10b981", "@keyframes p2": { "0%,100%": { opacity: 1 }, "50%": { opacity: 0.3 } }, animation: "p2 2s infinite" }} />
              <Typography sx={{ fontSize: 20, fontWeight: 700, color: "white" }}>🟢 运行中</Typography>
            </Box>
          </Box>
          <Box sx={{ textAlign: "right" }}>
            <Typography sx={{ fontSize: 11, color: "#94a3b8", mb: 0.5 }}>对账通过率</Typography>
            <Typography sx={{ fontSize: 28, fontWeight: 700, color: "#10b981" }}>99.8%</Typography>
          </Box>
        </Box>
        <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 4 }}>
          <Box>
            <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 1 }}>已运行时间</Typography>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
              <LinearProgress variant="determinate" value={100} sx={{ flex: 1, height: 6, borderRadius: 3, bgcolor: "rgba(51,65,85,0.5)", "& .MuiLinearProgress-bar": { bgcolor: "#3b82f6" } }} />
              <Typography sx={{ fontSize: 12, fontWeight: 600, color: "white", flexShrink: 0 }}>14天/14天</Typography>
            </Box>
          </Box>
          <Box>
            <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.5 }}>Drift 告警</Typography>
            <Typography sx={{ fontSize: 22, fontWeight: 700, color: "#10b981" }}>0</Typography>
          </Box>
          <Box>
            <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 0.75 }}>生产写权限</Typography>
            <Typography sx={{ fontSize: 12, fontWeight: 700, color: "#ef4444", display: "flex", alignItems: "center", gap: 0.75 }}>
              <Lock size={13} />未开启（需 Prove 双签+Shadow通过）
            </Typography>
          </Box>
        </Box>
      </Paper>

      {/* Write access control */}
      <Paper sx={{ p: 3, ...GLASS, mb: 3 }}>
        <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2.5, display: "flex", alignItems: "center", gap: 1 }}>
          <Shield size={14} color="#3b82f6" />生产环境写权限控制 (Write Access Control)
        </Typography>
        <Box sx={{ display: "flex", gap: 5, alignItems: "center" }}>
          <Box sx={{ flex: 1 }}>
            <Box sx={{ display: "flex", flexDirection: "column", gap: 1.5, mb: 2.5 }}>
              {["Prove 双签已完成 ✅","Shadow 运行 ≥14 天 ✅","对账通过率 ≥99%（当前：99.8% ✅）","无严重 Drift 告警（当前：0 ✅）"].map(item => (
                <Box key={item} sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
                  <CheckCircle2 size={16} color="#10b981" />
                  <Typography sx={{ fontSize: 13, color: "#cbd5e1" }}>{item}</Typography>
                </Box>
              ))}
            </Box>
            <Paper sx={{ p: 1.5, bgcolor: "rgba(239,68,68,0.05)", border: "1px solid rgba(239,68,68,0.3)" }}>
              <Typography sx={{ fontSize: 12, color: "#f87171", fontWeight: 700, display: "flex", alignItems: "center", gap: 1 }}>
                <AlertTriangle size={13} />铁律：未 Prove 双签不得开生产写权限
              </Typography>
            </Paper>
          </Box>
          <Paper sx={{ width: 260, p: 3, bgcolor: "rgba(15,23,42,0.6)", border: "1px dashed rgba(51,65,85,0.7)", textAlign: "center" }}>
            <Typography sx={{ fontSize: 10, color: "#64748b", textTransform: "uppercase", fontWeight: 700, mb: 2, letterSpacing: 1.5 }}>当前写入模式</Typography>
            <Chip label="Shadow (Simulated)" sx={{ mb: 2.5, bgcolor: "rgba(30,41,59,0.8)", color: "#94a3b8", border: "1px solid rgba(51,65,85,0.5)" }} />
            <Box sx={{ display: "flex", justifyContent: "center", opacity: 0.35, mb: 2 }}>
              <Box sx={{ width: 56, height: 28, borderRadius: 14, bgcolor: "#334155", position: "relative" }}>
                <Box sx={{ position: "absolute", top: 4, left: 4, width: 20, height: 20, borderRadius: "50%", bgcolor: "#64748b" }} />
              </Box>
            </Box>
            <Typography sx={{ fontSize: 10, color: "#64748b", lineHeight: 1.6 }}>所有写入操作仅在 FactoryOS 内部模拟并记录对账，不会回写 Legacy 系统。</Typography>
          </Paper>
        </Box>
      </Paper>

      {/* Shadow reconciliation log */}
      <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
        <Activity size={14} color="#3b82f6" />Shadow 对账记录
      </Typography>
      <TableContainer component={Paper} sx={{ ...GLASS, borderRadius: 2 }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              {["时间","工单","产品","OS数量","ERP数量","比对结果","操作"].map(h => <TableCell key={h}>{h}</TableCell>)}
            </TableRow>
          </TableHead>
          <TableBody>
            {shadowRecs.map(row => (
              <TableRow key={row.id} hover>
                <TableCell><Typography sx={{ fontSize: 11, color: "#64748b" }}>{row.time.slice(5)}</Typography></TableCell>
                <TableCell><Typography sx={{ fontFamily: "monospace", fontSize: 11, color: "#60a5fa" }}>{row.woId}</Typography></TableCell>
                <TableCell><Typography sx={{ fontSize: 12, color: "#cbd5e1" }}>{row.product}</Typography></TableCell>
                <TableCell><Typography sx={{ fontSize: 12, fontWeight: 600, color: "white" }}>{row.osQty}</Typography></TableCell>
                <TableCell><Typography sx={{ fontSize: 12, color: row.diff > 0 ? "#f87171" : "#10b981" }}>{row.erpQty}</Typography></TableCell>
                <TableCell>
                  {row.status === "ok"
                    ? <Chip label="✅ 一致"  size="small" sx={{ height: 20, fontSize: 10, bgcolor: "rgba(16,185,129,0.1)", color: "#10b981", fontWeight: 700 }} />
                    : row.status === "pending"
                    ? <Chip label="⚠ 待处置" size="small" sx={{ height: 20, fontSize: 10, bgcolor: "rgba(239,68,68,0.1)", color: "#f87171", fontWeight: 700 }} />
                    : <Chip label="已处置"  size="small" sx={{ height: 20, fontSize: 10, bgcolor: "rgba(245,158,11,0.1)", color: "#fbbf24", fontWeight: 700 }} />
                  }
                </TableCell>
                <TableCell>
                  {row.status === "pending" && (
                    <Button size="small" sx={{ fontSize: 11, color: "#60a5fa", minWidth: 0, fontWeight: 700 }}
                      onClick={() => setShadowRecs(rs => rs.map(r => r.id === row.id ? { ...r, status: "resolved", handler: "合规审计" } : r))}>
                      处置
                    </Button>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE: 实施进度 (Implementation)
// ═══════════════════════════════════════════════════════════════════════════
function PageImplementation() {
  const [tab, setTab] = useState(0);

  return (
    <Box sx={{ flex: 1, overflowY: "auto", p: 3, bgcolor: "#020617" }}>
      <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", mb: 3 }}>
        <Box>
          <Typography sx={{ fontSize: 20, fontWeight: 900, color: "white", fontFamily: "'Exo 2',sans-serif" }}>实施进度</Typography>
          <Typography sx={{ fontSize: 12, color: "#94a3b8", mt: 0.5 }}>七步实施法 · 写入路径 · 部署模型 · 业务链路治理</Typography>
        </Box>
        <Button variant="contained" color="success" size="small" sx={{ fontSize: 12 }}>启动新产线实施 (D1)</Button>
      </Box>

      <Box sx={{ borderBottom: "1px solid rgba(51,65,85,0.5)", mb: 3 }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ "& .MuiTabs-indicator": { bgcolor: "#3b82f6" } }}>
          {["七步实施法","写入路径","部署模型"].map((t, i) => (
            <Tab key={t} label={t} sx={{ fontSize: 13, color: "#64748b", "&.Mui-selected": { color: "#3b82f6" } }} />
          ))}
        </Tabs>
      </Box>

      {tab === 0 && (
        <Paper sx={{ p: 3, ...GLASS }}>
          <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 3, display: "flex", alignItems: "center", gap: 1 }}>
            <GitBranch size={14} color="#3b82f6" />Ax OS · 七步实施法 (Implementation Framework)
          </Typography>
          <Box sx={{ position: "relative", pl: 5 }}>
            <Box sx={{ position: "absolute", left: 16, top: 16, bottom: 16, width: 1, bgcolor: "rgba(51,65,85,0.5)" }} />
            {IMPL_STEPS.map((s, i) => (
              <Box key={i} sx={{ position: "relative", display: "flex", gap: 2.5, pb: 3, opacity: s.done ? 0.8 : (s as any).active ? 1 : 0.55 }}>
                <Box sx={{ position: "absolute", left: -21, width: 32, height: 32, borderRadius: "50%", bgcolor: s.done ? s.color : (s as any).active ? "#1c1f2e" : "#1e293b", border: `2px solid ${s.borderColor}`, display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1, flexShrink: 0 }}>
                  {s.done ? <Check size={14} color="white" /> : <Typography sx={{ fontSize: 11, fontWeight: 700, color: s.done || (s as any).active ? "white" : "#475569" }}>{s.n}</Typography>}
                </Box>
                <Box sx={{ flex: 1, pt: 0.5 }}>
                  <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, mb: 0.75 }}>
                    <Typography sx={{ fontSize: 14, fontWeight: 700, color: "white" }}>{s.title}</Typography>
                    {s.dur && <Chip label={s.dur} size="small" sx={{ height: 18, fontSize: 9, bgcolor: `${s.color}20`, color: s.color, fontFamily: "monospace", fontWeight: 700 }} />}
                    {(s as any).active && <Chip label="当前阶段" size="small" sx={{ height: 18, fontSize: 9, bgcolor: "rgba(245,158,11,0.1)", color: "#fbbf24", fontWeight: 700, "@keyframes p3": { "0%,100%": { opacity: 1 }, "50%": { opacity: 0.4 } }, animation: "p3 2s infinite" }} />}
                  </Box>
                  <Typography sx={{ fontSize: 12, color: "#94a3b8", lineHeight: 1.7 }}>{s.desc}</Typography>
                </Box>
              </Box>
            ))}
          </Box>
        </Paper>
      )}

      {tab === 1 && (
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2.5 }}>
          <Paper sx={{ p: 2.5, ...GLASS }}>
            <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#60a5fa", mb: 2, pb: 1.5, borderBottom: "1px solid rgba(51,65,85,0.5)" }}>三条写入路径 (Path A / B / C)</Typography>
            <TableContainer>
              <Table size="small">
                <TableHead><TableRow>{["路径","定义","写入方式","典型场景"].map(h => <TableCell key={h}>{h}</TableCell>)}</TableRow></TableHead>
                <TableBody>
                  {WRITE_PATHS.map(p => (
                    <TableRow key={p.path} hover>
                      <TableCell><Typography sx={{ fontWeight: 700, color: "white", fontSize: 13 }}>{p.path}</Typography></TableCell>
                      <TableCell><Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{p.def}</Typography></TableCell>
                      <TableCell><Typography sx={{ fontSize: 12, color: "#cbd5e1" }}>{p.flow}</Typography></TableCell>
                      <TableCell><Typography sx={{ fontSize: 11, color: "#64748b" }}>{p.scene}</Typography></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
          <Paper sx={{ p: 2, bgcolor: "rgba(59,130,246,0.05)", border: "1px solid rgba(59,130,246,0.2)", borderRadius: 2 }}>
            <Box sx={{ display: "flex", alignItems: "flex-start", gap: 1 }}>
              <Info size={13} color="#3b82f6" style={{ marginTop: 3, flexShrink: 0 }} />
              <Typography sx={{ fontSize: 12, color: "#94a3b8", lineHeight: 1.7 }}>
                <strong style={{ color: "white" }}>说明：</strong>写入路径（Path A/B/C）与部署模型（Pool/Bridge/Silo）是两个独立维度。当前首期哈森灯塔采用 <strong style={{ color: "#f59e0b" }}>Path A + Pool</strong> 组合。
              </Typography>
            </Box>
          </Paper>
        </Box>
      )}

      {tab === 2 && (
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2.5 }}>
          <Paper sx={{ p: 2.5, ...GLASS }}>
            <Typography sx={{ fontSize: 13, fontWeight: 700, color: "#10b981", mb: 2, pb: 1.5, borderBottom: "1px solid rgba(51,65,85,0.5)" }}>三种部署隔离模型 (Pool / Bridge / Silo)</Typography>
            <TableContainer>
              <Table size="small">
                <TableHead><TableRow>{["模型","描述","适用场景"].map(h => <TableCell key={h}>{h}</TableCell>)}</TableRow></TableHead>
                <TableBody>
                  {DEPLOY_MODELS.map(m => (
                    <TableRow key={m.model} hover>
                      <TableCell><Typography sx={{ fontWeight: 700, color: "white", fontSize: 13 }}>{m.model}</Typography></TableCell>
                      <TableCell><Typography sx={{ fontSize: 12, color: "#94a3b8" }}>{m.desc}</Typography></TableCell>
                      <TableCell><Typography sx={{ fontSize: 11, color: "#64748b" }}>{m.scene}</Typography></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>

          {/* Red line */}
          <Paper sx={{ p: 2.5, ...GLASS, borderLeft: "4px solid #ef4444", bgcolor: "rgba(239,68,68,0.04)" }}>
            <Typography sx={{ fontSize: 13, fontWeight: 700, color: "white", mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
              <AlertTriangle size={14} color="#ef4444" />唯一写路径红线 (The Red Line)
            </Typography>
            <Paper sx={{ p: 1.5, bgcolor: "rgba(0,0,0,0.3)", border: "1px solid rgba(239,68,68,0.3)", mb: 2, display: "flex", alignItems: "center", gap: 2 }}>
              <Typography sx={{ fontSize: 12, fontFamily: "monospace", fontWeight: 700, color: "#ef4444" }}>MANDATORY</Typography>
              <ArrowRight size={14} color="#475569" />
              <Typography sx={{ fontSize: 12, color: "#cbd5e1", fontStyle: "italic" }}>ExecutionEvidence 必须在 Connector 调用前持久化</Typography>
            </Paper>
            <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
              {[{ ok: false, text: "禁止 Agent 直接写数据库" }, { ok: false, text: "禁止无确认的库存调整/自动审批" }, { ok: true, text: "先读 → 后建议 → 再确认 → 最后自动化" }].map(item => (
                <Box key={item.text} sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
                  {item.ok ? <CheckCircle2 size={15} color="#10b981" /> : <X size={15} color="#ef4444" />}
                  <Typography sx={{ fontSize: 13, color: "#94a3b8" }}>{item.text}</Typography>
                </Box>
              ))}
            </Box>
          </Paper>
        </Box>
      )}
    </Box>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// Root App
// ═══════════════════════════════════════════════════════════════════════════
export default function App() {
  const [view, setView] = useState<View>("login");
  const [role, setRole] = useState<Role>("admin");
  const [notifOpen, setNotifOpen] = useState(false);
  const unreadCount = NOTIFS_DATA.filter(n => !n.read).length;

  const handleLogin = (account: string) => {
    const r = resolveRole(account);
    setRole(r);
    setView(ROLE_PERMISSIONS[r][0]);
  };

  const guardedSetView = (v: View) => {
    if (ROLE_PERMISSIONS[role].includes(v)) setView(v);
  };

  if (view === "login") return <PageLogin onLogin={handleLogin} />;

  return (
    <ThemeProvider theme={muiTheme}>
      <Box sx={{ display: "flex", height: "100vh", width: "100%", overflow: "hidden", bgcolor: "#020617", color: "#e2e8f0", fontFamily: "'Inter', sans-serif" }}>
        <Sidebar view={view} setView={guardedSetView} role={role} />
        <Box sx={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden", ml: `${SIDEBAR_W}px` }}>
          <Topbar title={PAGE_TITLE[view]} onBell={() => setNotifOpen(o => !o)} unread={unreadCount} />
          <NotificationPanel open={notifOpen} onClose={() => setNotifOpen(false)} />
          {view === "overview"        && <PageOverview setView={guardedSetView} role={role} />}
          {view === "tenants"         && <PageTenants />}
          {view === "integration"     && <PageIntegration />}
          {view === "graph"           && <PageGraph />}
          {view === "workorders"      && <PageWorkOrders />}
          {view === "finance"         && <PageFinance />}
          {view === "packs"           && <PagePacks />}
          {view === "connectors"      && <PageConnectors />}
          {view === "shadow"          && <PageShadow />}
          {view === "implementation"  && <PageImplementation />}
        </Box>
      </Box>
    </ThemeProvider>
  );
}
