import { useState, type ReactNode } from "react";
import {
  Activity,
  BellOff,
  Clock,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Settings,
  Sun,
  Users,
  UserCheck,
  X,
} from "lucide-react";
import { Badge, Select, SelectItem } from "@tremor/react";
import type { FilterState, Granularity, PageId } from "../types/analytics";

interface LayoutProps {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  filters: FilterState;
  onFiltersChange: (next: FilterState) => void;
  isDark: boolean;
  onToggleTheme: () => void;
  isMockMode: boolean;
  userEmail: string;
  onSignOut: () => void;
  children: ReactNode;
}

const NAV_ITEMS: Array<{ id: PageId; label: string; icon: typeof LayoutDashboard }> = [
  { id: "overview", label: "Main Dashboard", icon: LayoutDashboard },
  { id: "timeline", label: "Flow-State Timeline", icon: Clock },
  { id: "interruptions", label: "Interruption Analysis", icon: BellOff },
  { id: "developers", label: "Developer Analytics", icon: UserCheck },
  { id: "teams", label: "Team Analytics", icon: Users },
  { id: "settings", label: "Settings & Integrations", icon: Settings },
];

export function Layout({
  activePage,
  onNavigate,
  filters,
  onFiltersChange,
  isDark,
  onToggleTheme,
  isMockMode,
  userEmail,
  onSignOut,
  children,
}: LayoutProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <div className="mb-8 flex items-center gap-2.5 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white shadow-sm">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <span className="block text-base font-bold tracking-tight text-slate-900 dark:text-white">
              CogniStream
            </span>
            <span className="block text-[11px] font-medium text-slate-500 dark:text-slate-400">
              Flow &amp; Friction Analytics
            </span>
          </div>
        </div>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onNavigate(item.id);
                  setMobileOpen(false);
                }}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-200"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
        <div className="rounded-lg bg-slate-100 p-3 text-xs dark:bg-slate-900">
          <p className="font-semibold text-slate-700 dark:text-slate-200">Ethical Telemetry</p>
          <p className="mt-1 leading-relaxed text-slate-500 dark:text-slate-400">
            Metrics represent estimated observable activity patterns, never psychological diagnoses.
          </p>
        </div>

        <div className="flex items-center justify-between px-1">
          <div className="truncate">
            <p className="truncate text-xs font-medium text-slate-700 dark:text-slate-200">
              {userEmail}
            </p>
            <p className="text-[11px] text-slate-500">Engineering Lead</p>
          </div>
          <button
            type="button"
            onClick={onSignOut}
            title="Sign out"
            className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800 dark:hover:bg-slate-800 dark:hover:text-slate-200"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950 lg:block">
        {navContent}
      </aside>

      {/* Mobile Sidebar Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/60 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-50 w-64 border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-md p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <X className="h-5 w-5" />
            </button>
            {navContent}
          </aside>
        </div>
      )}

      {/* Main Content Shell */}
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/90 px-4 py-3 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                className="rounded-md p-1.5 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <Badge color={isMockMode ? "amber" : "emerald"}>
                {isMockMode ? "Simulated Mock Dataset" : "Live ClickHouse Telemetry"}
              </Badge>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div className="w-36">
                <Select
                  value={filters.teamId}
                  onValueChange={(value) => onFiltersChange({ ...filters, teamId: value })}
                  enableClear={false}
                >
                  <SelectItem value="all">All Teams</SelectItem>
                  <SelectItem value="team-platform">Platform Core</SelectItem>
                  <SelectItem value="team-frontend">Product Experience</SelectItem>
                  <SelectItem value="team-data">Data &amp; ML Infra</SelectItem>
                </Select>
              </div>

              <div className="w-36">
                <Select
                  value={filters.source}
                  onValueChange={(value) => onFiltersChange({ ...filters, source: value })}
                  enableClear={false}
                >
                  <SelectItem value="all">All Sources</SelectItem>
                  <SelectItem value="vscode">VS Code / AW</SelectItem>
                  <SelectItem value="slack">Slack (Meta)</SelectItem>
                  <SelectItem value="github">GitHub</SelectItem>
                  <SelectItem value="jira">Jira</SelectItem>
                </Select>
              </div>

              <div className="w-32">
                <Select
                  value={filters.granularity}
                  onValueChange={(value) =>
                    onFiltersChange({ ...filters, granularity: value as Granularity })
                  }
                  enableClear={false}
                >
                  <SelectItem value="daily">Daily</SelectItem>
                  <SelectItem value="weekly">Weekly</SelectItem>
                  <SelectItem value="monthly">Monthly</SelectItem>
                </Select>
              </div>

              <button
                type="button"
                onClick={onToggleTheme}
                aria-label="Toggle color theme"
                className="rounded-lg border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
      </div>
    </div>
  );
}
