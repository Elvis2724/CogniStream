import { useEffect, useState } from "react";
import { Layout } from "./components/Layout";
import { LoginPage } from "./pages/LoginPage";
import { MainDashboard } from "./pages/MainDashboard";
import { PlaceholderModulePage } from "./pages/PlaceholderModulePage";
import type { FilterState, PageId } from "./types/analytics";

export function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(true);
  const [userEmail, setUserEmail] = useState("lead@cognistream.dev");
  const [activePage, setActivePage] = useState<PageId>("overview");
  const [isDark, setIsDark] = useState(true);
  const [filters, setFilters] = useState<FilterState>({
    teamId: "all",
    developerId: "all",
    source: "all",
    granularity: "daily",
    dateRange: "Last 7 Days (Dec 08 – Dec 14)",
  });

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [isDark]);

  if (!isAuthenticated || activePage === "login") {
    return (
      <LoginPage
        onLogin={(email) => {
          setUserEmail(email);
          setIsAuthenticated(true);
          setActivePage("overview");
        }}
      />
    );
  }

  const renderPage = () => {
    switch (activePage) {
      case "overview":
        return <MainDashboard filters={filters} />;
      case "timeline":
        return (
          <PlaceholderModulePage
            title="Flow-State Timeline"
            description="Chronological developer coding blocks, uninterrupted focus spans, and interruption timestamps."
            targetWeek="Scheduled for Week 3"
            upcomingCapabilities={[
              "Interactive horizontal timeline showing IDE focus blocks and Slack/Jira interruptions",
              "Configurable inactivity gap and minimum focus-block duration thresholds",
              "Pre- and post-interruption focus recovery duration tracking",
            ]}
          />
        );
      case "interruptions":
        return (
          <PlaceholderModulePage
            title="Interruption & Context-Switching Analysis"
            description="Quantifies Context-Switching Tax and identifies high-friction notification sources."
            targetWeek="Scheduled for Week 3"
            upcomingCapabilities={[
              "Breakdown of Context-Switching Tax (%) = (Disrupted Focus Time / Available Focus Time) × 100",
              "Hourly interruption heatmaps across Slack, Jira, and Browser transitions",
              "Application switch frequency comparison and focus-loss attribution",
            ]}
          />
        );
      case "developers":
        return (
          <PlaceholderModulePage
            title="Developer Analytics"
            description="Deep-dive view of focus trends and session distributions for opted-in developers."
            targetWeek="Scheduled for Week 2–4"
            upcomingCapabilities={[
              "Individual daily & weekly focus trends fetched from FastAPI + ClickHouse",
              "Session length histograms and GitHub commit/PR cadence alignment",
            ]}
          />
        );
      case "teams":
        return (
          <PlaceholderModulePage
            title="Team Analytics"
            description="Privacy-safe team-level focus duration, interruption rates, and friction comparison."
            targetWeek="Scheduled for Week 3–4"
            upcomingCapabilities={[
              "Side-by-side comparison across Platform Core, Product Experience, and Data & ML Infra",
              "Team-wide Context-Switching Tax trends and focus target attainment",
            ]}
          />
        );
      case "settings":
        return (
          <PlaceholderModulePage
            title="Settings & Integrations"
            description="Configure data source connectors, flow-detection thresholds, and consent controls."
            targetWeek="Scheduled for Week 4"
            upcomingCapabilities={[
              "Toggle Mock vs. Live API data mode with clear data-origin indicators",
              "Adjust session inactivity timeout, minimum flow duration, and tax formula weights",
              "Manage developer opt-in consent and Slack metadata-only redaction policy",
            ]}
          />
        );
      default:
        return <MainDashboard filters={filters} />;
    }
  };

  return (
    <Layout
      activePage={activePage}
      onNavigate={setActivePage}
      filters={filters}
      onFiltersChange={setFilters}
      isDark={isDark}
      onToggleTheme={() => setIsDark((prev) => !prev)}
      isMockMode={true}
      userEmail={userEmail}
      onSignOut={() => setIsAuthenticated(false)}
    >
      {renderPage()}
    </Layout>
  );
}

export default App;
