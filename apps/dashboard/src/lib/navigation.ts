import {
  BarChart3,
  CheckCircle2,
  Clapperboard,
  FileText,
  FolderKanban,
  Layers,
  LayoutDashboard,
  Lightbulb,
  Search,
  Send,
  Settings,
  Store,
  TrendingUp,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
  section: "Workspace" | "Production" | "Marketplace" | "System";
  exact?: boolean;
}

export const MAIN_NAVIGATION: NavItem[] = [
  { label: "Overview", href: "/", icon: LayoutDashboard, section: "Workspace", exact: true },
  { label: "Idea Research", href: "/research", icon: Search, section: "Workspace" },
  { label: "Idea Library", href: "/ideas", icon: Lightbulb, section: "Workspace" },
  { label: "Creative Briefs", href: "/briefs", icon: FileText, section: "Workspace" },
  { label: "Templates", href: "/templates", icon: Layers, section: "Production" },
  { label: "Production Queue", href: "/production", icon: Clapperboard, section: "Production" },
  { label: "Review Center", href: "/review", icon: CheckCircle2, section: "Production" },
  { label: "Asset Library", href: "/assets", icon: FolderKanban, section: "Production" },
  { label: "Marketplace Overview", href: "/marketplace", icon: Store, section: "Marketplace", exact: true },
  { label: "Submissions", href: "/marketplace/submissions", icon: Send, section: "Marketplace" },
  { label: "Performance", href: "/marketplace/performance", icon: TrendingUp, section: "Marketplace" },
  { label: "Analytics", href: "/marketplace/analytics", icon: BarChart3, section: "Marketplace" },
  { label: "Settings", href: "/settings", icon: Settings, section: "System" },
];
