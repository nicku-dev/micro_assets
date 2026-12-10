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
  Settings,
  Store,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
  section: "Workspace" | "Production" | "Distribution";
}

export const MAIN_NAVIGATION: NavItem[] = [
  { label: "Overview", href: "/", icon: LayoutDashboard, section: "Workspace" },
  { label: "Idea Research", href: "/research", icon: Search, section: "Workspace" },
  { label: "Idea Library", href: "/ideas", icon: Lightbulb, section: "Workspace" },
  { label: "Creative Briefs", href: "/briefs", icon: FileText, section: "Workspace" },
  { label: "Templates", href: "/templates", icon: Layers, section: "Production" },
  { label: "Production Queue", href: "/production", icon: Clapperboard, section: "Production" },
  { label: "Review Center", href: "/review", icon: CheckCircle2, section: "Production" },
  { label: "Asset Library", href: "/assets", icon: FolderKanban, section: "Production" },
  { label: "Marketplace", href: "/marketplace", icon: Store, section: "Distribution" },
  { label: "Analytics", href: "/analytics", icon: BarChart3, section: "Distribution" },
  { label: "Settings", href: "/settings", icon: Settings, section: "Distribution" },
];

